"""The reduced fixture should pass when written as Parquet V1."""

from pathlib import Path
import sys

from reproduce import check


if __name__ == "__main__":
    outcome, count = check(Path(sys.argv[1]), "V1")
    if outcome != "pass" or count == 0:
        raise SystemExit(f"V1 control failed: {outcome}, {count} rows")
    print("Parquet V1 control passed")
