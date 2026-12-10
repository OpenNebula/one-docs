set -eu
install -d -m 700 /root/screenshot-lab
umask 077
cat > /root/screenshot-lab/hosts-clusters.py <<'PY'
"""Fixtures for host, cluster and PCI forms in a disposable preinstalled lab."""
import json
from pathlib import Path
import re
import shlex
import socket
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

# Edit these names to change the examples shown in Sunstone.
NAMES = dict(cluster='production', preview_cluster='staging',
             preview_host='kvm-node-02', template='PCI example')
EVC_PREFERENCE = ('qemu64', 'SandyBridge', 'Nehalem')
MARKER = Path('/root/screenshot-lab/hosts-clusters-workflow.json')
VARIABLES = Path('/root/screenshot-lab/hosts-clusters-capture-env.json')
COMMANDS = dict(hosts=('onehost', 'HOST'), clusters=('onecluster', 'CLUSTER'),
                datastores=('onedatastore', 'DATASTORE'), networks=('onevnet', 'VNET'))


def progress(message):
    print('[Hosts and Clusters] ' + message, flush=True)


def one(*args):
    result = subprocess.run(['su', '-', 'oneadmin', '-c', shlex.join(map(str, args))],
                            text=True, capture_output=True, timeout=90)
    if result.returncode:
        raise RuntimeError(str(args[0]) + ' failed: ' + result.stderr.strip())
    return result.stdout


def pool(kind):
    command, tag = COMMANDS[kind]
    return ET.fromstring(one(command, 'list', '-x')).findall(tag)


def info(kind, identity):
    return ET.fromstring(one(COMMANDS[kind][0], 'show', str(identity), '-x'))


def members(cluster, kind):
    return {entry.text for entry in cluster.findall(kind + '/ID')}


def save(state):
    temporary = MARKER.with_suffix('.tmp')
    temporary.write_text(json.dumps(state, indent=2) + '\n')
    temporary.chmod(0o600)
    temporary.replace(MARKER)
    values = dict(LAB_HOST_ID=state['host_id'], LAB_HOST_NAME=state['host_name'],
                  LAB_CLUSTER_ID=state['cluster_id'], LAB_CLUSTER_NAME=state['cluster_name'],
                  LAB_EVC_MODEL=state['evc_model'], LAB_PREVIEW_HOST=NAMES['preview_host'],
                  LAB_PREVIEW_CLUSTER=NAMES['preview_cluster'], LAB_TEMPLATE_NAME=NAMES['template'])
    VARIABLES.write_text(json.dumps(values) + '\n')
    VARIABLES.chmod(0o600)


def load():
    state = json.loads(MARKER.read_text())
    if state['lab_id'] != socket.gethostname():
        raise RuntimeError('Fixture record belongs to a different lab.')
    return state


def require_cluster(state, cluster):
    # Native IDs are recorded immediately after allocation. No public workflow
    # attributes are added to the cluster; its Attributes panel is documented.
    if (cluster.findtext('ID') != state['cluster_id'] or
            cluster.findtext('NAME') != state['cluster_name'] or
            not members(cluster, 'HOSTS').issubset({state['host_id']}) or
            not members(cluster, 'DATASTORES').issubset(set(state['datastores'])) or
            not members(cluster, 'VNETS').issubset(set(state['networks']))):
        raise RuntimeError('Cluster identity or membership changed; leaving the lab for inspection.')


def require_host(state):
    host = info('hosts', state['host_id'])
    if (host.findtext('NAME') != state['host_name'] or
            host.findtext('CLUSTER_ID') not in (state['cluster_id'], state['original_cluster'])):
        raise RuntimeError('Baseline host identity or cluster changed; leaving it untouched.')
    return host


def monitored_host():
    candidates = sorted((host for host in pool('hosts') if host.findtext('VM_MAD') == 'kvm'),
                        key=lambda host: (host.findtext('NAME') != 'localhost', int(host.findtext('ID'))))
    if not candidates:
        raise RuntimeError('The preinstalled lab needs a real KVM host.')
    identity = candidates[0].findtext('ID')
    deadline = time.monotonic() + 240
    while True:
        host = info('hosts', identity)
        models = host.findtext('TEMPLATE/KVM_CPU_MODELS', '').split()
        if host.findtext('STATE') == '2' and models:
            model = next((name for name in EVC_PREFERENCE if name in models), models[0])
            return host, model
        if time.monotonic() >= deadline:
            raise RuntimeError('The KVM host has not reported its monitored CPU models.')
        progress('Waiting for the real KVM host and its EVC CPU models')
        time.sleep(5)


def attach_resources(state):
    cluster = info('clusters', state['cluster_id'])
    require_cluster(state, cluster)
    host = require_host(state)
    if host.findtext('CLUSTER_ID') != state['cluster_id']:
        one('onecluster', 'addhost', state['cluster_id'], state['host_id'])
    for identity in state['datastores']:
        if identity not in members(cluster, 'DATASTORES'):
            one('onecluster', 'adddatastore', state['cluster_id'], identity)
    for identity in state['networks']:
        if identity not in members(cluster, 'VNETS'):
            one('onecluster', 'addvnet', state['cluster_id'], identity)


def prepare():
    lab_id = socket.gethostname()
    previous = json.loads(MARKER.read_text()) if MARKER.exists() else {}
    available = {cluster.findtext('ID'): cluster for cluster in pool('clusters')}
    # Pages in this group reuse only their own recorded cluster ID. Old markers
    # and unrelated resource names do not block preparation of a fresh lab.
    if previous.get('lab_id') == lab_id and previous.get('cluster_id') in available:
        require_cluster(previous, available[previous['cluster_id']])
        require_host(previous)
        attach_resources(previous)
        save(previous)
        progress('Reusing the recorded production cluster and monitored host')
        return

    host, model = monitored_host()
    original = host.findtext('CLUSTER_ID')
    source_cluster = available[original]
    # File datastores are not scheduling resources for this example cluster.
    stores = {store.findtext('ID') for store in pool('datastores') if store.findtext('TYPE') in ('0', '1')}
    state = dict(lab_id=lab_id, host_id=host.findtext('ID'), host_name=host.findtext('NAME'),
                 original_cluster=original, evc_model=model, cluster_name=NAMES['cluster'],
                 datastores=sorted(members(source_cluster, 'DATASTORES') & stores, key=int),
                 networks=sorted(members(source_cluster, 'VNETS'), key=int))

    # This is where the real example cluster is created. The frontend and KVM
    # host already exist in template 176; no additional VMs or images are needed.
    progress('Creating cluster ' + NAMES['cluster'])
    output = one('onecluster', 'create', NAMES['cluster'])
    match = re.search(r'(?m)^ID:\s*(\d+)\s*$', output)
    if match is None:
        raise RuntimeError('Cannot read the allocated cluster ID: ' + output.strip())
    state['cluster_id'] = match.group(1)
    save(state)

    progress('Adding the monitored host and sharing its existing datastores and networks')
    attach_resources(state)
    require_cluster(state, info('clusters', state['cluster_id']))
    save(state)
    progress('Ready; the EVC recipe will apply the monitored model ' + model)


def verify_evc():
    state = load()
    cluster = info('clusters', state['cluster_id'])
    require_cluster(state, cluster)
    if cluster.findtext('TEMPLATE/EVC_MODE') != state['evc_model']:
        raise RuntimeError('Sunstone did not save the selected EVC model.')
    progress('Verified the EVC model saved by Sunstone: ' + state['evc_model'])


def cleanup():
    if not MARKER.exists():
        return
    state = load()
    cluster = next((row for row in pool('clusters') if row.findtext('ID') == state['cluster_id']), None)
    host = require_host(state)
    if cluster is not None:
        require_cluster(state, info('clusters', state['cluster_id']))
    if host.findtext('CLUSTER_ID') == state['cluster_id']:
        progress('Restoring the host to its original cluster')
        one('onecluster', 'addhost', state['original_cluster'], state['host_id'])
    if cluster is not None:
        # Remove only this cluster's associations. Baseline datastores, networks
        # and the monitored host themselves are preserved.
        current = info('clusters', state['cluster_id'])
        require_cluster(state, current)
        for identity in sorted(members(current, 'VNETS'), key=int):
            one('onecluster', 'delvnet', state['cluster_id'], identity)
        for identity in sorted(members(current, 'DATASTORES'), key=int):
            one('onecluster', 'deldatastore', state['cluster_id'], identity)
        one('onecluster', 'delete', state['cluster_id'])
    MARKER.unlink()
    VARIABLES.unlink(missing_ok=True)
    progress('Removed the example cluster and restored the baseline host')


if __name__ == '__main__':
    {'prepare': prepare, 'verify-evc': verify_evc, 'cleanup': cleanup}[sys.argv[1]]()
PY
python3 -u /root/screenshot-lab/hosts-clusters.py prepare
