// Run only the locally rebuilt, reviewed module. Stdout is the raw probe stream.
import { readFileSync } from "node:fs";
import assert from "node:assert/strict";

const module = new WebAssembly.Module(readFileSync(process.argv[2]));
assert.deepEqual(WebAssembly.Module.imports(module), []);
assert.deepEqual(WebAssembly.Module.exports(module), [
  { name: "memory", kind: "memory" },
  { name: "literal", kind: "function" },
]);
const { literal } = new WebAssembly.Instance(module).exports;
const bytes = Buffer.alloc(256 * 8);
for (let i = 0; i < bytes.length; i++) {
  const value = literal(i >> 3, i & 7);
  assert(Number.isInteger(value) && value >= 0 && value <= 255);
  bytes[i] = value;
}
process.stdout.write(bytes);
