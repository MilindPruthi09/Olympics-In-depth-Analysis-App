"""Check that the dataset files are present, or explain how to add them.

The repository contains ``Dataset/noc_regions.csv`` and a compressed
``Dataset/athlete_events.zip`` (or ``athlete_events.csv.gz``). The raw
``athlete_events.csv`` is about 40 MB, which is above GitHub's 25 MB
limit for browser uploads, so the compressed copy is what gets committed.
pandas reads the compressed file directly; do not extract it.

Usage:
    python scripts/download_data.py

If the files are missing and the Kaggle CLI is installed/configured, this
script downloads the source dataset. Otherwise it prints manual steps.
"""

import shutil
import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_DIR = BASE_DIR / "Dataset"
ATHLETE_EVENTS_CANDIDATES = (
    DATASET_DIR / "athlete_events.csv.gz",
    DATASET_DIR / "athlete_events.zip",
    DATASET_DIR / "athlete_events.csv",
)
NOC_REGIONS = DATASET_DIR / "noc_regions.csv"
KAGGLE_DATASET = "heesoo37/120-years-of-olympic-history-athletes-and-results"
KAGGLE_URL = f"https://www.kaggle.com/datasets/{KAGGLE_DATASET}"


def find_athlete_events() -> Path | None:
    return next((path for path in ATHLETE_EVENTS_CANDIDATES if path.exists()), None)


def missing_files() -> list[str]:
    missing = []
    if find_athlete_events() is None:
        missing.append(
            "athlete_events.zip (or athlete_events.csv.gz / athlete_events.csv)"
        )
    if not NOC_REGIONS.exists():
        missing.append("noc_regions.csv")
    return missing


def main() -> int:
    DATASET_DIR.mkdir(parents=True, exist_ok=True)
    missing = missing_files()
    if not missing:
        print(f"Dataset ready in {DATASET_DIR}")
        print(f"  athlete data: {find_athlete_events().name}")
        print(f"  region map:   {NOC_REGIONS.name}")
        return 0

    print("Missing dataset files:", ", ".join(missing))
    print(f"They must be placed in: {DATASET_DIR}\n")

    if shutil.which("kaggle"):
        command = [
            "kaggle", "datasets", "download", "-d", KAGGLE_DATASET,
            "-p", str(DATASET_DIR), "--unzip",
        ]
        print("Kaggle CLI detected. Running:")
        print(" ", " ".join(command))
        result = subprocess.run(command, check=False)
        if result.returncode == 0 and not missing_files():
            print("Download complete. Run the app with: streamlit run app.py")
            return 0
        print("\nKaggle CLI download did not complete "
              "(check your kaggle.json API credentials).")

    print("Manual setup steps:")
    print(f"  1. Open {KAGGLE_URL}")
    print("  2. Download the dataset zip (free Kaggle account required).")
    print("  3. Copy noc_regions.csv into Dataset/.")
    print("  4. For athlete_events.csv, either copy the raw CSV into Dataset/")
    print("     for local use, or compress that single file as")
    print("     athlete_events.zip / athlete_events.csv.gz for GitHub.")
    print("  5. Rerun this script to verify, then: streamlit run app.py")
    return 1


if __name__ == "__main__":
    sys.exit(main())
