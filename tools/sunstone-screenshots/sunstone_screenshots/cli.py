from __future__ import annotations

import argparse
import csv
import json
import os
import shlex
import sys
from contextlib import nullcontext
from pathlib import Path

from .capture import CaptureError, _select_screenshots, capture_screenshots
from .catalogue import build_catalogue
from .docs_scan import ImageReference, scan_content
from .manifest import ManifestError, load_manifest, screenshot_variants, validate_manifest
from .qa_report import write_qa_report
from . import provision as lab
from . import workflow
from .versions import DEFAULT_VERSION, available_versions, release_directory


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="sunstone-screenshots",
        description="Inventory, capture, and review Sunstone screenshots in the OpenNebula docs.",
    )
    parser.add_argument("--repo-root", default=".", help="Repository root. Defaults to the current directory.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    provision_parser = subparsers.add_parser("provision", help="Create a lab from a preinstalled template or install miniONE.")
    provision_parser.add_argument("config", help="Provisioning JSON configuration.")
    provision_parser.add_argument("--run-dir", required=True, help="New directory for state and logs.")
    provision_parser.add_argument("--check", action="store_true", help="Validate local configuration without allocating a VM.")
    for command in ("status", "destroy"):
        lab_parser = subparsers.add_parser(command, help=f"{command.title()} a provisioned lab run.")
        lab_parser.add_argument("--run-dir", required=True)

    scan_parser = subparsers.add_parser("scan", help="Scan markdown files for image references.")
    scan_parser.add_argument("--content-dir", default="content", help="Content directory relative to the repo root.")
    scan_parser.add_argument("--format", choices=("json", "csv"), default="json")
    scan_parser.add_argument("--only-sunstone", action="store_true", help="Only include likely Sunstone UI screenshots.")
    scan_parser.add_argument("--output", help="Write output to a file instead of stdout.")

    validate_parser = subparsers.add_parser("validate", help="Validate a screenshot manifest.")
    validate_parser.add_argument("manifest", help="Path to manifest JSON.")

    catalogue_parser = subparsers.add_parser('catalogue', help='Validate and index document/screenshot relationships without infrastructure.')
    catalogue_parser.add_argument('inventory', help='CSV inventory; manifest/group paths are relative to this CSV.')
    catalogue_parser.add_argument('--discover', action='store_true', help='Also find likely Sunstone pages under content/ missing from the CSV.')
    catalogue_output = catalogue_parser.add_mutually_exclusive_group()
    catalogue_output.add_argument('--check', action='store_true', help='Print a validation summary instead of JSON.')
    catalogue_output.add_argument('--output', help='Write catalogue JSON; defaults to stdout. Invalid catalogues are exported too.')

    review_parser = subparsers.add_parser('review', help='Open the local React screenshot comparison and substitution review app.')
    review_parser.add_argument('--run-dir', required=True, help='Completed/failed group, suite or capture run directory.')
    review_parser.add_argument('--inventory', help='CSV inventory; overrides --version.')
    review_parser.add_argument('--version', default=DEFAULT_VERSION,
                               choices=available_versions(Path(__file__).resolve().parents[3]),
                               help=f'Screenshot definition version (default: {DEFAULT_VERSION}).')
    review_parser.add_argument('--replacement-root', help='Override replacement location, for standalone capture debugging.')
    review_parser.add_argument('--manifest', help='Manifest reviewed by a legacy standalone capture with no saved run metadata.')
    review_parser.add_argument('--port', type=int, default=8765)
    review_parser.add_argument('--no-browser', action='store_true', help='Print the local URL without opening the browser.')
    review_parser.add_argument('--target-repo', help='Documentation clone used for baseline images and selected-image commits; defaults to --repo-root.')

    commit_parser = subparsers.add_parser('review-commit', help='Apply saved image selections and commit them to the reviewed documentation checkout.')
    commit_parser.add_argument('--run-dir', required=True)
    commit_parser.add_argument('--target-repo', help='Target documentation clone; use the same path as the review session.')
    commit_parser.add_argument('--inventory', help='CSV inventory; overrides --version.')
    commit_parser.add_argument('--version', default=DEFAULT_VERSION,
                               choices=available_versions(Path(__file__).resolve().parents[3]),
                               help=f'Screenshot definition version (default: {DEFAULT_VERSION}).')
    commit_parser.add_argument('--replacement-root')
    commit_parser.add_argument('--manifest')
    commit_parser.add_argument('--message', default='docs: update Sunstone screenshots', help='Git commit message.')

    report_parser = subparsers.add_parser("qa-report", help="Create a visual old-vs-new screenshot QA report.")
    report_parser.add_argument("manifest", help="Path to manifest JSON.")
    report_parser.add_argument(
        "--replacement-root",
        required=True,
        help="Root containing newly captured files, preserving repo-relative asset paths.",
    )
    report_parser.add_argument("--output", default=".sunstone-screenshots/qa/index.html")

    capture_parser = subparsers.add_parser("capture", help="Run Playwright recipes and store replacement screenshots.")
    capture_parser.add_argument("manifest", help="Path to manifest JSON.")
    capture_parser.add_argument("--run-dir", help="Use Sunstone and credentials from a ready provisioned run.")
    capture_parser.add_argument("--output-root", default=".sunstone-screenshots/runs/local")
    capture_parser.add_argument("--id", action="append", dest="ids", help="Screenshot id to capture. Can be repeated.")
    capture_parser.add_argument("--tag", action="append", dest="tags", help="Capture screenshots with this tag. Can be repeated.")
    capture_parser.add_argument("--skip-hooks", action="store_true",
                                help="Debug with existing resources: skip manifest guest setup/teardown hooks, not recipe actions.")
    capture_parser.add_argument('--force-workflow', action='store_true',
                                help='After manual cleanup, archive known markers for this manifest and rerun setup; does not delete resources.')
    capture_parser.add_argument("--headed", action="store_true", help="Show the browser while recipes run.")
    capture_parser.add_argument("--browser", choices=("chromium", "firefox", "webkit"), default="chromium")
    capture_parser.add_argument("--debug", action="store_true", help="Show the browser, slow actions down, and print each recipe step.")
    capture_parser.add_argument("--slow-mo", type=int, default=0, help="Delay Playwright actions by this many milliseconds.")
    capture_parser.add_argument("--pause-before-step", action="store_true", help="Pause in Playwright Inspector before every recipe step.")
    capture_parser.add_argument("--pause-after-step", action="store_true", help="Pause in Playwright Inspector after every recipe step.")
    capture_parser.add_argument("--keep-open-on-failure", action="store_true", help="Leave the browser open if a recipe step fails.")

    group_parser = subparsers.add_parser('run-group', help='Provision once and capture an ordered group of pages.')
    group_parser.add_argument('group')
    group_parser.add_argument('--run-dir', required=True)
    group_parser.add_argument('--reuse', action='store_true', help='Explicitly reuse a ready lab with matching configuration.')
    group_parser.add_argument('--check', action='store_true', help='Validate group files without provisioning or SSH.')
    group_parser.add_argument('--debug', action='store_true',
                              help='Show the browser and retain the lab on failure.')
    group_parser.add_argument('--recipe', action='append', dest='recipes', metavar='NAME',
                              help='Run only this recipe filename, stem or group-relative path; repeat to select several. Retains the lab.')
    group_parser.add_argument('--skip-hooks', action='store_true',
                              help='Skip manifest guest setup/teardown hooks and use existing fixtures; recipe actions still run.')
    group_parser.add_argument('--keep-open-on-failure', action='store_true',
                              help='Keep the browser open at a failed recipe step until Enter is pressed, before cleanup.')
    group_parser.set_defaults(ids=None, tags=None, headed=False, browser='chromium', slow_mo=0,
                              pause_before_step=False, pause_after_step=False, keep_open_on_failure=False)

    suite_parser = subparsers.add_parser('run-suite', help='Run groups sequentially, each with a fresh disposable VM.')
    suite_parser.add_argument('suite', help='Suite JSON listing group files in order.')
    suite_parser.add_argument('--run-dir', required=True, help='New directory containing separate group run directories.')
    suite_parser.add_argument('--check', action='store_true', help='Validate all groups without contacting infrastructure.')
    suite_parser.add_argument('--debug', action='store_true',
                              help='Show the browser; stop and retain the lab on group failure.')
    suite_parser.add_argument('--keep-open-on-failure', action='store_true',
                              help='Keep the browser open at a failed recipe step until Enter is pressed, before cleanup.')
    suite_parser.add_argument('--resume', action='store_true', help='Resume a suite stopped at readiness checks before screenshots started.')
    suite_parser.set_defaults(reuse=False, ids=None, tags=None, headed=False, browser='chromium', slow_mo=0,
                              pause_before_step=False, pause_after_step=False, keep_open_on_failure=False)

    for lab_parser in (provision_parser, capture_parser, group_parser, suite_parser):
        lab_parser.add_argument('--keep-sudo-alive', action='store_true',
                                help='Refresh existing sudo authorization while this command runs; run sudo -v first.')

    args = parser.parse_args(argv)
    repo_root = Path(args.repo_root).resolve()
    if args.command in ('review', 'review-commit') and args.inventory is None:
        args.inventory = str(release_directory(Path(__file__).resolve().parents[3], args.version) / 'inventory.csv')

    try:
        keep_sudo_alive = getattr(args, 'keep_sudo_alive', False) and not getattr(args, 'check', False)
        with lab.sudo_session(keep_sudo_alive):
            if args.command == 'run-suite':
                return _run_suite(args, repo_root)
            if args.command == 'run-group':
                return _run_group(args, repo_root)
            if args.command == "provision":
                if args.check:
                    lab.configuration(args.config)
                    print("Local provisioning configuration OK; no infrastructure contacted.")
                else:
                    lab.provision(args.config, args.run_dir)
                return 0
            if args.command in ("status", "destroy"):
                getattr(lab, args.command)(args.run_dir)
                return 0
            if args.command == "scan":
                return _scan(args, repo_root)
            if args.command == "validate":
                return _validate(args, repo_root)
            if args.command == 'catalogue':
                return _catalogue(args, repo_root)
            if args.command == 'review':
                from .review_server import serve_review
                return serve_review(repo_root, args.run_dir, args.inventory, args.replacement_root,
                                    args.manifest, args.port, not args.no_browser, target_repo=args.target_repo)
            if args.command == 'review-commit':
                from .review import ReviewSession
                session = ReviewSession(repo_root, args.run_dir, args.inventory, args.replacement_root,
                                        args.manifest, target_repo=args.target_repo)
                result = session.commit(args.message)['last_commit']
                if result['commit']:
                    print(f'Committed {len(result["assets"])} images to {result["repository"]} '
                          f'({result["branch"]}): {result["commit"]}')
                else:
                    print('Selected images already match the target; no commit was needed.')
                return 0
            if args.command == "qa-report":
                return _qa_report(args, repo_root)
            if args.command == "capture":
                return _capture(args, repo_root)
    except (ManifestError, CaptureError, lab.ProvisionError, OSError, ValueError, KeyError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    parser.error(f"Unknown command: {args.command}")
    return 2


def _catalogue(args: argparse.Namespace, repo_root: Path) -> int:
    result = build_catalogue(Path(args.inventory), repo_root, discover=args.discover)
    if args.check:
        summary = result['summary']
        status = 'OK' if result['valid'] else 'INVALID'
        print(f"Catalogue {status}: documents={summary['documents']}, manifests={summary['manifests']}, "
              f"recipes={summary['recipes']}, screenshots={summary['screenshots']}; "
              f"{summary['errors']} errors, {summary['warnings']} warnings; no infrastructure contacted.")
    else:
        payload = json.dumps(result, indent=2) + '\n'
        if args.output:
            output = Path(args.output)
            sources = {Path(args.inventory).resolve()}
            for kind in ('documents', 'manifests', 'recipes', 'assets', 'groups'):
                for entity in result[kind]:
                    for field in ('path', 'doc', 'provision'):
                        if entity.get(field):
                            sources.add((repo_root / entity[field]).resolve())
            if output.resolve() in sources:
                raise ManifestError('Refusing to overwrite a catalogue source file; choose a generated output path.')
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(payload, encoding='utf-8')
            print(f'Wrote catalogue: {output}', file=sys.stderr)
        else:
            print(payload, end='')
    for diagnostic in result['diagnostics']:
        if diagnostic['severity'] == 'error':
            print(f"error: [{diagnostic['code']}] {diagnostic['source']}: {diagnostic['message']}", file=sys.stderr)
    return 0 if result['valid'] else 1


def _scan(args: argparse.Namespace, repo_root: Path) -> int:
    references = scan_content(repo_root, Path(args.content_dir))
    if args.only_sunstone:
        references = [reference for reference in references if reference.sunstone_candidate]

    if args.format == "json":
        payload = [_reference_to_dict(reference) for reference in references]
        text = json.dumps(payload, indent=2)
    else:
        text = _references_to_csv(references)

    if args.output:
        Path(args.output).write_text(text + "\n", encoding="utf-8")
    else:
        print(text)
    return 0


def _validate(args: argparse.Namespace, repo_root: Path) -> int:
    manifest_path = Path(args.manifest)
    manifest = load_manifest(manifest_path)
    errors = validate_manifest(manifest, repo_root, manifest_path)
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        return 1
    print(f"Manifest OK: {manifest_path}")
    return 0


def _qa_report(args: argparse.Namespace, repo_root: Path) -> int:
    manifest_path = Path(args.manifest)
    manifest = load_manifest(manifest_path)
    write_qa_report(
        manifest=manifest,
        repo_root=repo_root,
        replacement_root=Path(args.replacement_root),
        output=Path(args.output),
    )
    print(f"Wrote QA report: {args.output}")
    return 0


def _capture(args: argparse.Namespace, repo_root: Path) -> int:
    if getattr(args, 'force_workflow', False):
        if not args.run_dir or getattr(args, 'skip_hooks', False):
            raise CaptureError('--force-workflow requires --run-dir and cannot be combined with --skip-hooks.')
    manifest_path = Path(args.manifest)
    manifest = load_manifest(manifest_path)
    errors = validate_manifest(manifest, repo_root, manifest_path)
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        return 1

    output = Path(args.output_root)
    output.mkdir(parents=True, exist_ok=True)
    result_path = output / 'capture-results.json'
    saved = lab.load(result_path) if result_path.exists() else {'version': 1, 'manifests': {}}
    if saved.get('version') != 1 or not isinstance(saved.get('manifests'), dict):
        raise CaptureError('Unsupported capture-results.json; refusing to overwrite it.')
    identity = manifest_path.resolve().relative_to(repo_root).as_posix()
    selected = _select_screenshots(manifest, set(args.ids) if args.ids else None, set(args.tags) if args.tags else None)
    record = {'status': 'running', 'expected_images': [image for shot in selected for _, image in screenshot_variants(shot)]}
    if getattr(args, 'force_workflow', False):
        record['force_workflow'] = True
    saved['manifests'][identity] = record
    lab.save(result_path, saved)
    try:
        result = _capture_workflow(args, repo_root, manifest_path, manifest)
        record['status'] = 'complete'
        return result
    except BaseException as exc:
        record.update(status='failed', error=str(exc)[:4000])
        raise
    finally:
        lab.save(result_path, saved)


def _capture_workflow(args, repo_root, manifest_path, manifest):
    selected = _select_screenshots(manifest, set(args.ids) if args.ids else None, set(args.tags) if args.tags else None)
    shared = [s for s in selected if s.get('sharedFrom')]
    for screenshot in shared:
        for _, image in screenshot_variants(screenshot):
            if not (Path(args.output_root) / image).is_file():
                raise CaptureError(f'Shared replacement is missing: {image}. Run its producer manifest first in the same output directory.')
    if shared:
        manifest = dict(manifest, screenshots=[s for s in manifest['screenshots'] if not s.get('sharedFrom')])
        if not any(not s.get('sharedFrom') for s in selected):
            print(f'Reused {len(shared)} shared screenshots: {manifest_path}')
            return 0

    previous = {}
    if args.run_dir:
        environment = lab.capture_environment(args.run_dir)
        previous = {key: os.environ.get(key) for key in environment}
        os.environ.update(environment)

    def capture_ready():
        if args.run_dir:
            from . import support_vms
            run = Path(args.run_dir).resolve()
            # Setup hooks can create capture_env_file on the first page. Refresh
            # its LAB_* values after setup, without fetching credentials again.
            values = support_vms.runtime_variables(lab.load(run / 'state.json'), run)
            for key, value in values.items():
                if key not in previous:
                    previous[key] = os.environ.get(key)
                os.environ[key] = value
        return _run_capture(args, repo_root, manifest_path, manifest)

    try:
        with workflow.guest_session(args.run_dir) if args.run_dir else nullcontext():
            if getattr(args, 'force_workflow', False):
                print('Forcing workflow restart: archiving selected guest markers. '
                      'Existing resources/settings are not cleaned or restored; manual cleanup is your responsibility.')
                workflow.archive_workflow_markers(manifest)
            if getattr(args, 'skip_hooks', False):
                print('Skipping manifest guest setup/teardown hooks; required resources must already exist. Recipe actions still run.')
                capture_ready()
            else:
                workflow.capture_with_hooks(manifest, capture_ready, manifest_path)
    finally:
        for key, value in previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
    return 0


def _inspect_failed_run(args):
    return any(getattr(args, name, False) for name in (
        'debug', 'keep_open_on_failure', 'headed', 'pause_before_step', 'pause_after_step'))


def _destroy_group_lab(run_dir, summary):
    summary['lab_status'] = 'destroying'
    lab.save(run_dir / 'workflow.json', summary)
    try:
        lab.destroy(run_dir)
    except BaseException as exc:
        summary.update(lab_status='destroy-failed', cleanup_error=str(exc)[:4000])
        raise
    summary['lab_status'] = 'destroyed'


def _run_group(args, repo_root):
    config, manifests, destroy_on_success = workflow.load_group(args.group, repo_root)
    recipes = getattr(args, 'recipes', None)
    selection = workflow.select_group_recipes(args.group, manifests, recipes) if recipes else None
    if selection is not None:
        destroy_on_success = False
        print('Selected recipes: ' + ', '.join(recipes) + '; retaining the lab for debugging.', flush=True)
    if args.check:
        policy = 'destroy lab after success' if destroy_on_success else 'retain lab'
        count = len(selection) if selection is not None else len(manifests)
        print(f'Group OK: {count} page manifests; {policy}; no infrastructure contacted.')
        return 0
    run_dir = Path(args.run_dir).resolve()
    resuming = getattr(args, 'resume', False) and (run_dir / 'state.json').is_file()
    if resuming and (run_dir / 'workflow.json').exists():
        raise lab.ProvisionError('Resume refuses a group whose screenshot workflows have already started.')
    if args.reuse or resuming:
        state = lab.load(run_dir / 'state.json')
        expected = lab.configuration(config)
        actual = dict(state['config'])
        actual.setdefault('provision_mode', 'minione')
        if actual.get('installer_url'):
            actual['minione_script'] = actual['installer_url']
        if any(actual.get(k) != v for k, v in expected.items()):
            raise lab.ProvisionError('Recorded lab must match the group provisioning configuration.')
        if resuming:
            lab.resume_readiness(run_dir)
        elif state.get('phase') != 'ready':
            raise lab.ProvisionError('Reused lab must be ready and match the group provisioning configuration.')
    else:
        lab.provision(config, run_dir)
    output = run_dir / 'screenshots'
    summary = {'group': str(Path(args.group).resolve()), 'pages': [], 'lab_status': 'retained'}
    try:
        for index, path in enumerate(manifests, 1):
            if selection is not None and path not in selection:
                continue
            entry = {'manifest': str(path), 'status': 'running'}
            summary['pages'].append(entry)
            lab.save(run_dir / 'workflow.json', summary)
            args.manifest = str(path)
            args.output_root = str(output)
            if selection is not None:
                args.ids = selection[path]
            try:
                if _capture(args, repo_root):
                    raise ManifestError(f'Capture validation failed: {path}')
                report = run_dir / 'qa' / f'{index:03d}.html'
                report_manifest = load_manifest(path)
                if selection is not None:
                    report_manifest = dict(report_manifest, screenshots=[shot for shot in report_manifest['screenshots']
                                                                         if shot['id'] in selection[path]])
                write_qa_report(report_manifest, repo_root, output, report)
                entry.update(status='complete', report=str(report))
            except BaseException as exc:
                entry.update(status='failed', error=str(exc)[:4000])
                raise
        if destroy_on_success:
            _destroy_group_lab(run_dir, summary)
    except Exception as exc:
        summary['error'] = str(exc)[:4000]
        if destroy_on_success and not _inspect_failed_run(args) and summary['lab_status'] == 'retained':
            print('Group failed; destroying its lab before abandoning the remaining pages.', flush=True)
            try:
                _destroy_group_lab(run_dir, summary)
            except Exception as cleanup:
                raise lab.ProvisionError(f'{exc}; lab destruction failed: {cleanup}') from exc
        raise
    finally:
        lab.save(run_dir / 'workflow.json', summary)
        status = 'destroyed' if summary['lab_status'] == 'destroyed' else 'retained'
        print(f'Lab {status}; workflow results: {run_dir / "workflow.json"}')
        review_command = [str(Path(__file__).resolve().parents[1] / 'bin/sunstone-screenshots'),
                          '--repo-root', str(repo_root), 'review', '--run-dir', str(run_dir)]
        inventory = Path(args.group).resolve().parent.parent / 'inventory.csv'
        if inventory.is_file():
            review_command.extend(['--inventory', str(inventory)])
        review_command.extend(['--port', '0'])
        print('Review images:\n' + shlex.join(review_command))
    return 0


def _cleanup_failed_suite_group(entry):
    run_dir = Path(entry['run_dir'])
    state_path = run_dir / 'state.json'
    if not state_path.is_file():
        # Provisioning writes state before requesting a VM allocation.
        entry['lab_status'] = 'not-created'
        return
    state = lab.load(state_path)
    workflow_path = run_dir / 'workflow.json'
    summary = lab.load(workflow_path) if workflow_path.is_file() else {
        'group': entry['group'], 'pages': [], 'lab_status': 'retained', 'error': entry['error']}
    try:
        if state.get('phase') != 'destroyed':
            if summary.get('lab_status') in ('destroying', 'destroyed', 'destroy-failed'):
                raise lab.ProvisionError(summary.get('cleanup_error') or
                                         'Lab destruction was not confirmed; refusing to provision the next group.')
            # A provisioning failure can happen before the page workflow exists.
            _destroy_group_lab(run_dir, summary)
            state = lab.load(state_path)
        if state.get('phase') != 'destroyed':
            raise lab.ProvisionError('Lab destruction was not confirmed; refusing to provision the next group.')
        summary['lab_status'] = 'destroyed'
        entry.update(vm_id=state['vm_id'], lab_status='destroyed')
    except BaseException as exc:
        summary.update(lab_status='destroy-failed', cleanup_error=str(exc)[:4000])
        raise
    finally:
        lab.save(workflow_path, summary)


def _run_suite(args, repo_root):
    groups = workflow.load_suite(args.suite, repo_root)
    run_dir = Path(args.run_dir).resolve()
    resuming = getattr(args, 'resume', False)
    summary = {'version': 1, 'suite': str(Path(args.suite).resolve()), 'groups': [
        {'group': str(group), 'run_dir': str(run_dir / f'{index:02d}-{group.parent.name}'), 'status': 'pending'}
        for index, group in enumerate(groups, 1)
    ]}
    suite_path = run_dir / 'suite.json'
    if resuming:
        summary = _validate_suite_resume(lab.load(suite_path), summary)
    if args.check:
        print(f'Suite OK: {len(groups)} groups; each lab destroyed before the next provision; no infrastructure contacted.')
        return 0
    if run_dir.exists() and not resuming:
        raise lab.ProvisionError('Suite run directory already exists; choose a fresh directory.')
    # Validate local credentials for every provision before creating the first VM.
    for group, entry in zip(groups, summary['groups']):
        if entry['status'] == 'complete':
            continue
        config, _, _ = workflow.load_group(group, repo_root)
        lab.configuration(config)
    if not resuming:
        run_dir.mkdir(parents=True, mode=0o700)
    lab.save(suite_path, summary)
    try:
        for entry in summary['groups']:
            if entry['status'] == 'complete':
                print(f'Skipping completed group: {entry["group"]}', flush=True)
                continue
            entry['status'] = 'running'
            lab.save(suite_path, summary)
            print(f'Starting group: {entry["group"]}', flush=True)
            group_args = argparse.Namespace(**vars(args))
            group_args.group = entry['group']
            group_args.run_dir = entry['run_dir']
            group_args.reuse = False
            try:
                if _run_group(group_args, repo_root):
                    raise lab.ProvisionError(f'Group failed: {entry["group"]}')
                state = lab.load(Path(entry['run_dir']) / 'state.json')
                if state.get('phase') != 'destroyed':
                    raise lab.ProvisionError('Group lab was not destroyed; refusing to provision the next group.')
                entry.update(status='complete', vm_id=state['vm_id'], lab_status='destroyed')
            except BaseException as exc:
                entry.update(status='failed', error=str(exc)[:4000])
                if not isinstance(exc, Exception) or _inspect_failed_run(args):
                    entry['lab_status'] = 'retained'
                    raise
                try:
                    _cleanup_failed_suite_group(entry)
                except BaseException as cleanup:
                    entry.update(lab_status='destroy-failed', cleanup_error=str(cleanup)[:4000])
                    if not isinstance(cleanup, Exception):
                        raise
                    raise lab.ProvisionError(f'{exc}; cannot continue because lab destruction failed: {cleanup}') from exc
                print(f'Group failed: {entry["group"]}: {entry["error"]}\n'
                      'Lab cleaned up; continuing with the next group.', file=sys.stderr, flush=True)
            lab.save(suite_path, summary)
    finally:
        complete = sum(entry['status'] == 'complete' for entry in summary['groups'])
        failed = sum(entry['status'] == 'failed' for entry in summary['groups'])
        pending = len(summary['groups']) - complete - failed
        summary.update(status='failed' if failed else 'incomplete' if pending else 'complete',
                       completed_groups=complete, failed_groups=failed, pending_groups=pending)
        lab.save(suite_path, summary)
        print(f'Pipeline results: {complete} completed, {failed} failed, {pending} pending.')
        print(f'Suite results: {suite_path}')
    return 1 if failed else 0


def _validate_suite_resume(saved, expected):
    if saved.get('version') != 1 or saved.get('suite') != expected['suite']:
        raise lab.ProvisionError('Saved suite does not match the requested suite.')
    entries = saved.get('groups')
    if not isinstance(entries, list) or len(entries) != len(expected['groups']):
        raise lab.ProvisionError('Saved suite group list does not match.')
    unfinished = False
    for entry, target in zip(entries, expected['groups']):
        if entry.get('group') != target['group'] or entry.get('run_dir') != target['run_dir']:
            raise lab.ProvisionError('Saved group paths/order do not match the suite; refusing resume.')
        path = Path(entry['run_dir'])
        status = entry.get('status')
        if status == 'complete':
            state = lab.load(path / 'state.json')
            if unfinished or state.get('phase') != 'destroyed' or state.get('vm_id') != entry.get('vm_id'):
                raise lab.ProvisionError('Completed group must have its recorded VM destroyed before resume.')
            continue
        unfinished = True
        if status not in ('pending', 'failed', 'running'):
            raise lab.ProvisionError('Unexpected group status in saved suite.')
        if (path / 'workflow.json').exists():
            raise lab.ProvisionError('Resume refuses groups whose screenshot workflows have already started.')
        state_path = path / 'state.json'
        if state_path.exists():
            lab.validate_readiness_resume(lab.load(state_path))
        elif path.exists():
            raise lab.ProvisionError('Group directory exists without VM state; inspect it before retrying.')
    return saved


def _run_capture(args, repo_root, manifest_path, manifest):
    capture_screenshots(
        manifest=manifest,
        manifest_path=manifest_path,
        repo_root=repo_root,
        output_root=Path(args.output_root),
        selected_ids=set(args.ids) if args.ids else None,
        selected_tags=set(args.tags) if args.tags else None,
        headed=args.headed,
        browser_name=args.browser,
        debug=args.debug,
        slow_mo=args.slow_mo,
        pause_before_step=args.pause_before_step,
        pause_after_step=args.pause_after_step,
        keep_open_on_failure=args.keep_open_on_failure,
    )


def _reference_to_dict(reference: ImageReference) -> dict[str, object]:
    return {
        "doc": reference.doc,
        "line": reference.line,
        "kind": reference.kind,
        "alt": reference.alt,
        "sunstoneCandidate": reference.sunstone_candidate,
        "reasons": list(reference.reasons),
        "images": [
            {
                "role": variant.role,
                "rawPath": variant.raw_path,
                "assetPath": variant.asset_path,
                "exists": variant.exists,
            }
            for variant in reference.variants
        ],
    }


def _references_to_csv(references: list[ImageReference]) -> str:
    from io import StringIO

    buffer = StringIO()
    writer = csv.DictWriter(
        buffer,
        fieldnames=[
            "doc",
            "line",
            "kind",
            "alt",
            "sunstone_candidate",
            "reasons",
            "roles",
            "raw_paths",
            "asset_paths",
            "exists",
        ],
    )
    writer.writeheader()
    for reference in references:
        writer.writerow(
            {
                "doc": reference.doc,
                "line": reference.line,
                "kind": reference.kind,
                "alt": reference.alt,
                "sunstone_candidate": str(reference.sunstone_candidate).lower(),
                "reasons": "|".join(reference.reasons),
                "roles": "|".join(variant.role for variant in reference.variants),
                "raw_paths": "|".join(variant.raw_path for variant in reference.variants),
                "asset_paths": "|".join(variant.asset_path or "" for variant in reference.variants),
                "exists": "|".join(str(variant.exists).lower() for variant in reference.variants),
            }
        )
    return buffer.getvalue().rstrip("\n")
