"""Tiny synthetic registry for the publication cutoff, exact slugs and tie breaks."""
import io
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from population import population, rank


class Ranking(unittest.TestCase):
    def setUp(self):
        self.tables = {
            "metadata.json": '{"timestamp":"2026-12-16T01:00:00Z"}',
            "data/crates.csv": """name,id,repository
Alpha,1,public
Beta,2,public
Gamma,3,public
Empty,4,
New,5,public
Outside,6,public
""",
            "data/versions.csv": """crate_id,num,yanked,created_at
1,2.0.0,f,2026-12-14 17:20:49.01+00
1,1.1.0,f,2026-12-15 01:00:00+00
1,3.0.0,t,2026-12-15 09:00:00+00
1,2.1.0-rc,f,2026-12-15 10:00:00+00
2,0.1.0+def,f,2026-12-15T01:00:00Z
2,0.1.0+abc,f,2026-12-15T01:00:00Z
2,0.0.9,f,2026-12-15T01:00:00Z
3,0.0.1,f,2026-12-15T23:59:59.999999Z
4,0.0.1,f,2026-12-15T14:00:00Z
5,0.0.1,f,2026-12-16T09:00:00+09:00
6,0.0.1,f,2026-12-15T00:00:00Z
""",
            "data/categories.csv": "id,slug\n7,encoding\n8,parser-implementations\n9,compression\n10,encoding::sub\n",
            "data/crates_categories.csv": "category_id,crate_id\n7,1\n8,1\n8,2\n9,3\n7,4\n7,5\n10,6\n",
            "data/crate_downloads.csv": "crate_id,downloads\n2,50\n1,50\n4,60\n5,99\n6,90\n",
        }

    def ordered(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / "data.tar.gz"
            with tarfile.open(archive, "w:gz") as tar:
                for name, content in self.tables.items():
                    member = tarfile.TarInfo("snapshot/" + name)
                    data = content.encode()
                    member.size = len(data)
                    tar.addfile(member, io.BytesIO(data))
            return population(rank(archive)[1])

    def test_population(self):
        expected = b"name\tversion\tdownloads\nAlpha\t1.1.0\t50\nBeta\t0.1.0+abc\t50\nGamma\t0.0.1\t0\n"
        self.assertEqual(self.ordered(), expected)
        self.tables = dict(reversed(list(self.tables.items())))
        self.assertEqual(self.ordered(), expected)
        self.tables["data/crate_downloads.csv"] += "3,51\n"
        self.assertEqual(self.ordered().splitlines()[1], b"Gamma\t0.0.1\t51")

    def test_incomplete(self):
        del self.tables["data/crate_downloads.csv"]
        with self.assertRaisesRegex(ValueError, "incomplete snapshot"):
            self.ordered()

    def test_date(self):
        self.tables["metadata.json"] = '{"timestamp":"2026-12-15T23:59:59Z"}'
        with self.assertRaisesRegex(ValueError, "wrong dump day"):
            self.ordered()


if __name__ == "__main__":
    unittest.main()
