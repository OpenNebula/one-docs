"""Convenient local entry point for screenshot group runs."""

import argparse
from datetime import datetime
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
from zoneinfo import ZoneInfo

from . import cli, provision as lab, workflow
from .manifest import ManifestError


def load_env(path):
    """Read single-line dotenv assignments as data, preserving exported values."""
    if not path.exists():
        return
    for number, line in enumerate(path.read_text().splitlines(), 1):
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        match = re.fullmatch(r'\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)', line)
        try:
            if not match:
                raise ValueError
            parts = shlex.split(match.group(2), comments=True)
            if len(parts) > 1:
                raise ValueError
        except ValueError:
            raise ValueError(f'{path}:{number}: expected NAME=value; quote values containing spaces.') from None
        os.environ.setdefault(match.group(1), parts[0] if parts else '')


def run_directory(output_root, subfolder, group, reuse=False):
    root = output_root.expanduser().resolve()
    relative = Path(subfolder)
    parent = (root / relative).resolve()
    if not subfolder.strip() or relative.is_absolute() or not parent.is_relative_to(root):
        raise ValueError('Output subfolder must be a relative path within OUTPUT_ROOT.')
    if reuse:
        if not (parent / 'state.json').is_file():
            raise ValueError('--reuse requires an existing run subfolder containing state.json.')
        return parent
    stamp = datetime.now(ZoneInfo('Europe/Madrid')).strftime('%Y%m%d-%H%M%S')
    name = f'{group}-{stamp}'
    candidate = parent / name
    suffix = 2
    while candidate.exists():
        candidate = parent / f'{name}-{suffix}'
        suffix += 1
    return candidate


def main(argv=None, *, repo_root, output_root):
    repo_root = Path(repo_root).resolve()
    groups = repo_root / 'tools/sunstone-screenshots/groups'
    names = sorted(path.parent.name for path in groups.glob('*/group.json'))
    parser = argparse.ArgumentParser(
        description='Run a screenshot group with automatic output paths, .env loading and sudo setup.',
        allow_abbrev=False,
    )
    parser.add_argument('group', choices=names, help='Group folder under tools/sunstone-screenshots/groups.')
    parser.add_argument('subfolder', help='Output subfolder below OUTPUT_ROOT; an existing run with --reuse.')
    parser.add_argument('--check', action='store_true', help='Validate offline without credentials or creating output.')
    parser.add_argument('--debug', action='store_true', help='Show the browser, slow actions and print recipe steps.')
    parser.add_argument('--keep-open-on-failure', action='store_true', help='Keep the browser open at a failed step.')
    parser.add_argument('--reuse', action='store_true', help='Reuse the existing run named by subfolder, without a timestamp.')
    parser.add_argument('--keep-sudo-alive', action='store_true', help='Refresh sudo authorization; automatic with ssh_local_user.')
    args = parser.parse_args(argv)

    try:
        group = groups / args.group / 'group.json'
        config, _, _ = workflow.load_group(group, repo_root)
        run_dir = run_directory(Path(output_root), args.subfolder, args.group, args.reuse)
        command = ['--repo-root', str(repo_root), 'run-group', str(group), '--run-dir', str(run_dir)]
        for name in ('check', 'debug', 'keep_open_on_failure', 'reuse'):
            if getattr(args, name):
                command.append('--' + name.replace('_', '-'))
        if not args.check:
            cfg = lab.load(config)
            if not isinstance(cfg, dict):
                raise lab.ProvisionError('Provisioning configuration must be a JSON object.')
            if lab.provision_mode(cfg) == 'minione':
                load_env(repo_root / '.env')
                lab.enterprise_token(cfg)
            if cfg.get('ssh_local_user') or args.keep_sudo_alive:
                if subprocess.run(['sudo', '-v']).returncode:
                    raise lab.ProvisionError('Sudo authentication failed; run this launcher in your terminal.')
                command.append('--keep-sudo-alive')
        print(f'Run directory: {run_dir}', flush=True)
        return cli.main(command)
    except (OSError, ValueError, ManifestError, lab.ProvisionError) as exc:
        print(f'error: {exc}', file=sys.stderr)
        return 1

