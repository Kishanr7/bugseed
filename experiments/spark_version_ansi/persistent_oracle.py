"""Candidate observer that amortizes two local Spark startups."""

import json
import os
from pathlib import Path
import queue
import subprocess
import tempfile
import threading

from bugseed import write_tables
from experiments.spark_version_ansi.compare_versions import VERSIONS, classify


class Worker:
    def __init__(self, source: Path, version: str, variable: str):
        interpreter = os.environ.get(variable)
        if not interpreter or not Path(interpreter).is_file():
            raise RuntimeError(f"{variable} must name a Python executable with PySpark {version}")
        environment = os.environ.copy()
        environment["PYSPARK_PYTHON"] = interpreter
        environment["PYSPARK_DRIVER_PYTHON"] = interpreter
        environment.setdefault("SPARK_LOCAL_IP", "127.0.0.1")
        self.process = subprocess.Popen(
            [interpreter, str(source / "spark_version_worker.py"), version],
            cwd=source, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, text=True, bufsize=1, env=environment)
        self.responses: queue.Queue[str | None] = queue.Queue()
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self) -> None:
        assert self.process.stdout is not None
        for line in self.process.stdout:
            if line.startswith("{"):
                self.responses.put(line)
        self.responses.put(None)

    def evaluate(self, path: Path) -> dict:
        if self.process.poll() is not None or self.process.stdin is None:
            raise RuntimeError("persistent Spark worker exited")
        self.process.stdin.write(json.dumps({"path": str(path.resolve())}) + "\n")
        self.process.stdin.flush()
        line = self.responses.get(timeout=55)
        if line is None:
            raise RuntimeError("persistent Spark worker closed stdout")
        response = json.loads(line)
        if "worker_error" in response or response.get("outcome", {}).get("status") not in {"ok", "error"}:
            raise RuntimeError("persistent Spark worker returned an invalid result")
        return response

    def close(self) -> None:
        if self.process.poll() is None and self.process.stdin is not None:
            try:
                self.process.stdin.write('{"stop":true}\n')
                self.process.stdin.flush()
                self.process.wait(timeout=15)
            except (BrokenPipeError, subprocess.TimeoutExpired):
                self.process.terminate()
                self.process.wait(timeout=10)


class PersistentVersionOracle:
    def __init__(self, source: Path):
        self.workers = []
        try:
            for details in VERSIONS:
                self.workers.append(Worker(source, *details))
        except Exception:
            self.close()
            raise

    def __call__(self, root: Path, case: dict, tables: dict) -> str:
        with tempfile.TemporaryDirectory(prefix="bugseed-persistent-candidate-") as directory:
            candidate = Path(directory)
            write_tables(candidate, case, tables)
            fixture = candidate / case["inputs"][0]["path"]
            old, new = (worker.evaluate(fixture) for worker in self.workers)
        code, _ = classify(old["outcome"], new["outcome"])
        return {0: "pass", 1: "selected_failure"}.get(code, "different_failure")

    def close(self) -> None:
        for worker in self.workers:
            worker.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()
