// Build the programs and obtain an oracle from an independent Wasm engine.
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {copyFileSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join, resolve} from 'node:path';
import {grid} from './variants.mjs';

if (process.argv.length !== 3) throw Error('supply a fresh output directory');
const out = resolve(process.argv[2]);
mkdirSync(out);
const input = file => new URL(file, import.meta.url);
const scratch = mkdtempSync(join(tmpdir(), 'mean-'));

function build(label, source, name = 'pair_mean') {
  writeFileSync(join(scratch, 'pair_mean.rs'), source);
  const target = 'wasm32-unknown-unknown';
  const env = {...process.env};
  delete env.RUSTFLAGS;
  delete env.CARGO_ENCODED_RUSTFLAGS;
  execFileSync('cargo', ['+1.100.0', 'build', '--offline', '--locked', '--release',
                         '--target', target, '--target-dir', label], {cwd: scratch, env});
  const image = readFileSync(join(scratch, label, target, 'release/pair_mean.wasm'));
  writeFileSync(join(out, label + '.wasm'), image);
  const sha = createHash('sha256').update(image).digest('hex');
  const module = new WebAssembly.Module(image);
  assert.deepEqual(WebAssembly.Module.imports(module), []);
  const {[name]: call, memory} = new WebAssembly.Instance(module).exports;
  console.log(label, image.length, sha);
  return {call, memory: new Uint8Array(memory.buffer), sha};
}

try {
  for (const f of ['Cargo.lock', 'Cargo.toml']) copyFileSync(input(f), join(scratch, f));
  const source = readFileSync(input('pair_mean.rs'), 'utf8');
  const original = build('pair_mean', source);
  const floor = build('floor', source.replace('.wrapping_add(1)', ''));
  const goal = JSON.parse(readFileSync(input('../../goals/sampling/reader.json')));
  assert.equal(original.sha, goal.image_sha256);
  const sensor = build('sensor', readFileSync(input('read_pair.rs'), 'utf8'), 'read_pair');

  // Assemble three controls under the pinned module header. All counts
  // here are one-byte lengths. Each function has zero extra locals.
  const pair = readFileSync(join(out, 'pair_mean.wasm'));
  const x = [0x20, 0], y = [0x20, 1], mask = [0x41, 0xfe, 3], add = 0x6a, and = 0x71;
  const rounded = [add, 0x41, 1, add, ...mask, and];
  function section(body) {
    assert(body.length + 4 < 128);
    return Buffer.from([10, body.length + 4, 1, body.length + 2, 0, ...body, 0x0b]);
  }
  const actual = section([...x, ...y, ...rounded]);
  assert.deepEqual(pair.subarray(-actual.length), actual);
  const assemble = body => Buffer.concat([pair.subarray(0, -actual.length), section(body)]);
  function variant(name, body) {
    const bytes = assemble(body);
    writeFileSync(join(out, name + '.wasm'), bytes);
    console.log(name, bytes.length, createHash('sha256').update(bytes).digest('hex'));
    return new WebAssembly.Instance(new WebAssembly.Module(bytes)).exports.pair_mean;
  }
  const swapped = variant('swapped', [...y, ...x, ...rounded]);
  // 510 & ((x + (-1)) + (y + 2)), with i32 overflow inside the sum.
  const wrapped = variant('wrapped', [...mask, ...x, 0x41, 0x7f, add, ...y, 0x41, 2, add, add, and]);
  // Appending XOR 0 preserves every result but exceeds the supported fragment.
  const outside = variant('outside', [...x, ...y, ...rounded, 0x41, 0, 0x73]);
  writeFileSync(join(out, 'variants.json'), JSON.stringify(grid(assemble)) + '\n');
  const external = JSON.parse(readFileSync(input('sensor.json')));
  assert.equal(sensor.sha, external.image_sha256);
  const [lo, hi] = external.observed;
  const feasible = external.worlds.filter(w => {
    const v = sensor.call(...w.taps);
    return lo <= v && v <= hi;
  });
  assert.deepEqual(feasible.map(w => w.id), [43, 8]);
  assert(feasible.every(w => w.byte === external.decision.unique));
  const values = [];
  let differences = 0, calibrated = 0, sharp = 0;
  original.memory.fill(0xa5);
  for (let x = 0; x <= 255; x++) {
    for (let y = 0; y <= 255; y++) {
      const v = original.call(x, y);
      const changed = floor.call(x, y);
      assert.equal(v, sensor.call(x, y));
      assert.equal(v, swapped(x, y));
      assert.equal(v, wrapped(x, y));
      assert.equal(v, outside(x, y));
      assert.equal(v, 2 * Math.round((x + y) / 2));
      assert.equal(changed, 2 * Math.floor((x + y) / 2));
      values.push(v);
      if (v !== changed) differences++;
      for (let u = Math.max(0, 4*x-1); u <= Math.min(1020, 4*x+1); u++) {
        for (let w = Math.max(0, 4*y-1); w <= Math.min(1020, 4*y+1); w++) {
          const distance = Math.abs(u+w-4*v);
          assert(distance <= 6);
          assert(4*v >= u+w-2 && 4*v <= u+w+6);
          if (distance === 6) sharp++;
          calibrated++;
        }
      }
    }
  }
  assert(original.memory.every(x => x === 0xa5));
  assert.equal(differences, 32768);
  assert.equal(calibrated, 766 ** 2);
  assert.equal(sharp, 32512);
  assert.equal(original.call(1, 2), 4);
  // The two calls agree after masking. Only the second meets the input domain.
  assert.equal(original.call(256, 256), original.call(0, 0));
  assert.equal(sensor.call(256, 256), 512);
  const counts = {pairs: values.length, differences, calibrated, sharp};
  console.log(counts);
  writeFileSync(join(out, 'oracle.json'), JSON.stringify({counts, values}) + '\n');
} finally {
  rmSync(scratch, {recursive: true, force: true});
}
