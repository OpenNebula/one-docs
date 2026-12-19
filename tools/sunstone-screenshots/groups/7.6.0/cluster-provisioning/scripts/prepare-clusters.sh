set -eu
install -d -m 700 /root/screenshot-lab
umask 077
cat > /root/screenshot-lab/cluster-provisioning.py <<'PY'
"""Real OneForm deployments on the dedicated VMs recorded by the runner."""
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import time

MARKER = Path('/root/screenshot-lab/cluster-provisioning-workflow.json')
TARGETS = Path('/root/screenshot-lab/cluster-targets.json')
VARIABLES = Path('/root/screenshot-lab/cluster-capture-env.json')
NAMES = {'nfs': 'On-prem Cluster', 'ssh': 'SSH cluster'}
NFS_EXPORT = '/srv/oneform-nfs'
NFS_MOUNT = '/mnt/oneform-nfs'
NFS_TEMPLATE = Path('/usr/lib/one/oneform/drivers/onprem/ansible/templates/nfs_cluster.j2')
EXPORTS = Path('/etc/exports.d/oneform-lab.exports')
ONEDEPLOY_TAGS = 'stage2,stage3,network,fstab'
DEPLOYMENT_TIMEOUT = 7200


def progress(message):
    print('[Cluster Provisioning] ' + message, flush=True)


class OneCommandError(RuntimeError):
    def __init__(self, command, stderr):
        self.not_found = bool(re.search(r'(?m)^ONEFORM Error \(404\):', stderr))
        super().__init__(command + ' failed: ' + stderr.strip())


def one(*args):
    result = subprocess.run(['su', '-', 'oneadmin', '-c', shlex.join(map(str, args))],
                            text=True, capture_output=True, timeout=90)
    if result.returncode:
        raise OneCommandError(str(args[0]), result.stderr)
    return result.stdout


def metadata():
    return json.loads(TARGETS.read_text())


def pool():
    data = json.loads(one('oneprovision', 'list', '--json'))
    if isinstance(data, dict):
        data = data.get('DOCUMENT_POOL', {}).get('DOCUMENT', []) or []
    return [data] if isinstance(data, dict) else data


def document(identity, missing_ok=False):
    try:
        data = json.loads(one('oneprovision', 'show', str(identity), '--json'))
    except OneCommandError as error:
        if missing_ok and error.not_found:
            return None
        raise
    return data.get('DOCUMENT', data)


def body(doc):
    return doc['TEMPLATE']['PROVISION_BODY']


def save(state):
    temporary = MARKER.with_suffix('.tmp')
    temporary.write_text(json.dumps(state, indent=2) + '\n')
    temporary.chmod(0o600)
    temporary.replace(MARKER)
    values = {}
    for kind, identity in state['active'].items():
        values['LAB_' + kind.upper() + '_PROVISION_ID'] = str(identity)
        cluster_id = state['resources'][str(identity)].get('cluster_id')
        if cluster_id is not None:
            values['LAB_' + kind.upper() + '_CLUSTER_ID'] = str(cluster_id)
    VARIABLES.write_text(json.dumps(values) + '\n')
    VARIABLES.chmod(0o600)


def load():
    state = json.loads(MARKER.read_text())
    if state['lab_id'] != metadata()['lab_id']:
        raise RuntimeError('OneForm resources belong to a different frontend lab.')
    return state


def set_exports(allow_recovery=True):
    data = metadata()
    roles = ['nfs-host'] + (['recovery-host'] if allow_recovery else [])
    clients = {data['frontend'], '127.0.0.1'} | {data['targets'][role]['address'] for role in roles}
    options = '(rw,sync,no_subtree_check,no_root_squash)'
    EXPORTS.parent.mkdir(exist_ok=True)
    EXPORTS.write_text(NFS_EXPORT + ' ' + ' '.join(ip + options for ip in sorted(clients)) + '\n')
    subprocess.run(['exportfs', '-ra'], check=True, timeout=30)


def prepare_nfs():
    progress('Preparing an NFS export on this disposable frontend')
    package = subprocess.run(['dpkg-query', '-W', '-f=${Status}', 'nfs-kernel-server'],
                             text=True, capture_output=True)
    if package.returncode or package.stdout.strip() != 'install ok installed':
        progress('Installing nfs-kernel-server; package downloads may take time')
        subprocess.run(['apt-get', 'update', '-qq'], check=True, timeout=900)
        subprocess.run(['env', 'DEBIAN_FRONTEND=noninteractive', 'apt-get', 'install', '-y',
                        'nfs-kernel-server'], check=True, timeout=1800)
    for name in (NFS_EXPORT, NFS_MOUNT):
        path = Path(name)
        path.mkdir(mode=0o755, parents=True, exist_ok=True)
        shutil.chown(path, user='oneadmin', group='oneadmin')
    subprocess.run(['systemctl', 'start', 'nfs-kernel-server'], check=True, timeout=30)
    set_exports()
    # OneForm runs the frontend inventory as oneadmin without sudo. Prepare the
    # exact mount/fstab entry first so OneDeploy can reuse it without escalation.
    source = metadata()['frontend'] + ':' + NFS_EXPORT
    options = 'rw,soft,intr,async,rsize=32768,wsize=32768'
    fstab = Path('/etc/fstab')
    lines = [line for line in fstab.read_text().splitlines()
             if len(line.split()) < 2 or line.split()[1] != NFS_MOUNT]
    fstab.write_text('\n'.join(lines + [f'{source} {NFS_MOUNT} nfs {options} 0 0']) + '\n')
    if not os.path.ismount(NFS_MOUNT):
        subprocess.run(['mount', NFS_MOUNT], check=True, timeout=60)


def scope_frontend_nfs_mounts():
    # The frontend inventory uses oneadmin without sudo. Even with packages
    # installed, Ansible's apt module runs apt-mark and needs root. Our setup
    # already prepares its mount as root; only nodes need OneDeploy's fstab role.
    text = NFS_TEMPLATE.read_text()
    header = 'frontend:\n  vars:\n'
    if text.count(header) != 1:
        raise RuntimeError('Cannot locate frontend variables in ' + str(NFS_TEMPLATE))
    frontend = text.split(header, 1)[1].split('\nnode:', 1)[0]
    if re.search(r'(?m)^    fstab:', frontend):
        if re.search(r'(?m)^    fstab: \[\][ \t]*$', frontend):
            return False
        raise RuntimeError('Unexpected frontend fstab override in ' + str(NFS_TEMPLATE))
    NFS_TEMPLATE.write_text(text.replace(header, header +
        '    # The screenshot lab prepares the frontend mount as root.\n'
        '    fstab: []\n', 1))
    progress('Using the prepared frontend NFS mount; OneDeploy mounts the nodes.')
    return True


def prepare():
    data = metadata()
    previous = json.loads(MARKER.read_text()) if MARKER.exists() else {}
    # Pages share a lab-level record. Old invocation markers and resource names
    # never block a new frontend; only IDs allocated by this lab are cleaned up.
    state = previous if previous.get('lab_id') == data['lab_id'] else dict(
        lab_id=data['lab_id'], resources={}, active={}, seen_ids=[], nfs_ready=False)
    progress('Starting the preinstalled OneForm service')
    # OneForm runs as oneadmin. Also repair retained labs prepared before the
    # token writer granted its group access to a root-owned configuration.
    config = Path('/etc/one/oneform-server.conf')
    shutil.chown(config, user='root', group='oneadmin')
    config.chmod(0o640)
    # The NFS inventory defines fstab entries for both frontend and nodes.
    # Select OneDeploy's mount tasks before datastore symlinks are configured.
    text = config.read_text()
    line = ':onedeploy_tags: ' + ONEDEPLOY_TAGS
    updated, count = re.subn(r'(?m)^:onedeploy_tags:.*$', lambda _: line, text)
    if not count:
        updated = text.rstrip() + '\n' + line + '\n'
    changed = updated != text
    if changed:
        config.write_text(updated)
    subprocess.run(['systemctl', 'reset-failed', 'opennebula-form'], check=True, timeout=30)
    subprocess.run(['systemctl', 'restart' if changed else 'start', 'opennebula-form'], check=True, timeout=30)
    deadline = time.monotonic() + 60
    while True:
        try:
            driver = json.loads(one('oneform', 'show', 'onprem', '--json'))
            break
        except RuntimeError:
            if time.monotonic() >= deadline:
                raise RuntimeError('OneForm/onprem is unavailable; inspect opennebula-form and oneform.log.')
            time.sleep(3)
    if not {'nfs_cluster', 'ssh_cluster'}.issubset({c['inventory'] for c in driver.get('deployment_confs', [])}):
        raise RuntimeError('The onprem driver needs nfs_cluster and ssh_cluster inventories.')
    if driver.get('state') != 'ENABLED':
        one('oneform', 'enable', 'onprem')
    scope_frontend_nfs_mounts()
    if not state['nfs_ready']:
        prepare_nfs()
        state['nfs_ready'] = True
    # This baseline scopes UI allocations; it does not reject or reuse resources
    # based on their names, and never modifies unrelated existing provisions.
    state['seen_ids'] = sorted(set(state['seen_ids']) | {str(p['ID']) for p in pool()})
    save(state)
    progress('Dedicated targets and NFS are ready; recipes submit real OneForm deployments.')


def require_owned(state, identity, doc):
    tracked = state['resources'][str(identity)]
    allowed = {target['address'] for target in metadata()['targets'].values()}
    hosts = set(body(doc).get('user_inputs_values', {}).get('oneform_onprem_hosts', []))
    mismatches = []
    for field, expected in (('ID', str(identity)), ('NAME', tracked['name']), ('UID', '0')):
        actual = str(doc.get(field))
        if actual != expected:
            mismatches.append(f'{field}={actual!r}, expected {expected!r}')
    if not hosts or not hosts.issubset(allowed):
        mismatches.append(f'hosts={sorted(hosts)!r}, expected nonempty hosts within {sorted(allowed)!r}')
    if mismatches:
        raise RuntimeError('Provision identity/targets changed: ' + '; '.join(mismatches)
                           + '; leaving resources for inspection.')


def record(kind):
    state = load()
    matches = [p for p in pool() if p['NAME'] == NAMES[kind] and str(p['ID']) not in state['seen_ids']]
    if len(matches) != 1:
        raise RuntimeError('Expected exactly one newly submitted ' + NAMES[kind] + ' provision.')
    identity = str(matches[0]['ID'])
    state['resources'][identity] = dict(name=NAMES[kind], kind=kind)
    state['active'][kind] = identity
    state['seen_ids'].append(identity)
    save(state)
    require_owned(state, identity, document(identity))
    progress(f'Recorded {NAMES[kind]} provision {identity}')


def wait_state(kind, failure=False, recovering=False):
    state = load()
    identity = state['active'][kind]
    started = time.monotonic()
    deadline = started + DEPLOYMENT_TIMEOUT
    next_report = 0
    saw_activity = False
    left_failure = False
    while True:
        doc = document(identity)
        require_owned(state, identity, doc)
        current = body(doc)['state']
        now = time.monotonic()
        if current != 'RUNNING':
            saw_activity = True
        if current.endswith('_FAILURE'):
            if failure:
                progress(f'Observed the genuine failed operation: {current}')
                return
            # Recovery is asynchronous. Briefly allow the old failed state
            # while its accepted job is waiting to start; a new failure is fatal.
            if not (recovering and not left_failure and now - started < 60):
                raise RuntimeError(f'Provision {identity} entered {current}; inspect its OneForm logs.')
        else:
            left_failure = True
        if current == 'RUNNING' and not failure:
            state['resources'][identity]['cluster_id'] = body(doc)['one_objects']['cluster']['id']
            save(state)
            progress(f'{NAMES[kind]} is RUNNING')
            return
        if failure and saw_activity and current == 'RUNNING':
            raise RuntimeError('The restricted NFS access did not fail the scale operation as expected.')
        if now >= deadline:
            raise RuntimeError(f'Timed out waiting for provision {identity}; last state: {current}')
        if now >= next_report:
            progress(f'Provision {identity}: {current}; waiting for ' + ('failure' if failure else 'RUNNING'))
            next_report = now + 15
        time.sleep(3)


def fail_scale():
    state = load()
    identity = state['active']['nfs']
    require_owned(state, identity, document(identity))
    progress('Restricting NFS access only for the fresh recovery target')
    set_exports(allow_recovery=False)
    host = metadata()['targets']['recovery-host']['address']
    one('oneprovision', 'add-host', identity, '--hosts', host)
    # This uses a real NFS permission failure. No document, state or log is forged.
    wait_state('nfs', failure=True)


def cleanup():
    if not MARKER.exists():
        return
    state = load()
    set_exports()
    present = {str(p['ID']): p for p in pool()}
    # Validate all identities before the first deletion.
    for identity in state['resources']:
        if identity in present:
            doc = document(identity, missing_ok=True)
            if doc is not None:
                require_owned(state, identity, doc)
    for identity in reversed(list(state['resources'])):
        if identity not in present:
            continue
        doc = document(identity, missing_ok=True)
        if doc is None:
            continue
        require_owned(state, identity, doc)
        initial_state = body(doc)['state']
        if initial_state == 'DONE':
            continue
        progress('Deprovisioning this lab\'s OneForm provision ' + identity)
        try:
            one('oneprovision', 'delete', identity, '--force')
        except OneCommandError as error:
            if error.not_found:
                continue
            raise
        started = time.monotonic()
        deadline = started + DEPLOYMENT_TIMEOUT
        transitioned = False
        while True:
            # Deletion is asynchronous: a pool check followed by show can race
            # the document's removal. Poll the document directly and accept 404.
            doc = document(identity, missing_ok=True)
            if doc is None:
                break
            require_owned(state, identity, doc)
            current = body(doc)['state']
            if current == 'DONE':
                break
            if current != initial_state:
                transitioned = True
            if current.endswith('_FAILURE') and (transitioned or time.monotonic() - started >= 60):
                raise RuntimeError(f'Deprovision {identity} failed: {current}; lab retained.')
            if time.monotonic() >= deadline:
                raise RuntimeError('Timed out deprovisioning ' + identity)
            time.sleep(3)
    MARKER.unlink()
    VARIABLES.unlink(missing_ok=True)
    progress('Native OneForm cleanup completed; the runner can terminate its dedicated VMs.')


if __name__ == '__main__':
    command = sys.argv[1]
    if command == 'prepare':
        prepare()
    elif command == 'record':
        record(sys.argv[2])
    elif command == 'wait-running':
        wait_state(sys.argv[2])
    elif command == 'wait-recovery':
        wait_state(sys.argv[2], recovering=True)
    elif command == 'fail-scale':
        fail_scale()
    elif command == 'restore-nfs':
        set_exports()
    elif command == 'cleanup':
        cleanup()
    else:
        raise SystemExit('Unknown Cluster Provisioning checkpoint: ' + command)
PY
python3 -u /root/screenshot-lab/cluster-provisioning.py prepare
