"""Convenient local entry points for screenshot group and pipeline runs."""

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
from .versions import DEFAULT_VERSION, available_versions, release_directory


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


def output_subfolder(output_root, subfolder):
    root = output_root.expanduser().resolve()
    relative = Path(subfolder)
    parent = (root / relative).resolve()
    if not subfolder.strip() or relative.is_absolute() or not parent.is_relative_to(root):
        raise ValueError('Output subfolder must be a relative path within OUTPUT_ROOT.')
    return parent


def run_directory(output_root, subfolder, group, reuse=False):
    parent = output_subfolder(output_root, subfolder)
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


def authenticate_configs(configs, repo_root, keep_sudo_alive=False):
    """Check every group's tokens, then authenticate sudo once for the run."""
    settings = [lab.load(path) for path in configs]
    if any(not isinstance(cfg, dict) for cfg in settings):
        raise lab.ProvisionError('Provisioning configuration must be a JSON object.')
    if any(lab.provision_mode(cfg) == 'minione' or cfg.get('oneform_token_env') for cfg in settings):
        load_env(repo_root / '.env')
    for cfg in settings:
        if lab.provision_mode(cfg) == 'minione':
            lab.enterprise_token(cfg)
        if cfg.get('oneform_token_env'):
            lab.enterprise_token({'minione_token_env': cfg['oneform_token_env']})
    needs_sudo = keep_sudo_alive or any(cfg.get('ssh_local_user') for cfg in settings)
    if needs_sudo and subprocess.run(['sudo', '-v']).returncode:
        raise lab.ProvisionError('Sudo authentication failed; run this launcher in your terminal.')
    return needs_sudo


def main(argv=None, *, repo_root, output_root):
    repo_root = Path(repo_root).resolve()
    groups = repo_root / 'tools/sunstone-screenshots/groups'
    names = sorted({path.parent.name for path in groups.glob('*/*/group.json')})
    parser = argparse.ArgumentParser(
        description='Run a screenshot group with automatic output paths, .env loading and sudo setup.',
        allow_abbrev=False,
    )
    parser.add_argument('group', choices=names, help='Group folder in the selected release.')
    parser.add_argument('--version', default=DEFAULT_VERSION, choices=available_versions(repo_root),
                        help=f'Screenshot definition version (default: {DEFAULT_VERSION}).')
    parser.add_argument('subfolder', help='Output subfolder below OUTPUT_ROOT; an existing run with --reuse.')
    parser.add_argument('--check', action='store_true', help='Validate offline without credentials or creating output.')
    parser.add_argument('--debug', action='store_true', help='Show the browser, slow actions and print recipe steps.')
    parser.add_argument('--keep-open-on-failure', action='store_true', help='Keep the browser open at a failed step.')
    parser.add_argument('--reuse', action='store_true', help='Reuse the existing run named by subfolder, without a timestamp.')
    parser.add_argument('--recipe', action='append', dest='recipes', metavar='NAME',
                        help='Run only this recipe filename, stem or group-relative path; repeat to select several. Retains the lab.')
    parser.add_argument('--skip-hooks', action='store_true',
                        help='Skip guest setup/teardown hooks and use existing fixtures; recipe login/logout still run.')
    parser.add_argument('--keep-sudo-alive', action='store_true', help='Refresh sudo authorization; automatic with ssh_local_user.')
    args = parser.parse_args(argv)

    try:
        group = release_directory(repo_root, args.version) / args.group / 'group.json'
        config, manifests, _ = workflow.load_group(group, repo_root)
        if args.recipes:
            workflow.select_group_recipes(group, manifests, args.recipes)
        run_dir = run_directory(Path(output_root), args.subfolder, args.group, args.reuse)
        command = ['--repo-root', str(repo_root), 'run-group', str(group), '--run-dir', str(run_dir)]
        for name in ('check', 'debug', 'keep_open_on_failure', 'reuse', 'skip_hooks'):
            if getattr(args, name):
                command.append('--' + name.replace('_', '-'))
        for recipe in args.recipes or []:
            command.extend(['--recipe', recipe])
        if not args.check and authenticate_configs([config], repo_root, args.keep_sudo_alive):
            command.append('--keep-sudo-alive')
        print(f'Run directory: {run_dir}', flush=True)
        return cli.main(command)
    except (OSError, ValueError, ManifestError, lab.ProvisionError) as exc:
        print(f'error: {exc}', file=sys.stderr)
        return 1


def pipeline_main(argv=None, *, repo_root, output_root, pipeline_path):
    repo_root = Path(repo_root).resolve()
    pipeline_path = Path(pipeline_path).resolve()
    parser = argparse.ArgumentParser(
        description='Run all configured screenshot groups with automatic output paths and sudo setup.',
        allow_abbrev=False,
    )
    parser.add_argument('--version', choices=available_versions(repo_root),
                        help='Use this release\'s pipeline instead of the configured default.')
    parser.add_argument('folder', nargs='?', help='Exact new run folder below OUTPUT_ROOT; defaults to pipelines/pipeline-YYYYMMDD-HHMMSS.')
    parser.add_argument('--check', action='store_true', help='Validate the complete pipeline offline without creating output.')
    parser.add_argument('--debug', action='store_true', help='Show the browser and recipe steps; stop and retain the lab on group failure.')
    parser.add_argument('--keep-open-on-failure', action='store_true', help='Keep the browser open at a failed step; the pipeline stops and retains that lab.')
    parser.add_argument('--keep-sudo-alive', action='store_true', help='Refresh sudo authorization; automatic when any group uses ssh_local_user.')
    args = parser.parse_args(argv)

    try:
        if args.version:
            pipeline_path = release_directory(repo_root, args.version) / 'pipeline.json'
        groups = workflow.load_suite(pipeline_path, repo_root)
        if args.folder is None:
            run_dir = run_directory(Path(output_root), 'pipelines', 'pipeline')
        else:
            run_dir = output_subfolder(Path(output_root), args.folder)
            if run_dir.exists() and not args.check:
                raise ValueError('Pipeline run folder already exists; choose a new folder or omit it for a timestamped run.')
        command = ['--repo-root', str(repo_root), 'run-suite', str(pipeline_path), '--run-dir', str(run_dir)]
        for name in ('check', 'debug', 'keep_open_on_failure'):
            if getattr(args, name):
                command.append('--' + name.replace('_', '-'))
        if not args.check:
            configs = [workflow.load_group(group, repo_root)[0] for group in groups]
            if authenticate_configs(configs, repo_root, args.keep_sudo_alive):
                command.append('--keep-sudo-alive')
        print(f'Run directory: {run_dir}', flush=True)
        try:
            return cli.main(command)
        finally:
            if not args.check and (run_dir / 'suite.json').is_file():
                review = [str(repo_root / 'tools/sunstone-screenshots/bin/sunstone-screenshots'),
                          '--repo-root', str(repo_root), 'review', '--run-dir', str(run_dir),
                          '--inventory', str(pipeline_path.with_name('inventory.csv')), '--port', '0']
                print('Review pipeline images:\n' + shlex.join(review), flush=True)
    except (OSError, ValueError, ManifestError, lab.ProvisionError) as exc:
        print(f'error: {exc}', file=sys.stderr)
        return 1

