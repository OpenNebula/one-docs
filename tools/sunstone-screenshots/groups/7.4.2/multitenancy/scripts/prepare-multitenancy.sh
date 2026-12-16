set -eu
install -d -m 700 /root/screenshot-lab
umask 077
cat > /root/screenshot-lab/multitenancy.py <<'PY'
"""Native accounts and usage records for the disposable multitenancy lab."""
import base64
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import pwd
import re
import shlex
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from urllib.error import URLError
from urllib.request import urlopen
import xml.etree.ElementTree as ET

# Edit these names, costs and VM sizing to change the examples in Sunstone.
NAMES = dict(group='engineering', second_group='operations', user='oneuser',
             group_admin='team-admin', cloud_user='cloud-user', vdc='Production',
             template='Alpine server', vm='application-server')
SOURCE_TEMPLATE = 'Alpine'  # Reuse a cached disk; no Marketplace download.
CPU, MEMORY = '0.5', '256'
COSTS = dict(CPU_COST='0.2', MEMORY_COST='0.0001', DISK_COST='0.00005')
LAB_PASSWORD = 'lab-only'  # Disposable fixture users, never a CI credential.
USAGE_SECONDS = 60  # Real runtime before closing the first accounting record.
MARKER = Path('/root/screenshot-lab/multitenancy-workflow.json')
VARIABLES = Path('/root/screenshot-lab/multitenancy-capture-env.json')
VIEWS = Path('/etc/one/fireedge/sunstone/views')
COMMANDS = dict(groups=('onegroup', 'GROUP'), users=('oneuser', 'USER'),
                vdcs=('onevdc', 'VDC'), templates=('onetemplate', 'VMTEMPLATE'),
                vms=('onevm', 'VM'))


def prepare():
    state = load() if MARKER.exists() and json.loads(MARKER.read_text()).get('lab_id') == socket.gethostname() else dict(
        lab_id=socket.gethostname(), resources={}, acls={})
    save(state)

    # 1. Groups and users. These calls are where accounts are allocated.
    group = ensure(state, 'group', 'groups', 'onegroup', 'create', NAMES['group'])
    second = ensure(state, 'second_group', 'groups', 'onegroup', 'create', NAMES['second_group'])
    one('onegroup', 'update', group, '--append', input='''FIREEDGE=[
VIEWS="user,cloud", DEFAULT_VIEW="user",
GROUP_ADMIN_VIEWS="groupadmin,user,cloud", GROUP_ADMIN_DEFAULT_VIEW="groupadmin"]''')
    for key, view in [('user', 'user'), ('group_admin', 'groupadmin'), ('cloud_user', 'cloud')]:
        user = ensure(state, key, 'users', 'oneuser', 'create', NAMES[key], LAB_PASSWORD,
                      '--group', group)
        one('oneuser', 'update', user, '--append', input=
            f'FIREEDGE=[DEFAULT_VIEW="{view}",SCHEME="system",LANG="en_US",DISABLE_ANIMATIONS="YES"]')
    if identity(state, 'user') not in [n.text for n in info('groups', second).findall('USERS/ID')]:
        one('oneuser', 'addgroup', identity(state, 'user'), second)
    if identity(state, 'group_admin') not in [n.text for n in info('groups', group).findall('ADMINS/ID')]:
        one('onegroup', 'addadmin', group, identity(state, 'group_admin'))
    track_acls(state)
    quota = 'VM=[VMS=8,CPU=8,MEMORY=4096,SYSTEM_DISK_SIZE=20480]'
    one_file('onegroup', 'quota', group, input=quota)
    for key in ('user', 'group_admin', 'cloud_user'):
        one_file('oneuser', 'quota', identity(state, key), input=quota)

    # 2. A real VDC associates the engineering group with the existing cluster.
    # The source cluster, hosts, datastores and network remain baseline resources.
    vdc = ensure(state, 'vdc', 'vdcs', 'onevdc', 'create', NAMES['vdc'])
    if group not in [n.text for n in info('vdcs', vdc).findall('GROUPS/ID')]:
        one('onevdc', 'addgroup', vdc, group)
        track_acls(state)
    cluster = min(pool_command('onecluster', 'CLUSTER'), key=lambda n: int(n.findtext('ID')))
    zone = min(pool_command('onezone', 'ZONE'), key=lambda n: int(n.findtext('ID')))
    pairs = [(n.findtext('ZONE_ID'), n.findtext('CLUSTER_ID')) for n in info('vdcs', vdc).findall('CLUSTERS/CLUSTER')]
    pair = (zone.findtext('ID'), cluster.findtext('ID'))
    if pair not in pairs:
        one('onevdc', 'addcluster', vdc, *pair)
    track_acls(state)

    # 3. Clone the cached template here. The original template/disk are retained.
    sources = [n for n in pool('templates') if n.findtext('NAME', '').startswith(SOURCE_TEMPLATE)]
    if not sources:
        raise RuntimeError('Missing preinstalled Alpine template; no download was attempted.')
    source = min(sources, key=lambda n: int(n.findtext('ID')))
    template = ensure(state, 'template', 'templates', 'onetemplate', 'clone', source.findtext('ID'), NAMES['template'])
    configure_template(template)
    one('onetemplate', 'chgrp', template, group)
    one('onetemplate', 'chmod', template, '640')

    # 4. Instantiate the workload VM here. Add further launch calls here when
    # extending the examples. The native VM history supplies Accounting/Showback.
    vm = ensure(state, 'vm', 'vms', 'onetemplate', 'instantiate', template, '--name', NAMES['vm'])
    one('onevm', 'chown', vm, identity(state, 'user'), group)
    state['resources']['vm']['uid'] = identity(state, 'user')
    save(state)
    if not state.get('usage_ready'):
        wait_for('workload RUNNING', lambda: info('vms', vm).findtext('LCM_STATE') == '3')
        progress(f'Collecting {USAGE_SECONDS}s of actual VM usage')
        time.sleep(USAGE_SECONDS)
        one('onevm', 'poweroff', vm, '--hard')
        wait_for('workload POWEROFF', lambda: info('vms', vm).findtext('STATE') == '8')
        state['usage_ready'] = True
        save(state)
    calculate_showback(state)

    # 5. A working custom view, copied from the installed user view. The YAML
    # and added directory are restored/removed by cleanup, including on retries.
    configure_custom_view(state)
    values = {'LAB_' + key.upper() + '_NAME': record['name'] for key, record in state['resources'].items()}
    values.update(LAB_USER_ID=identity(state, 'user'), LAB_GROUP_ID=group,
                  LAB_PASSWORD=LAB_PASSWORD, LAB_ACL_RULE=f'#{identity(state, "user")} IMAGE+TEMPLATE/@{group} USE+MANAGE #0')
    VARIABLES.write_text(json.dumps(values) + '\n')
    VARIABLES.chmod(0o600)
    progress('Accounts, VDC, template, VM history and Showback are ready')


def progress(message):
    print('[Multitenancy] ' + message, flush=True)


def one(*args, input=None, timeout=90):
    result = subprocess.run(['su', '-', 'oneadmin', '-c', shlex.join(map(str, args))],
                            input=input, text=True, capture_output=True, timeout=timeout)
    if result.returncode:
        raise RuntimeError(str(args[0]) + ' failed: ' + result.stderr.strip())
    return result.stdout


def one_file(*args, input):
    # quota expects a filename; omitting it would open an interactive editor.
    with tempfile.NamedTemporaryFile(mode='w', prefix='multitenancy-', dir='/tmp') as file:
        file.write(input)
        file.flush()
        account = pwd.getpwnam('oneadmin')
        os.fchown(file.fileno(), account.pw_uid, account.pw_gid)
        return one(*args, file.name)


def pool_command(command, tag):
    return ET.fromstring(one(command, 'list', '-x')).findall(tag)


def pool(kind):
    return pool_command(*COMMANDS[kind])


def info(kind, identity):
    return ET.fromstring(one(COMMANDS[kind][0], 'show', str(identity), '-x'))


def save(state):
    temporary = MARKER.with_suffix('.tmp')
    temporary.write_text(json.dumps(state, indent=2) + '\n')
    temporary.chmod(0o600)
    temporary.replace(MARKER)


def load():
    state = json.loads(MARKER.read_text())
    if state['lab_id'] != socket.gethostname():
        raise RuntimeError('Fixture record belongs to a different lab.')
    return state


def identity(state, key):
    return state['resources'][key]['id']


def require_owned(record, resource):
    if (resource.findtext('ID') != record['id'] or resource.findtext('NAME') != record['name'] or
            ('uid' in record and resource.findtext('UID') != record['uid'])):
        raise RuntimeError('Recorded resource identity changed; leaving it for inspection.')
    if record['kind'] in ('groups', 'vdcs') and int(record['id']) < 100:
        raise RuntimeError('Refusing to delete or adopt a system group/VDC.')
    if record['kind'] == 'users' and int(record['id']) < 2:
        raise RuntimeError('Refusing to delete or adopt a system user.')
    return resource


def existing(state, key):
    record = state['resources'].get(key)
    if record is None:
        return None
    node = next((r for r in pool(record['kind']) if r.findtext('ID') == record['id']), None)
    return require_owned(record, node) if node is not None else None


def ensure(state, key, kind, *args):
    # Only recorded IDs in this lab are reused. Stale names never block setup.
    if existing(state, key) is not None:
        return identity(state, key)
    progress('Creating ' + NAMES[key])
    output = one(*args, timeout=300)
    match = re.search(r'(?:VM |Template )?ID:\s*(\d+)', output)
    if not match:
        raise RuntimeError('Allocation returned no resource ID.')
    record = dict(id=match.group(1), kind=kind, name=NAMES[key])
    if kind in ('templates', 'vms'):
        record['uid'] = '0'
    state['resources'][key] = record
    if key == 'vm':
        state.pop('usage_ready', None)
    save(state)  # Record each allocation before attempting another command.
    if kind == 'groups':
        track_acls(state)
    return record['id']


def wait_for(description, predicate, timeout=600):
    deadline = time.monotonic() + timeout
    while not predicate():
        if time.monotonic() >= deadline:
            raise RuntimeError('Timed out waiting for ' + description + '; inspect the retained lab.')
        progress('Waiting for ' + description)
        time.sleep(5)


def configure_template(identity):
    template = info('templates', identity).find('TEMPLATE')
    for tag in ('NIC', 'NIC_DEFAULT', 'CONTEXT', 'SCHED_REQUIREMENTS', 'SCHED_DS_REQUIREMENTS'):
        for node in template.findall(tag):
            template.remove(node)
    # Network-free workload: reports need a real VM, but no inbound access.
    for tag, value in dict(CPU=CPU, VCPU='1', MEMORY=MEMORY, **COSTS).items():
        node = template.find(tag)
        if node is None:
            node = ET.SubElement(template, tag)
        node.text = value
    one('onetemplate', 'update', identity, input=ET.tostring(template, encoding='unicode'))


def track_acls(state):
    groups = [r['id'] for r in state['resources'].values() if r['kind'] == 'groups']
    for rule in pool_command('oneacl', 'ACL'):
        if any(re.search(r'@' + gid + r'\b', rule.findtext('STRING', '')) for gid in groups):
            state['acls'].setdefault(rule.findtext('ID'), ET.tostring(rule, encoding='unicode'))
    save(state)


def calculate_showback(state):
    month = datetime.now().strftime('%m/%Y')
    one('oneshowback', 'calculate', '--start', month, '--end', month, timeout=300)
    rows = ET.fromstring(one('oneshowback', 'list', '--userfilter', identity(state, 'user'), '-x'))
    # VM_ID is the CLI table column; native Showback XML uses SHOWBACK/VMID.
    if not any(n.text == identity(state, 'vm') for n in rows.findall('SHOWBACK/VMID')):
        raise RuntimeError('Native Showback has no record for the workload VM; inspect its history.')


def configure_custom_view(state):
    if state.get('views_ready'):
        return
    path = VIEWS / 'sunstone-views.yaml'
    destination = VIEWS / 'training'
    if 'views_backup' not in state:
        stat = path.stat()
        state['views_backup'] = dict(content=base64.b64encode(path.read_bytes()).decode(),
            mode=stat.st_mode & 0o777, uid=stat.st_uid, gid=stat.st_gid,
            created_directory=not destination.exists())
        save(state)
    if not destination.exists():
        shutil.copytree(VIEWS / 'user', destination)
        # copytree preserves modes, but not ownership. Keep restricted config
        # files readable by the oneadmin service account after the copy.
        for target in [destination, *destination.rglob('*')]:
            source = VIEWS / 'user' / target.relative_to(destination)
            stat = source.stat()
            os.chown(target, stat.st_uid, stat.st_gid)
    script = "require 'yaml'; p=ARGV[0]; c=YAML.load_file(p); c['views']['training']={'name'=>'Training view','description'=>'User view for the training team'}; File.write(p,YAML.dump(c))"
    subprocess.run(['ruby', '-e', script, str(path)], check=True, capture_output=True)
    state['views_backup']['modified_sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
    save(state)
    subprocess.run(['systemctl', 'restart', 'opennebula-fireedge'], check=True, timeout=90)
    wait_for('FireEdge HTTP after restart', fireedge_ready, timeout=90)
    state['views_ready'] = True
    save(state)


def fireedge_ready():
    try:
        with urlopen('http://127.0.0.1:80', timeout=5) as response:
            return response.status == 200
    except (URLError, TimeoutError):
        return False


def cleanup():
    if not MARKER.exists():
        return
    state = load()
    # Validate every recorded object and rule before starting teardown.
    for key in state['resources']:
        existing(state, key)
    acls = {n.findtext('ID'): ET.tostring(n, encoding='unicode') for n in pool_command('oneacl', 'ACL')}
    for identity_, original in state['acls'].items():
        if identity_ in acls and acls[identity_] != original:
            raise RuntimeError('Recorded ACL changed; leaving it for inspection.')
    owned_users = {r['id'] for r in state['resources'].values() if r['kind'] == 'users'}
    for key in ('group', 'second_group'):
        group = existing(state, key)
        if group is not None and any(n.text not in owned_users for n in group.findall('USERS/ID')):
            raise RuntimeError('Group has additional users; leaving it for inspection.')
    for kind in ('templates', 'vms'):
        recorded = {r['id'] for r in state['resources'].values() if r['kind'] == kind}
        if any(n.findtext('UID') in owned_users and n.findtext('ID') not in recorded for n in pool(kind)):
            raise RuntimeError('Fixture users own additional resources; leaving them for inspection.')
    backup = state.get('views_backup')
    if backup:
        content = (VIEWS / 'sunstone-views.yaml').read_bytes()
        if (content != base64.b64decode(backup['content']) and
                hashlib.sha256(content).hexdigest() != backup.get('modified_sha256')):
            raise RuntimeError('View configuration changed externally; leaving it for inspection.')

    vm = existing(state, 'vm')
    if vm is not None and vm.findtext('STATE') != '6':
        one('onevm', 'terminate', identity(state, 'vm'), '--hard')
        wait_for('workload DONE', lambda: info('vms', identity(state, 'vm')).findtext('STATE') == '6', timeout=300)
    # VDC deletion removes its generated ACLs. The cached source image is shared
    # by the clone and is never deleted. Group membership is removed with users.
    for key in ('template', 'vdc', 'user', 'group_admin', 'cloud_user'):
        if existing(state, key) is not None:
            one(COMMANDS[state['resources'][key]['kind']][0], 'delete', identity(state, key))
    remaining = {n.findtext('ID') for n in pool_command('oneacl', 'ACL')}
    for identity_ in state['acls']:
        if identity_ in remaining:
            one('oneacl', 'delete', identity_)
    for key in ('second_group', 'group'):
        if existing(state, key) is not None:
            one('onegroup', 'delete', identity(state, key))
    if backup:
        path = VIEWS / 'sunstone-views.yaml'
        original = base64.b64decode(backup['content'])
        if path.read_bytes() != original:
            if hashlib.sha256(path.read_bytes()).hexdigest() != backup.get('modified_sha256'):
                raise RuntimeError('View configuration changed externally; leaving it for inspection.')
            path.write_bytes(original)
            path.chmod(backup['mode'])
            os.chown(path, backup['uid'], backup['gid'])
        if backup['created_directory'] and (VIEWS / 'training').exists():
            shutil.rmtree(VIEWS / 'training')
        subprocess.run(['systemctl', 'restart', 'opennebula-fireedge'], check=True, timeout=90)
    MARKER.unlink()
    VARIABLES.unlink(missing_ok=True)
    progress('Removed fixture resources and restored view configuration')


if __name__ == '__main__':
    {'prepare': prepare, 'cleanup': cleanup}[sys.argv[1]]()
PY
python3 -u /root/screenshot-lab/multitenancy.py prepare
