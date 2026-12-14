import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';

function load(name) {
  const bytes = readFileSync(join(process.argv[2], name + '.wasm'));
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
function differences(modulus) {
  let mismatches = 0;
  for (let a = 0; a < 256; a++) {
    for (let b = 0; b < 256; b++) {
      if (gf.product(a, b) !== polynomial(a, b, modulus)) mismatches++;
    }
  }
  return mismatches;
}
assert.equal(differences(0x11d), 0);
assert.equal(gf.product(256, 1), 0);
const wrongField = differences(0x11b);
assert.ok(wrongField > 0);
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
