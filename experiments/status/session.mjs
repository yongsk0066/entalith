// A real edit stream. Keep the filenames, change the bytes after each reply.
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { existsSync, readFileSync, utimesSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { createInterface } from 'node:readline';

export async function reviewEdits(cli, work, edits) {
  const proc = spawn(cli, ['session', '--json'], {
    cwd: work, stdio: ['pipe', 'pipe', 'inherit'], timeout: 420_000
  });
  const closed = once(proc, 'close');
  const replies = createInterface({input: proc.stdout, crlfDelay: Infinity})[Symbol.asyncIterator]();
  const paths = {source: 'current.ent', expect: 'current.json', artifact: 'current.wasm'};
  const put = (name, data) => {
    const path = join(work, name);
    writeFileSync(path, data);
    utimesSync(path, 1_700_000_000, 1_700_000_000);
  };
  try {
    // Restore the initial inputs last. Approval has to survive a fresh replay.
    for (const [index, edit] of [...edits, edits[0]].entries()) {
      const {source, expected, program, report, packet} = edit;
      put(paths.source, source);
      put(paths.expect, JSON.stringify(expected));
      put(paths.artifact, readFileSync(program));
      const bundle = 'review-' + index + '.vproof';
      proc.stdin.write(JSON.stringify({...paths, bundle}) + '\n');
      const reply = await replies.next();
      assert(!reply.done, 'session ended before edit ' + index);
      const item = JSON.parse(reply.value);
      assert.equal(item.sequence, index + 1);
      assert.equal(item.closed, false);
      assert.deepEqual(item.report, report);
      if (!report.inputs_sha256) {
        assert.equal(item.build, null); // image digest mismatch before replay
      } else if (index) {
        assert.equal(item.build.compiled.length, 0);
        assert(item.build.restored.length > 0);
      } else {
        assert(item.build.compiled.length > 0);
        assert.equal(item.build.restored.length, 0);
      }
      const path = join(work, bundle);
      if (packet) assert.deepEqual(readFileSync(path), readFileSync(join(work, packet)));
      else assert(!existsSync(path));
    }
    proc.stdin.end();
    assert.equal((await replies.next()).done, true);
    assert.deepEqual(await closed, [1, null]);
    console.log('Same paths, five matching reports, three matching packets');
  } finally {
    if (proc.exitCode === null && proc.signalCode === null) proc.kill();
    await closed;
  }
}
