"""Locations of release-specific screenshot definitions."""

from pathlib import Path


DEFAULT_VERSION = '7.6.0'


def release_directory(repo_root, version=DEFAULT_VERSION):
    return Path(repo_root) / 'tools/sunstone-screenshots/groups' / version


def available_versions(repo_root):
    return sorted(path.parent.name for path in
                  (Path(repo_root) / 'tools/sunstone-screenshots/groups').glob('*/pipeline.json'))
