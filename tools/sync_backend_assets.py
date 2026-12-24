"""Copy the original course runtime inputs into the standalone backend.

Run after changing original algorithms, datasets or recorded evidence. --check
verifies byte equality without writing. Deployment never needs the repo parent.
"""
import argparse
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
FILES = {
    "src/algorithms.py": "core/algorithms.py",
    "src/datasets.py": "core/datasets.py",
    **{f"data/{name}": f"data/{name}" for name in (
        "moby_dick.txt", "server_log.txt", "server_log_ground_truth.json",
        "case_study_validation.json", "environment_info.json", "server_log_excerpt_30.txt",
        "raw_timing_results.csv", "raw_collision_results.csv", "raw_memory_results.csv",
    )},
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    stale = []
    for source, target in FILES.items():
        src, dst = ROOT / source, ROOT / "backend" / target
        if args.check:
            if not dst.is_file() or dst.read_bytes() != src.read_bytes():
                stale.append(target)
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
    if stale:
        raise SystemExit("Backend snapshots are stale: " + ", ".join(stale))
    print(f"{'Verified' if args.check else 'Synced'} {len(FILES)} backend runtime files.")


if __name__ == "__main__":
    main()
