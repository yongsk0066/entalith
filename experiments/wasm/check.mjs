import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';

const inventory = JSON.parse(readFileSync(new URL('./inspection.json', import.meta.url)));

function load(name, edit) {
  const bytes = readFileSync(join(process.argv[2], name + '.wasm'));
  assert.equal(createHash('sha256').update(bytes).digest('hex'), inventory[name].sha256);
  if (edit) {
    const [offset, expected, replacement] = edit;
    assert.equal(bytes[offset], expected);
    bytes[offset] = replacement;
  }
  const module = new WebAssembly.Module(bytes);
  assert.deepEqual(WebAssembly.Module.imports(module), []);
  const { exports } = new WebAssembly.Instance(module);
  console.log(name, bytes.length, createHash('sha256').update(bytes).digest('hex'),
              Object.keys(exports), exports.memory.buffer.byteLength);
  return exports;
}

// Carryless multiplication and long division, independent of the lookup tables.
function polynomial(a, b, modulus) {
  let p = 0;
  for (let i = 0; i < 8; i++) if (b & (1 << i)) p ^= a << i;
  for (let i = 14; i >= 8; i--) if (p & (1 << i)) p ^= modulus << (i - 8);
  return p;
}

const gf = load('product');
function differences(modulus, product = gf.product) {
  let mismatches = 0;
  for (let a = 0; a < 256; a++) {
    for (let b = 0; b < 256; b++) {
      if (product(a, b) !== polynomial(a, b, modulus)) mismatches++;
    }
  }
  return mismatches;
}
assert.equal(differences(0x11d), 0);
assert.equal(gf.product(256, 1), 0);
const wrongField = differences(0x11b);
assert.equal(wrongField, 63232);
// For the measured layout, exp[0] is used by (1,1) and log[1] is zero.
const memory = new Uint8Array(gf.memory.buffer);
const offset = 1048576;
assert.deepEqual([...memory.slice(offset, offset + 5)], [1, 2, 4, 8, 16]);
memory[offset] ^= 1;
assert.equal(gf.product(1, 1), 0);
const altered = differences(0x11d);
assert.equal(altered, 1);
memory[offset] ^= 1;
assert.equal(differences(0x11d), 0);
console.log({ pairs: 65536, wrongField, altered, restored: 0 });

// Distinguish host growth, a different initial allocation and a shifted
// active data segment. All three changes leave the instruction bytes alone.
assert.equal(gf.memory.grow(1), 17);
assert.equal(gf.memory.buffer.byteLength, 18 * 65536);
assert.equal(differences(0x11d), 0);
const larger = load('product', [32, 17, 18]);
assert.equal(larger.memory.buffer.byteLength, 18 * 65536);
assert.equal(differences(0x11d, larger.product), 0);
const moved = load('product', [128, 0x80, 0x81]);
assert.equal(moved.memory.buffer.byteLength, 17 * 65536);
assert.equal(moved.product(2, 2), 0);
const shifted = differences(0x11d, moved.product);
assert.equal(shifted, 64781);
console.log({ afterGrowth: 0, largerInitial: 0, shifted });

// All possible byte inputs and all possible entry values of the accumulator.
// The independent oracle never reads the module's lookup tables.
const state = load('accumulate');
const cell = offset + 768;
let bytes = new Uint8Array(state.memory.buffer);
assert.equal(bytes[cell], 0);
const original = bytes.slice();
let triples = 0;
for (let a = 0; a < 256; a++) {
  for (let b = 0; b < 256; b++) {
    const expected = polynomial(a, b, 0x11d);
    for (let seed = 0; seed < 256; seed++) {
      bytes[cell] = seed;
      const actual = state.accumulate(a, b);
      assert.equal(actual, seed ^ expected);
      assert.equal(bytes[cell], actual);
      triples++;
    }
  }
}
assert.equal(triples, 16777216);
bytes[cell] = 0;
assert.deepEqual(bytes, original);

// Do not reset between these calls. Preserve high bits at the ABI boundary,
// grow the memory and write a neighbouring byte between the two phases.
let rolling = 0, calls = 0;
for (let a = 0; a < 256; a++) {
  if (a === 128) {
    assert.equal(state.memory.grow(1), 17);
    bytes = new Uint8Array(state.memory.buffer);
    bytes[cell + 1] = 77;
  }
  for (let b = 0; b < 256; b++) {
    rolling ^= polynomial(a, b, 0x11d);
    assert.equal(state.accumulate(a | 0x80000100, b | 0x7fffff00), rolling);
    assert.equal(bytes[cell], rolling);
    calls++;
  }
}
assert.equal(bytes[cell + 1], 77);
assert.equal(rolling, 0);
assert.equal(state.accumulate(128, 2), 29);
bytes[offset] = 0;
assert.equal(state.accumulate(1, 1), 29);
bytes[offset] = 1;
assert.equal(state.accumulate(1, 1), 28);
console.log({ triples, calls, afterGrowthAndWrite: rolling, corrupt: 29, repaired: 28 });

const { triangle } = load('triangle');
let valid = 0, accepted = 0, invalid = 0, optima = 0, unsoundWithoutBalance = 0;
for (let bits = 0; bits < 2 ** 18; bits++) {
  const digits = Array.from({length: 9}, (_, i) => ((bits >> (2 * i)) & 3) - 1);
  const verdict = triangle(bits);
  if (digits.includes(2)) {
    assert.equal(verdict, 2);
    invalid++;
    continue;
  }
  valid++;
  const [x, y, z, a, b, c, f, g, h] = digits;
  const residuals = [y - x - a, z - y - b, x - z - c];
  const balanced = f === g && g === h;
  const tight = residuals.every((r, i) => r === 0 || Math.sign(r) === [f, g, h][i]);
  assert.equal(verdict, Number(balanced && tight));
  const cost = residuals.reduce((s, r) => s + Math.abs(r), 0);
  // The residuals sum to -(a+b+c). The bound is attained by y=x+a, z=y+b.
  const optimal = cost === Math.abs(a + b + c);
  if (optimal) optima++;
  if (verdict) {
    assert.ok(optimal);
    accepted++;
  } else if (!balanced && tight) {
    unsoundWithoutBalance += Number(!optimal);
  }
}
assert.equal(valid, 3 ** 9);
assert.ok(accepted > 0 && accepted < optima && unsoundWithoutBalance > 0);
console.log({ valid, invalid, accepted, optimalInputWitnessPairs: optima,
              nonoptimalIfBalanceOmitted: unsoundWithoutBalance });
