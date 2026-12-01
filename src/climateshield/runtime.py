"""Record elapsed time and observed process working set for each command."""

import json
import time
from contextlib import contextmanager
from datetime import UTC, datetime
from threading import Event, Thread

import psutil


@contextmanager
def measured(root, stage, *, namespace=""):
    process = psutil.Process()
    stop = Event()
    peak = process.memory_info().rss

    def sample():
        nonlocal peak
        while not stop.wait(0.2):
            peak = max(peak, process.memory_info().rss)

    start = time.perf_counter()
    observer = Thread(target=sample, daemon=True)
    observer.start()
    error = None
    try:
        yield
    except Exception as exc:
        error = f"{type(exc).__name__}: {exc}"
        raise
    finally:
        stop.set()
        observer.join()
        log = root / "artifacts" / namespace / "runtime.jsonl"
        log.parent.mkdir(parents=True, exist_ok=True)
        entry = {
            "stage": stage,
            "utc": datetime.now(UTC).isoformat(),
            "elapsed_seconds": round(time.perf_counter() - start, 3),
            "sampled_peak_rss_mib": round(max(peak, process.memory_info().rss) / 1024**2, 1),
            "error": error,
        }
        with log.open("a", encoding="utf-8") as file:
            file.write(json.dumps(entry) + "\n")
        print(f"Stage record: {entry}", flush=True)
