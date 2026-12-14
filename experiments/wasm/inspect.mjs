import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';

// This is a pinned observation of three builds, never an execution proof.
const dir = process.argv[2];
const digest = data => createHash('sha256').update(data).digest('hex');
const input = file => readFileSync(join(dir, file));
const llvm = (...args) => execFileSync('llvm-objdump', args, { encoding: 'utf8' });
const llvmVersion = llvm('--version').match(/LLVM version ([0-9.]+)/)?.[1];
const rustc = input('rustc-version.txt').toString().match(/commit-hash: (\w+)/)?.[1];
assert.ok(llvmVersion && rustc);

// Only the allocation immediately following gf_mul belongs to this fixture.
// Other functions have their own printed copies of the table.
const mir = input('codec.mir').toString();
const blocks = [...mir.matchAll(/^(fn gf_mul\([^]*?\n\})\n\n(alloc\d+) \(static: GF_TABLES, size: 768, align: 1\) \{([^]*?)\n\}/gm)];
assert.equal(blocks.length, 1);
const [, body, allocation, data] = blocks[0];
assert.ok(body.includes(`{${allocation}:`));
assert.ok(body.startsWith('fn gf_mul(_1: u8, _2: u8) -> u8 {'));
const rows = [...data.matchAll(/0x([0-9a-f]+) │ ([a-f0-9 ]+) │/g)];
const table = Buffer.concat(rows.map(([, offset, line], i) => {
  assert.equal(parseInt(offset, 16), 16 * i);
  const bytes = Buffer.from(line.replaceAll(' ', ''), 'hex');
  assert.equal(bytes.length, 16);
  return bytes;
}));
assert.equal(table.length, 768);

function inspect(name) {
  const file = name + '.wasm';
  const bytes = input(file);
  const asm = llvm('--no-show-raw-insn', '-d', join(dir, file));
  const functions = Number(asm.match(/# (\d+) functions in section/)[1]);
  const lines = asm.split('\n').map(l => l.split('#')[0].trim().replace(/\s+/g, ' '));
  const code = lines.filter(l => /^[0-9a-f]+: /.test(l));
  assert.ok(code.length > 0 && !asm.includes('<unknown>'));
  const histogram = {};
  for (const line of code) {
    const op = line.split(' ')[1];
    histogram[op] = (histogram[op] ?? 0) + 1;
  }
  const module = new WebAssembly.Module(bytes);
  const imports = WebAssembly.Module.imports(module);
  assert.deepEqual(imports, []);
  const { exports } = new WebAssembly.Instance(module);
  assert.equal(typeof exports[name], 'function');
  if (name !== 'triangle') {
    const initial = Buffer.from(exports.memory.buffer, 1048576, 768);
    assert.ok(initial.equals(table), 'MIR table differs from initialized Wasm memory');
    // Mirror the observed lookup with the extracted MIR allocation.
    for (let a = 0; a < 256; a++) {
      for (let b = 0; b < 256; b++) {
        const expected = a && b ? table[table[512 + a] + table[512 + b]] : 0;
        if (name === 'product') {
          assert.equal(exports.product(a, b), expected);
        } else {
          const before = new Uint8Array(exports.memory.buffer)[1049344];
          assert.equal(exports.accumulate(a, b), before ^ expected);
        }
      }
    }
  }
  return {
    bytes: bytes.length, sha256: digest(bytes), functions,
    imports, exports: Object.keys(exports), memoryBytes: exports.memory.buffer.byteLength,
    instructions: code.length, disassemblySha256: digest(code.join('\n')),
    histogram: Object.fromEntries(Object.entries(histogram).sort()),
    ...(name !== 'triangle' ? { code } : {}),
  };
}

const snapshot = {
  rustc, llvmVersion, cargoLock: digest(input('harness/Cargo.lock')),
  gfMul: {
    blocks: body.match(/^ +bb\d+: \{/gm).length,
    switches: body.match(/switchInt\(/g).length,
    bounds: body.match(/assert\(.*index out of bounds/g).length,
    bodySha256: digest(body.replaceAll(allocation, 'TABLE')),
    tableSha256: digest(table),
  },
  product: inspect('product'), accumulate: inspect('accumulate'), triangle: inspect('triangle'),
};
if (process.argv[3] === '--print') {
  console.log(JSON.stringify(snapshot, null, 2));
} else {
  const locked = JSON.parse(readFileSync(new URL('inspection.json', import.meta.url)));
  assert.deepEqual(snapshot, locked);
  console.log('Matched the pinned MIR, initialized table, 65536 products per field export and three Wasm inventories.');
}
