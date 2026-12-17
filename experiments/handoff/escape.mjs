// Run the two exact i32 consumers on a low word and a zero-extended high word.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

function load(path, name) {
  const module = new WebAssembly.Module(readFileSync(path));
  assert.deepEqual(WebAssembly.Module.imports(module), []);
  assert.deepEqual(WebAssembly.Module.exports(module), [
    { name: "memory", kind: "memory" }, { name, kind: "function" },
  ]);
  return new WebAssembly.Instance(module).exports[name];
}

const [, , retainPath, equalPath, queryPath] = process.argv;
const retain = load(retainPath, "retain");
const equal = load(equalPath, "equal");
const query = JSON.parse(readFileSync(queryPath));
const bytes = readFileSync(0);
assert.equal(bytes.length, 8 * 256);
assert.equal(query.width, 7);
const mask = Buffer.from(query.mask, "hex");
const target = Buffer.from(query.retained, "hex");

function test(value) {
  const half = (start, count) => {
    const word = buffer => buffer.readUIntLE(start, count);
    return equal(retain(word(value), word(mask)), word(target));
  };
  const pair = half(0, 4) & half(4, 3);
  const octets = value.every((x, j) => (x & mask[j]) === target[j]);
  assert.equal(pair, Number(octets));
  return pair;
}

const hits = [];
for (let i = 0; i < 256; i++) {
  if (test(bytes.subarray(8*i + 1, 8*i + 8))) hits.push(i);
}
process.stdout.write(JSON.stringify(hits));
