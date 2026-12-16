#!/usr/bin/env python3
"""Run the complete screenshot pipeline in a new output directory."""

from pathlib import Path

from sunstone_screenshots import launcher
from sunstone_screenshots.versions import release_directory


REPO_ROOT = Path(__file__).resolve().parents[2]
# Change these paths to choose the output root and ordered list of groups.
OUTPUT_ROOT = REPO_ROOT / '.sunstone-screenshots'
PIPELINE = release_directory(REPO_ROOT) / 'pipeline.json'


if __name__ == '__main__':
    raise SystemExit(launcher.pipeline_main(repo_root=REPO_ROOT, output_root=OUTPUT_ROOT,
                                          pipeline_path=PIPELINE))
