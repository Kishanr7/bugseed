"""Verify the reduced malformed witness and a repaired-input control."""

import os
from pathlib import Path
import subprocess
import sys
import tempfile


def invoke(script: Path, fixture: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(script), str(fixture)], capture_output=True,
                          text=True, timeout=120, check=False, env=os.environ.copy())


def main(script: Path, witness: Path) -> None:
    selected = invoke(script, witness)
    assert selected.returncode == 1, (selected.returncode, selected.stderr[-500:])
    assert "success-to-CAST_INVALID_INPUT" in selected.stderr
    with tempfile.TemporaryDirectory(prefix="bugseed-spark-version-control-") as directory:
        repaired = Path(directory) / "records.csv"
        repaired.write_text("record_id,raw_value\nrepaired,42\n", encoding="utf-8")
        control = invoke(script, repaired)
    assert control.returncode == 0, (control.returncode, control.stderr[-500:])
    print("Cross-version witness and repaired-input control passed")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
