// A finite check of the masked expression interpreter. Vary addition trees,
// input order, modular constants, mask bits and the side holding the mask.
import assert from 'node:assert/strict';

function permutations(xs) {
  if (xs.length === 1) return [xs];
  return xs.flatMap((x, i) =>
    permutations(xs.filter((_, j) => i !== j)).map(tail => [x, ...tail]));
}

function trees([a, b, c, d]) {
  const add = 0x6a;
  return d ? [
    [...a, ...b, add, ...c, ...d, add, add],
    [...a, ...b, ...c, ...d, add, add, add],
    [...a, ...b, add, ...c, add, ...d, add],
  ] : [
    [...a, ...b, add, ...c, add],
    [...a, ...b, ...c, add, add],
  ];
}

export function grid(assemble) {
  const rows = [], expected = [], seen = new Set();
  const points = [[0, 0], [1, 0], [0, 1], [1, 1], [0, 255], [250, 100],
    [255, 254], [255, 255], [256, 256], [0xffffffff, 1], [0xffffffff, 0xffffffff]];
  function compare(ops, supported, sameOnBytes) {
    const bytes = assemble(ops);
    const key = bytes.toString('hex');
    assert(!seen.has(key));
    seen.add(key);
    const call = new WebAssembly.Instance(new WebAssembly.Module(bytes)).exports.pair_mean;
    let errors = 0;
    for (let x = 0; x < 256; x++) {
      for (let y = 0; y < 256; y++) {
        if (call(x, y) !== 2 * Math.round((x + y) / 2)) errors++;
      }
    }
    assert.equal(errors === 0, sameOnBytes, key);
    rows.push([...bytes]);
    expected.push([supported, points.map(([x, y]) => call(x, y) >>> 0)]);
  }
  const x = [0x20, 0], y = [0x20, 1], and = 0x71;
  // Signed LEB32 encodings of 510, -2, 1022, 3070, 254 and 511.
  const masks = [[0xfe, 3], [0x7e], [0xfe, 7], [0xfe, 23], [0xfe, 1], [0xff, 3]];
  // The offsets are 1, (-1) + 2 and (-26) + 27 respectively.
  const offsets = [[[0x41, 1]], [[0x41, 0x7f], [0x41, 2]], [[0x41, 102], [0x41, 27]]];
  for (const bias of offsets) {
    for (const leaves of permutations([x, y, ...bias])) {
      for (const sum of trees(leaves)) {
        for (const [i, mask] of masks.entries()) {
          compare([...sum, 0x41, ...mask, and], i < 4, i < 4);
          compare([0x41, ...mask, ...sum, and], i < 4, i < 4);
        }
        // Equivalent on all inputs but outside the language of the analyzer.
        compare([...sum, 0x41, ...masks[0], and, 0x41, 0, 0x73], false, true);
      }
    }
  }
  assert.equal(rows.length, 2028);
  return {points, rows, expected};
}
