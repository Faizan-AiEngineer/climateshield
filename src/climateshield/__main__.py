"""Run an explicit research stage. The app never invokes this entry point."""

import argparse
import os
from pathlib import Path

for variable in (
    "OMP_NUM_THREADS",
    "MKL_NUM_THREADS",
    "OPENBLAS_NUM_THREADS",
    "BLIS_NUM_THREADS",
    "NUMEXPR_NUM_THREADS",
    "GDAL_NUM_THREADS",
):
    os.environ[variable] = "1"

from .runtime import measured  # noqa: E402


def main():
    parser = argparse.ArgumentParser(prog="python -m climateshield")
    parser.add_argument(
        "stage",
        choices=(
            "acquire",
            "prepare",
            "benchmark",
            "expose",
            "report",
            "v2-acquire",
            "v2-atlas",
            "v2-benchmark",
            "v2-exposure",
            "v2-report",
        ),
    )
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument(
        "--available",
        action="store_true",
        help="Build an explicitly incomplete data foundation if core inputs exist",
    )
    args = parser.parse_args()
    root = args.root.resolve()
    if not (root / "configs" / "pilot.json").is_file():
        parser.error("Expected an existing ClimateShield repository")
    if args.stage.startswith("v2-"):
        from .atlas import run_atlas
        from .atlas_acquire import acquire_atlas
        from .exposure_v2 import run_exposure_v2
        from .report_v2 import run_report_v2
        from .transfer import run_transfer

        stages = {
            "v2-acquire": acquire_atlas,
            "v2-atlas": run_atlas,
            "v2-benchmark": run_transfer,
            "v2-exposure": run_exposure_v2,
            "v2-report": run_report_v2,
        }
        with measured(root, args.stage, namespace="v2"):
            stages[args.stage](root)
        return
    with measured(root, args.stage):
        if args.stage == "acquire":
            from .registry import acquire

            acquire(root)
        elif args.stage == "prepare":
            from .processing import prepare

            prepare(root, allow_incomplete=args.available)
        elif args.stage == "benchmark":
            from .models import benchmark

            benchmark(root)
        elif args.stage == "expose":
            from .exposure import run_exposure

            run_exposure(root)
        else:
            from .report import build_report

            build_report(root)


if __name__ == "__main__":
    main()
