set -eu
install -d -m 700 /root/screenshot-lab
umask 077
cat > /root/screenshot-lab/network-storage.py <<'PY'
"""Shared network fixtures for a disposable preinstalled screenshot lab."""
import json
from pathlib import Path
import re
import shlex
import socket
import subprocess
import sys
import xml.etree.ElementTree as ET

# Edit these examples to change the names and values shown in Sunstone.
NAMES = dict(network='private-network', network_template='private-network-template',
             preview_network='application-network', cache_datastore='local-images',
             restic_datastore='restic-backups', rsync_datastore='rsync-backups')
EXAMPLES = dict(network_address='192.168.50.0', first_address='192.168.50.10',
                network_mask='255.255.255.0', addresses=32,
                backup_host='192.0.2.20', backup_user='oneadmin')
MARKER = Path('/root/screenshot-lab/network-storage-workflow.json')
VARIABLES = Path('/root/screenshot-lab/network-storage-capture-env.json')
COMMANDS = dict(network=('onevnet', 'VNET'), network_template=('onevntemplate', 'VNTEMPLATE'))


def progress(message):
    print('[Networking and Storage] ' + message, flush=True)


def one(*args, input=None):
    result = subprocess.run(['su', '-', 'oneadmin', '-c', shlex.join(map(str, args))],
                            input=input, text=True, capture_output=True, timeout=90)
    if result.returncode:
        raise RuntimeError(str(args[0]) + ' failed: ' + result.stderr.strip())
    return result.stdout


def pool(command, tag):
    return ET.fromstring(one(command, 'list', '-x')).findall(tag)


def save(state):
    temporary = MARKER.with_suffix('.tmp')
    temporary.write_text(json.dumps(state, indent=2) + '\n')
    temporary.chmod(0o600)
    temporary.replace(MARKER)


def require_identity(kind, record, resource):
    if (resource.findtext('ID') != record['id'] or resource.findtext('UID') != '0' or
            resource.findtext('NAME') != record['name']):
        raise RuntimeError(kind + ' identity changed; leaving the lab for inspection.')


def remember(state, kind, output, name):
    match = re.search(r'(?m)^ID:\s*(\d+)\s*$', output)
    if match is None:
        raise RuntimeError('Cannot read the allocated ' + kind + ' ID: ' + output.strip())
    state['resources'][kind] = dict(id=match.group(1), name=name)
    # Persist each native allocation before attempting the next one.
    save(state)


def network_attributes(name, bridge):
    return f'''NAME = {json.dumps(name)}
DESCRIPTION = "Private application network"
VN_MAD = "bridge"
BRIDGE = {json.dumps(bridge)}
NETWORK_ADDRESS = {json.dumps(EXAMPLES['network_address'])}
NETWORK_MASK = {json.dumps(EXAMPLES['network_mask'])}
AR = [ TYPE = "IP4", IP = {json.dumps(EXAMPLES['first_address'])}, SIZE = {EXAMPLES['addresses']} ]
'''


def publish(state, image_datastore):
    values = dict(LAB_NETWORK_NAME=state['resources']['network']['name'],
                  LAB_VNET_TEMPLATE_NAME=state['resources']['network_template']['name'],
                  LAB_PREVIEW_NETWORK=NAMES['preview_network'], LAB_BRIDGE=state['bridge'],
                  LAB_IMAGE_DATASTORE_NAME=image_datastore,
                  LAB_CACHE_DATASTORE_NAME=NAMES['cache_datastore'],
                  LAB_RESTIC_DATASTORE_NAME=NAMES['restic_datastore'],
                  LAB_RSYNC_DATASTORE_NAME=NAMES['rsync_datastore'],
                  LAB_BACKUP_HOST=EXAMPLES['backup_host'], LAB_BACKUP_USER=EXAMPLES['backup_user'])
    VARIABLES.write_text(json.dumps(values) + '\n')
    VARIABLES.chmod(0o600)


def prepare():
    lab_id = socket.gethostname()
    previous = json.loads(MARKER.read_text()) if MARKER.exists() else {}
    state = previous if previous.get('lab_id') == lab_id else dict(lab_id=lab_id, resources={})
    networks = pool('onevnet', 'VNET')
    templates = pool('onevntemplate', 'VNTEMPLATE')
    stores = pool('onedatastore', 'DATASTORE')
    image = next((store for store in stores if store.findtext('TYPE') == '0'), None)
    if image is None:
        raise RuntimeError('The preinstalled lab needs an Image Datastore for the datastore list.')
    if 'bridge' not in state:
        source = next((network for network in networks
                       if network.findtext('BRIDGE') or network.findtext('TEMPLATE/BRIDGE')), None)
        if source is None:
            raise RuntimeError('The preinstalled lab needs an existing bridged virtual network.')
        state['bridge'] = source.findtext('BRIDGE') or source.findtext('TEMPLATE/BRIDGE')
        clusters = pool('onecluster', 'CLUSTER')
        cluster = next((row for row in clusters if row.findtext('NAME') == 'default'),
                       next(iter(clusters), None))
        if cluster is None:
            raise RuntimeError('The preinstalled lab needs an existing cluster.')
        state['cluster_id'] = cluster.findtext('ID')

    # Reuse only IDs recorded by this lab. Unrelated names and older lab markers
    # do not block preparation, and are never adopted or deleted.
    for kind, resources in (('network', networks), ('network_template', templates)):
        record = state['resources'].get(kind)
        existing = next((row for row in resources if record and row.findtext('ID') == record['id']), None)
        if existing is not None:
            require_identity(kind, record, existing)
            continue

        if kind == 'network':
            # Create the real example network here. No VMs are attached to it.
            progress('Creating network ' + NAMES['network'])
            output = one('onevnet', 'create', '--cluster', state['cluster_id'],
                         input=network_attributes(NAMES['network'], state['bridge']))
            remember(state, kind, output, NAMES['network'])
        else:
            # Create the selectable template here; the recipe opens its picker.
            progress('Creating network template ' + NAMES['network_template'])
            output = one('onevntemplate', 'create',
                         input=network_attributes(NAMES['network_template'], state['bridge']))
            remember(state, kind, output, NAMES['network_template'])

    publish(state, image.findtext('NAME'))
    progress('Ready; datastore and backup recipes open configuration forms without submitting them')


def cleanup():
    if not MARKER.exists():
        return
    state = json.loads(MARKER.read_text())
    if state['lab_id'] != socket.gethostname():
        raise RuntimeError('Fixture record belongs to a different lab.')
    pending = []
    # Validate all recorded objects before deleting either one.
    for kind, record in state['resources'].items():
        command, tag = COMMANDS[kind]
        resource = next((row for row in pool(command, tag) if row.findtext('ID') == record['id']), None)
        if resource is None:
            continue
        require_identity(kind, record, resource)
        if kind == 'network' and (resource.findall('VMS/ID') or int(resource.findtext('USED_LEASES', '0'))):
            raise RuntimeError('The example network is in use; leaving it for inspection.')
        pending.append((command, record['id']))
    for command, identity in pending:
        one(command, 'delete', identity)
    MARKER.unlink()
    VARIABLES.unlink(missing_ok=True)
    progress('Removed the example network and network template')


if __name__ == '__main__':
    {'prepare': prepare, 'cleanup': cleanup}[sys.argv[1]]()
PY
python3 -u /root/screenshot-lab/network-storage.py prepare
