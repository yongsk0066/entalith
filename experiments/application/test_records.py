"""Exercise the numerical input boundary separately from the Lean replay."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from records import CASES, HERE, SHAPES, read, records, tables


class Returns(unittest.TestCase):
    def test_all_bits_in_wire_order(self):
        for domain, (n, width) in SHAPES.items():
            rows, _ = read(domain)
            for name, data in zip(CASES, records(domain), strict=True):
                with self.subTest(domain=domain, case=name):
                    cols = data["columns"]
                    self.assertEqual(len(cols), 8 * width)
                    self.assertTrue(all(col.bit_length() <= 2**n for col in cols))
                    # Reconstitute bytes starting at slot zero. The kernel sees only the columns.
                    actual = bytearray(len(rows[name]))
                    for j, col in enumerate(cols):
                        for i in range(2**n):
                            if col & (1 << i):
                                actual[width * i + j // 8] |= 1 << (j % 8)
                    self.assertEqual(actual, rows[name])

    def test_record_and_control(self):
        for domain, (n, width) in SHAPES.items():
            if domain == "join":
                selected, negative, mask = 3729, 3730, 0xffff
            else:
                selected, negative, mask = 0x42, 0x0a, 0xfffffffff7ffff00
            for data in records(domain):
                def observe(i):
                    return sum(((col >> i) & 1) << j for j, col in enumerate(data["columns"])) & mask
                self.assertLess(max(selected, negative), 2**n)
                self.assertLess(mask, 2**(8*width))
                self.assertEqual(observe(selected), data["retained"])
                self.assertEqual(observe(negative), data["control"])
                self.assertNotEqual(data["retained"], data["control"])

    def test_changed_input(self):
        for domain in SHAPES:
            raw = (HERE / domain / "returns.tsv").read_bytes()
            _, pins = read(domain)
            lines = raw.splitlines(keepends=True)
            for damage in (lines[:-1], lines + [lines[-1]], [lines[0], lines[2], lines[1], *lines[3:]],
                           [lines[0], lines[1], *lines[1:-1]], [lines[0], b"bad\n", *lines[2:]]):
                with self.assertRaises(ValueError):
                    tables(domain, b"".join(damage), pins)
            for column in range(1, 4):
                fields = lines[-1].split(b"\t")
                fields[column] = b"f" + fields[column][1:] if fields[column][0] != 102 else b"0" + fields[column][1:]
                with self.assertRaisesRegex(ValueError, "different measured table"):
                    tables(domain, b"".join(lines[:-1]) + b"\t".join(fields), pins)


if __name__ == "__main__":
    unittest.main()
