import vm from "node:vm";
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
