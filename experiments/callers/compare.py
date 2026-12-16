"""Compare two numeric captures after each has passed its own replay."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "tools")]
from receipt import compare, read
from replay import Review


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=Path)
    parser.add_argument("second", type=Path)
    parser.add_argument("--expect", nargs=2, required=True, help="independent manifest digests in order")
    args = parser.parse_args()
    review = Review.load()
    records = [read(path, review, digest) for path, digest in
               zip((args.first, args.second), args.expect, strict=True)]
    print(json.dumps(compare(*records), sort_keys=True))


if __name__ == "__main__":
    main()
