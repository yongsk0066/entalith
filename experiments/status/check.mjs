import assert from 'node:assert/strict';
import { execFileSync, spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { copyFileSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { reviewEdits } from './session.mjs';

const input = name => new URL(name, import.meta.url);
const cli = fileURLToPath(input('../../bin/entalith'));
const goal = JSON.parse(readFileSync(input('goal.json')));
const other = '5851843e4d8829793e7c3f5dc8b92df8be7ee4ac7ce590ae60c2844a0b7c1bcb';
const work = mkdtempSync(join(tmpdir(), 'status-byte-'));

function build(name, text, expected) {
  writeFileSync(join(work, 'toggle.rs'), text);
  execFileSync('cargo', ['+1.100.0', 'build', '--offline', '--locked', '--release',
                         '--target', 'wasm32-unknown-unknown', '--target-dir', name], {cwd: work});
  const path = join(work, name, 'wasm32-unknown-unknown/release/toggle.wasm');
  const bytes = readFileSync(path);
  assert.equal(createHash('sha256').update(bytes).digest('hex'), expected);
  console.log(name, bytes.length, expected);
  const {memory, toggle} = new WebAssembly.Instance(new WebAssembly.Module(bytes)).exports;
  return {path, toggle, data: new Uint8Array(memory.buffer)};
}

function compare(first, second) {
  const cell = 1048576;
  let changed = 0;
  for (let state = 0; state < 256; state++) {
    for (let mask = 0; mask < 256; mask++) {
      for (let delta = 0; delta < 256; delta++) {
        first.data[cell] = second.data[cell] = state;
        const a = first.toggle(mask, delta);
        const b = second.toggle(mask, delta);
        assert.equal(a, ((state ^ mask) + delta) & 255);
        assert.equal(b, ((state + delta) & 255) ^ mask);
        assert.equal(first.data[cell], a);
        assert.equal(second.data[cell], b);
        changed += Number(a !== b);
      }
    }
  }
  console.log(changed, 'different answers in', 256 ** 3, 'byte triples');
  assert.equal(changed, 14537728);
}

function run(status, ...args) {
  const r = spawnSync(cli, [...args, '--json'], {cwd: work, encoding: 'utf8'});
  if (r.error) throw r.error;
  assert.equal(r.status, status === 'REJECTED' ? 1 : 0, r.stderr || r.stdout.slice(-500));
  const report = JSON.parse(r.stdout);
  assert.equal(report.status, status, report.reason);
  assert.equal(report.approved, status !== 'REJECTED');
  console.log(report.status, report.reason ?? report.goal);
  return report;
}

try {
  for (const file of ['Cargo.lock', 'Cargo.toml', 'toggle.ent', 'goal.json']) {
    copyFileSync(input(file), join(work, file));
  }
  const source = readFileSync(input('toggle.rs'), 'utf8');
  const edited = source.replace('(before ^ (mask as u8)).wrapping_add(delta as u8)',
                                'before.wrapping_add(delta as u8) ^ (mask as u8)');
  const first = build('maskFirst', source, goal.image_sha256);
  const second = build('addFirst', edited, other);
  compare(first, second);

  const original = ['verify', 'toggle.ent', '--expect', 'goal.json', '--artifact'];
  const initial = run('ACCEPTED', ...original, first.path, '--bundle', 'first.vproof');
  run('AUDITED', 'audit', 'first.vproof', '--source', 'toggle.ent', '--expect', 'goal.json');
  const mismatch = run('REJECTED', ...original, second.path);
  assert.match(mismatch.reason, /SHA-256/);

  // Keep every event, but deliberately select the second file and label.
  const revised = {...structuredClone(goal), image_sha256: other, build: 'addFirst'};
  const stale = readFileSync(input('toggle.ent'), 'utf8').replace('maskFirst', revised.build);
  writeFileSync(join(work, 'revised.ent'), stale);
  writeFileSync(join(work, 'revised.json'), JSON.stringify(revised));
  const changed = ['verify', 'revised.ent', '--expect', 'revised.json', '--artifact', second.path];
  const wrong = run('REJECTED', ...changed);
  const unchanged = structuredClone(revised);
  assert.equal(wrong.span.line, 13);
  assert.match(wrong.reason, /expected return 127, observed 129/);

  // Check separately predicted results. Never copy from a verifier report.
  const repaired = stale.replaceAll('127;', '129;')
    .replace('128 1 returns 0;', '128 1 returns 2;')
    .replace('equals 0;\n}', 'equals 2;\n}');
  for (const [i, v] of [[7, 129], [8, 129], [10, 2], [11, 2]]) {
    const event = revised.events[i];
    event[event.length - 1] = v;
  }
  writeFileSync(join(work, 'revised.ent'), repaired);
  writeFileSync(join(work, 'revised.json'), JSON.stringify(revised));
  const replacement = run('ACCEPTED', ...changed, '--bundle', 'second.vproof');
  run('AUDITED', 'audit', 'second.vproof', '--source', 'revised.ent',
      '--expect', 'revised.json', '--artifact', second.path);
  const text = readFileSync(input('toggle.ent'));
  await reviewEdits(cli, work, [
    {source: text, expected: goal, program: first.path, report: initial, packet: 'first.vproof'},
    {source: text, expected: goal, program: second.path, report: mismatch},
    {source: stale, expected: unchanged, program: second.path, report: wrong},
    {source: repaired, expected: revised, program: second.path, report: replacement, packet: 'second.vproof'}
  ]);
} finally {
  rmSync(work, {recursive: true, force: true});
}
