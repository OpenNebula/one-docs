#!/usr/bin/env python3
"""Run a screenshot group with a timestamped output directory."""

from pathlib import Path

from sunstone_screenshots import launcher


REPO_ROOT = Path(__file__).resolve().parents[2]
# Change this path to move all launcher output to another directory.
OUTPUT_ROOT = REPO_ROOT / '.sunstone-screenshots'


if __name__ == '__main__':
    raise SystemExit(launcher.main(repo_root=REPO_ROOT, output_root=OUTPUT_ROOT))
