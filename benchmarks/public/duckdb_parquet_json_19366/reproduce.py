"""Fictional CSV-wrapped variant of DuckDB issue 19366's public trigger."""

import csv
from pathlib import Path
import sys
import tempfile

import duckdb


def check(path: Path, parquet_version: str = "V2") -> tuple[str, int]:
    with path.open(newline="", encoding="utf-8") as handle:
        records = list(csv.DictReader(handle))
    with tempfile.TemporaryDirectory(prefix="bugseed-parquet-json-") as folder:
        root = Path(folder)
        with duckdb.connect() as database:
            for row in records:
                source = root / "input.json"
                parquet = root / "input.parquet"
                source.write_text(row["payload"], encoding="utf-8")
                parquet.unlink(missing_ok=True)
                try:
                    database.execute(
                        "COPY (FROM read_json_auto(?, sample_size=-1, map_inference_threshold=-1)) "
                        f"TO '{parquet.as_posix()}' (FORMAT PARQUET, COMPRESSION ZSTD, "
                        f"PARQUET_VERSION {parquet_version})",
                        [str(source)],
                    )
                    database.read_parquet(str(parquet)).fetchall()
                except duckdb.Error as error:
                    if (isinstance(error, duckdb.InvalidInputException)
                            and "Invalid JSON found in Parquet file" in str(error)
                            and "input length is 0" in str(error)):
                        return "selected", len(records)
                    return "other", len(records)
    return "pass", len(records)


if __name__ == "__main__":
    result, _ = check(Path(sys.argv[1]))
    if result == "selected":
        print("BUGSEED:PARQUET_V2_EMPTY_JSON", file=sys.stderr)
        raise SystemExit(1)
    if result == "other":
        print("BUGSEED:OTHER_ENGINE_ERROR", file=sys.stderr)
        raise SystemExit(2)
