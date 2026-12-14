// Run only the locally constructed, import-free, bounded corpus from decoder.py.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const [, , corpus, predictions] = process.argv;
const inputs = JSON.parse(readFileSync(corpus, 'utf8'));
const rows = readFileSync(predictions, 'utf8').trimEnd().split('\n');
const calls = [[0, 12], [128, 2], [1, 1], [0xffffffff, 0xfffffffe], [65535, 259]];

function sample(bytes) {
  const keys = [0, 1, 65535, 65536, 1048576, 1049088, 1049344, 1049345, bytes.length - 1];
  return keys.map(i => bytes[i] ?? 256);
}

function exercise(binary, name, tally) {
  const mod = new WebAssembly.Module(binary);
  assert.deepEqual(WebAssembly.Module.imports(mod), []);
  let instance;
  try {
    instance = new WebAssembly.Instance(mod);
  } catch (error) {
    if (!(error instanceof WebAssembly.RuntimeError)) throw error;
    return 'uninstantiable';
  }
  const fn = instance.exports[name];
  const bytes = new Uint8Array(instance.exports.memory.buffer);
  const result = [bytes.length, sample(bytes)];
  for (const [x, y] of calls) {
    try {
      result.push(fn(x, y) >>> 0);
      tally.returned++;
    } catch (error) {
      if (!(error instanceof WebAssembly.RuntimeError)) throw error;
      result.push(2 ** 32);
      tally.trapped++;
    }
    result.push(sample(bytes));
  }
  return JSON.stringify(result);
}

let index = 0;
const groups = {};
for (const {name, bytes, mutate, accepted} of inputs) {
  const family = mutate ? name : 'boundaries';
  const tally = groups[family] ??= {
    files: 0, bothInvalid: 0, outsideButValid: 0, instantiationFailed: 0,
    executed: 0, returned: 0, trapped: 0,
  };
  const binary = Uint8Array.from(bytes);
  for (let bit = -1; bit < (mutate ? 8 * bytes.length : 0); bit++) {
    if (bit >= 0) binary[bit >> 3] ^= 1 << (bit & 7);
    const expected = rows[index++];
    const valid = WebAssembly.validate(binary);
    const location = family + ' bit ' + bit + ' row ' + index;
    if (mutate && bit === -1) assert.match(expected, /^\[/, location);
    if (accepted !== undefined) assert.equal(expected !== 'outside', accepted, location);
    tally.files++;
    if (expected === 'outside') {
      if (valid) tally.outsideButValid++;
      else tally.bothInvalid++;
    } else {
      assert.ok(valid, location);
      const actual = exercise(binary, name, tally);
      assert.equal(actual, expected, location);
      if (actual === 'uninstantiable') tally.instantiationFailed++;
      else tally.executed++;
    }
    if (bit >= 0) binary[bit >> 3] ^= 1 << (bit & 7);
  }
}
assert.equal(index, rows.length);
console.log(JSON.stringify(groups, null, 2));
