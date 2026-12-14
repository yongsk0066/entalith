// Standalone producer and engine comparison. The verifier receives plain data.
import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { join, resolve } from 'node:path'

const [out, option] = process.argv.slice(2)
assert(out && (option === undefined || option === '--assemble'))
const work = resolve(out)
mkdirSync(work, { mode: 0o700 })
const put = (name, value) => writeFileSync(join(work, name), value, { flag: 'wx' })
const read = name => readFileSync(new URL(name, import.meta.url), 'utf8')
const required = JSON.parse(read('payload.json'))
const marker = { ...required, image_sha256: '2a1cd4437292948ace2bfd1a16703f9d72aa2939966b6920a88e8c1bee4ce2bd' }
const source = read('clear.ent')
put('clear.ent', source)
put('payload.json', read('payload.json'))
put('marker.json', JSON.stringify(marker, null, 2) + '\n')

// The fourth observation in this separate claim exhibits the erroneous flag.
const seen = structuredClone(marker)
seen.events[3] = ['byte', 65535, 1]
put('seen.json', JSON.stringify(seen, null, 2) + '\n')
put('seen.ent', source.replace('trap 65535 42;\n  byte 65535 equals 0;',
                               'trap 65535 42;\n  byte 65535 equals 1;'))

const header = '0061736d0100000001070160027f7f017f03020100050301000107140206' +
               '6d656d6f72790200077075626c69736800000a17011500'
const flag = ['(i32.store8 (local.get 0) (i32.const 1))', '200041013a0000']
const data = ['(i32.store8 offset=1 (local.get 0) (local.get 1))', '200020013a0001']

for (const [name, goal, writes, after] of [
  ['marker', marker, [flag, data], 1],
  ['payload', required, [data, flag], 0]
]) {
  const wat = ['(module', '  (memory (export "memory") 1)',
               '  (func (export "publish") (param i32 i32) (result i32)',
               ...writes.map(row => '    ' + row[0]),
               '    (i32.load8_u offset=1 (local.get 0))))'].join('\n') + '\n'
  const binary = Buffer.from(header + writes.map(row => row[1]).join('') + '20002d00010b', 'hex')
  assert.equal(createHash('sha256').update(binary).digest('hex'), goal.image_sha256)
  put(name + '.wat', wat)
  if (option === '--assemble') {
    const output = join(work, name + '.wasm')
    execFileSync('wasm-as', [join(work, name + '.wat'), '-o', output])
    assert.deepEqual(readFileSync(output), binary)
  } else put(name + '.wasm', binary)

  // Every run starts with an empty record at the edge of a fresh page.
  const program = new WebAssembly.Module(binary)
  for (let value = 0; value < 256; value++) {
    const { memory, publish } = new WebAssembly.Instance(program).exports
    const before = new Uint8Array(memory.buffer)
    assert.equal(before.length, 65536)
    assert.equal(before[65535], 0)
    assert.throws(() => publish(65535, value), WebAssembly.RuntimeError)
    assert.equal(before[65535], after)
    assert.equal(memory.grow(1), 1)
    assert.equal(publish(65535, value), value)
    assert.deepEqual([...new Uint8Array(memory.buffer, 65535, 2)], [1, value])
  }
  console.log(name, binary.length, 'bytes, flag after trap', after, 'for 256 payloads')
}
