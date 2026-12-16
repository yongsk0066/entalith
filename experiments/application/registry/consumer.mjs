// The input is the unmodified slot stream returned by run.mjs.
import { readFileSync } from "node:fs";
import assert from "node:assert/strict";

function install(path, name) {
  const bytes = readFileSync(path);
  const mod = new WebAssembly.Module(bytes);
  assert.deepEqual(WebAssembly.Module.imports(mod), []);
  assert.deepEqual(WebAssembly.Module.exports(mod), [
    { name: "memory", kind: "memory" }, { name, kind: "function" },
  ]);
  return new WebAssembly.Instance(mod).exports[name];
}

const retain = install(process.argv[2], "retain");
const equal = install(process.argv[3], "equal");
const data = readFileSync(0);
assert.equal(data.length, 2048);
const control = JSON.parse(readFileSync(new URL("negative.json", import.meta.url)));
const mask = Buffer.from("00" + control.mask, "hex");
const expected = Buffer.from("00" + control.retained, "hex");
const selected = [];
for (let i = 0; i < 256; i++) {
  let all = 1;
  for (let j = 0; j < 8; j++) {
    const x = data[8 * i + j];
    const apply = (a, b, c) => equal(retain(a, b), c);
    const match = apply(x, mask[j], expected[j]);
    let bits = 1;
    for (let k = 0; k < 8; k++) {
      const bit = n => (n >> k) & 1;
      bits &= apply(bit(x), bit(mask[j]), bit(expected[j]));
    }
    assert.equal(bits, match);
    assert.equal(match, Number((x & mask[j]) === expected[j]));
    all &= bits;
  }
  if (all) selected.push(i);
}
process.stdout.write(Buffer.from(selected));
