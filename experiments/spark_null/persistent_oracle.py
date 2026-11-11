"""Persistent candidate observer for the same-version Spark null proof."""

import json
import os
from pathlib import Path
import queue
import subprocess
import sys
import tempfile
import threading

from bugseed import write_tables


class PersistentSparkNullOracle:
    def __init__(self, source: Path):
        environment = os.environ.copy()
        environment["PYSPARK_PYTHON"] = sys.executable
        environment["PYSPARK_DRIVER_PYTHON"] = sys.executable
        environment.setdefault("SPARK_LOCAL_IP", "127.0.0.1")
        self.process = subprocess.Popen(
            [sys.executable, str(source / "spark_worker.py")], cwd=source,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            text=True, bufsize=1, env=environment)
        self.responses: queue.Queue[str | None] = queue.Queue()
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self) -> None:
        assert self.process.stdout is not None
        for line in self.process.stdout:
            if line.startswith("{"):
                self.responses.put(line)
        self.responses.put(None)

    def evaluate_path(self, path: Path) -> str:
        if self.process.poll() is not None or self.process.stdin is None:
            raise RuntimeError("persistent Spark worker exited")
        self.process.stdin.write(json.dumps({"path": str(path.resolve())}) + "\n")
        self.process.stdin.flush()
        line = self.responses.get(timeout=55)
        if line is None:
            raise RuntimeError("persistent Spark worker closed stdout")
        response = json.loads(line)
        if response.get("pyspark_version") != "4.2.0" or "result" not in response:
            raise RuntimeError("persistent Spark worker returned an invalid result")
        kind = response["result"].get("kind")
        return "selected_failure" if kind == "rows" else "pass" if kind == "equal" else "different_failure"

    def __call__(self, root: Path, case: dict, tables: dict) -> str:
        with tempfile.TemporaryDirectory(prefix="bugseed-spark-null-candidate-") as directory:
            candidate = Path(directory)
            write_tables(candidate, case, tables)
            return self.evaluate_path(candidate / case["inputs"][0]["path"])

    def close(self) -> None:
        if self.process.poll() is None and self.process.stdin is not None:
            try:
                self.process.stdin.write('{"stop":true}\n')
                self.process.stdin.flush()
                self.process.wait(timeout=15)
            except (BrokenPipeError, subprocess.TimeoutExpired):
                self.process.terminate()
                self.process.wait(timeout=10)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()
