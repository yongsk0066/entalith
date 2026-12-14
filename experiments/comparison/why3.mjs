import vm from "node:vm";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import { createHash } from "node:crypto";
const worker = fs.readFileSync(process.argv[2]);
if (
  createHash("sha256").update(worker).digest("hex") !==
  "b7644de7d8e3ee5657a27e650065eb4e5332848efb5773c5fa4c74488b2c4902"
)
  throw Error("Worker changed");
// ParseBuffer ("whyml", source, 0) in OCaml Marshal. Only ASCII inputs.
function request(source) {
  const body = Buffer.concat([
    Buffer.from([0xb0, 0x25]),
    Buffer.from("whyml"),
    Buffer.from([0x0a, 0, 0, source.length >> 8, source.length & 255]),
    Buffer.from(source),
    Buffer.from([0x40]),
  ]);
  const head = Buffer.alloc(20);
  head.writeUInt32BE(0x8495a6be);
  head.writeUInt32BE(body.length, 4);
  head.writeUInt32BE(7 + (source.length >> 2), 12);
  head.writeUInt32BE(7 + (source.length >> 3), 16);
  return Array.from(
    Buffer.concat([head, body]),
    (x) => "\\" + String(x).padStart(3, "0"),
  ).join("");
}
let tasks = [];
function receive(msg) {
  const m = msg.replace(/\\(\d{3}|.)/gs, (_, c) =>
    c.length === 3
      ? String.fromCharCode(Number(c))
      : ({ n: "\n", t: "\t", r: "\r", b: "\b" }[c] ?? c),
  );
  if ([0x90, 0xa1].includes(m.charCodeAt(20))) throw Error(m.slice(20, 220));
  if (m.charCodeAt(20) !== 0xf3) return;
  const start = m.indexOf(";; this is the prelude");
  const end = m.indexOf("(check-sat)", start);
  if (start < 0 || end < 0) throw Error(m.slice(0, 800));
  const smt = m.slice(start, end + 11);
  tasks.push(smt);
}
const ctx = {
  onmessage: null,
  console,
  fetch: () => {
    throw Error("offline");
  },
  URL,
  TextEncoder,
  TextDecoder,
  postMessage: receive,
};
ctx.self = ctx;
vm.runInNewContext(worker.toString(), ctx);
for (const n of [1, 2, 4, 8, 10])
  for (const mode of ["wp", "sp"]) {
    const xs = Array.from({ length: n }, (_, i) => i + 1);
    const src = `module Test
 use int.Int
 predicate accepts int
 let f ${xs.map((i) => "(x" + i + ":int)").join(" ")} : int
 ensures { accepts result }
 = [@vc:${mode}] let ref r = 0 in
 ${xs.map((i) => `if x${i} > 0 then r <- r + ${i} else r <- r - ${i};`).join("\n ")}
 r
end`;
    tasks = [];
    ctx.onmessage({ data: request(src) });
    if (tasks.length !== 1) throw Error("Expected one task");
    const smt = tasks[0];
    if (smt.match(/\(accepts /g)?.length !== (mode === "wp" ? 2 ** n : 1))
      throw Error("Unexpected formula shape");
    console.log(n, mode, smt.length, smt.match(/\(accepts /g)?.length);
  }
for (const keep of [false, true]) {
  const src = `module Laws
 type t
 val function f t : t
 axiom stable: forall x:t. f x = x
end
module Client
 use int.Int
 let function successor (x:int) : int = x + 1
 clone Laws with type t = int, val f = successor${keep ? ", axiom stable" : ""}
end`;
  tasks = [];
  ctx.onmessage({ data: request(src) });
  if (tasks.length !== (keep ? 0 : 1) ||
      (!keep && !tasks[0].includes("(= (+ x 1) x)")))
    throw Error("Unexpected clone obligations");
  console.log("retain axiom", keep, "tasks", tasks.length);
}

// Compare one total computation, varying only the VC strategy and error law.
// The optional solver consumes the emitted SMT text directly.
const program = fs.readFileSync(new URL("Bounded.mlw", import.meta.url), "utf8");
for (const mode of ["wp", "sp"]) {
  for (const allow of [true, false]) {
    const encoded = program.replace("@vc:wp", "@vc:" + mode);
    const input = allow
      ? encoded
      : encoded.replace(/Outside e ->[^}]+/, "Outside e -> false ");
    tasks = [];
    ctx.onmessage({ data: request(input) });
    if (tasks.length !== 1) throw Error("Expected one change VC");
    const [task] = tasks;
    const copies = (task.match(/\(= state1 y\)/g) ?? []).length;
    if (copies !== (mode === "wp" ? 2 : 1) ||
        !task.includes(allow ? "(or (= y (- 1)) (= y 4))" : "(not (= o true))"))
      throw Error("Recheck the branch join and exception encoding");
    let status = "unchecked";
    if (process.argv[3]) {
      status = execFileSync(process.argv[3], ["-in", "-smt2"], {
        input: task + "\n", encoding: "utf8", timeout: 15000,
      }).trim();
      if (status !== (allow ? "unsat" : "sat"))
        throw Error("Unexpected solver result: " + status);
    }
    console.log("change", mode, allow ? "bounded" : "no-error",
      task.length, copies, status, createHash("sha256").update(task).digest("hex"));
  }
}
