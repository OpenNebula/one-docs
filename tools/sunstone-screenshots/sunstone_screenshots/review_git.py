"""Commit approved screenshot replacements to the reviewed Git checkout."""

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile

from .review import ReviewError, digest


def git(root, *args, check=True):
    result = subprocess.run(['git', '--literal-pathspecs', '-C', str(root), *args],
                            capture_output=True, text=True)
    if check and result.returncode:
        raise ReviewError(result.stderr.strip() or result.stdout.strip() or 'Git command failed.')
    return result


def target_info(root):
    info = dict(path=str(root), name=root.name, branch=None, head=None, can_commit=False, error=None)
    try:
        top = git(root, 'rev-parse', '--show-toplevel', check=False)
        if top.returncode or Path(top.stdout.strip()).resolve() != root:
            info['error'] = 'The target must be the root of a Git working tree to commit images.'
            return info
        branch = git(root, 'symbolic-ref', '--quiet', '--short', 'HEAD', check=False)
        head = git(root, 'rev-parse', '--verify', 'HEAD', check=False)
        info.update(branch=branch.stdout.strip() or None, head=head.stdout.strip() if not head.returncode else None)
        info['can_commit'] = bool(info['branch'] and info['head'])
        if not info['can_commit']:
            info['error'] = 'Check out a branch with an existing commit before committing images.'
    except OSError as exc:
        info['error'] = str(exc)
    return info


def commit_images(session, selections, message):
    if not isinstance(message, str) or not message.strip() or '\0' in message or len(message) > 4000:
        raise ReviewError('Provide a nonempty commit message of at most 4000 characters.')
    if not selections:
        raise ReviewError('Select images for substitution before committing.')
    root = session.target_root
    before = target_info(root)
    if not before['can_commit']:
        raise ReviewError(before['error'])
    if before['branch'] != session.target['branch']:
        raise ReviewError('The target branch changed. Restart review on the intended branch.')
    approved = []
    seen = set()
    for selection in selections:
        item = session.data['comparisons'].get(selection['id'])
        if (not item or not item['can_substitute'] or selection['asset'] != item['asset']
                or selection['replacement'] != item['replacement']):
            raise ReviewError('A selected image is no longer available. Refresh and review the selections.')
        relative = Path(item['asset'])
        if relative.is_absolute() or relative.parts[:2] != ('assets', 'images') or '..' in relative.parts:
            raise ReviewError('Only selected assets/images files can be committed.')
        destination = root / relative
        if any(path.is_symlink() for path in (destination, *destination.parents) if path != root):
            raise ReviewError('Selected target images must not use symbolic links.')
        if item['asset'] in seen:
            raise ReviewError('More than one replacement was selected for the same target image.')
        seen.add(item['asset'])
        baseline = session.image_path(item['id'], 'baseline')
        candidate = session.image_path(item['id'], 'candidate')
        if (digest(baseline) != selection['baseline_sha256']
                or digest(candidate) != selection['candidate_sha256']):
            raise ReviewError('Selected image contents changed. Refresh and review them again.')
        approved.append((selection, destination, candidate))
    paths = [selection['asset'] for selection, _, _ in approved]
    git(root, 'ls-files', '--error-unmatch', '--', *paths)
    if git(root, 'status', '--porcelain', '--untracked-files=all', '--', *paths).stdout:
        raise ReviewError('Selected target images have uncommitted changes. Commit or restore those images first.')
    changed = [(selection, target, source) for selection, target, source in approved
               if selection['baseline_sha256'] != selection['candidate_sha256']]
    result = dict(repository=str(root), branch=before['branch'], commit=None,
                  assets=[selection['asset'] for selection, _, _ in changed],
                  unchanged=len(approved) - len(changed), message=message.strip(),
                  committed_at=datetime.now(timezone.utc).isoformat())
    if not changed:
        return result
    session.directory.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.commit-', dir=session.directory) as temporary:
        backup = Path(temporary)
        replaced = []
        try:
            for index, (selection, destination, source) in enumerate(changed):
                saved = backup / str(index)
                shutil.copy2(destination, saved)
                with tempfile.NamedTemporaryFile(dir=destination.parent, prefix='.screenshot-', delete=False) as stream:
                    pending = Path(stream.name)
                    try:
                        with source.open('rb') as image:
                            shutil.copyfileobj(image, stream)
                        stream.flush()
                        os.fchmod(stream.fileno(), stat.S_IMODE(destination.stat().st_mode))
                        stream.close()
                        if digest(pending) != selection['candidate_sha256'] or digest(destination) != selection['baseline_sha256']:
                            raise ReviewError('Image contents changed during substitution. Refresh and review them again.')
                        pending.replace(destination)
                        replaced.append((destination, saved))
                    finally:
                        pending.unlink(missing_ok=True)
            current = target_info(root)
            if (current['branch'], current['head']) != (before['branch'], before['head']):
                raise ReviewError('The target branch or HEAD changed during substitution.')
            git(root, 'commit', '--only', '-m', message.strip(), '--', *result['assets'])
            after = target_info(root)
            if not after['can_commit'] or after['branch'] != before['branch']:
                raise ReviewError('The target branch changed while Git was committing images.')
            result['commit'] = after['head']
        except BaseException as exc:
            current = target_info(root)
            if (current['branch'], current['head']) == (before['branch'], before['head']):
                for destination, saved in replaced:
                    shutil.copy2(saved, destination)
                git(root, 'restore', '--staged', '--source=HEAD', '--', *result['assets'], check=False)
            else:
                recovery = Path(tempfile.mkdtemp(prefix='commit-recovery-', dir=session.directory))
                shutil.copytree(backup, recovery, dirs_exist_ok=True)
                (recovery / 'images.json').write_text(json.dumps({str(index): selection['asset']
                    for index, (selection, _, _) in enumerate(changed) if (backup / str(index)).is_file()}, indent=2))
                raise ReviewError(f'Target checkout changed during the commit. Inspect its Git history before retrying. '
                                  f'Original images are saved in {recovery}. {exc}') from exc
            raise
    return result
