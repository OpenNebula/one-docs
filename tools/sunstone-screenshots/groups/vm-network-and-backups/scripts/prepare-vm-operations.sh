set -eu
install -d -m 700 /root/screenshot-lab
umask 077
cat > /root/screenshot-lab/vm-operations.py <<'PY'
"""Real fixtures shared by the VM, network and backup screenshot pages."""
import base64
import hashlib
import json
import os
from pathlib import Path
import pwd
import re
import shlex
import socket
import subprocess
import sys
import tempfile
import time
import uuid
import xml.etree.ElementTree as ET

# Edit names and sizing here. The native creation/instantiation calls are in
# prepare(); USER_INPUTS below control the three instantiation-form examples.
NAMES = dict(template='Alpine server', vm='application-server', flat='Blog inputs',
             grouped='Blog and database', metadata='Blog and database with help',
             network='private-network', network_template='private-network-template',
             security_group='web-access', extra_security_group='monitoring-access',
             router_template='Router form example', router='application-router',
             encrypted_image='encrypted-data', backup_datastore='local-backups')
CPU, MEMORY = '0.5', '256'
SOURCE_TEMPLATE = 'Alpine'  # Matches the oldest preinstalled Alpine template.
LAB_PASSWORD = 'lab-only'  # Disposable guest login; never a host or CI credential.
MARKER = Path('/root/screenshot-lab/vm-operations-workflow.json')
VARIABLES = Path('/root/screenshot-lab/vm-operations-capture-env.json')
COMMANDS = dict(templates=('onetemplate', 'VMTEMPLATE'), vms=('onevm', 'VM'),
                networks=('onevnet', 'VNET'), network_templates=('onevntemplate', 'VNTEMPLATE'),
                security_groups=('onesecgroup', 'SECURITY_GROUP'), routers=('onevrouter', 'VROUTER'),
                images=('oneimage', 'IMAGE'), datastores=('onedatastore', 'DATASTORE'))
FLAT_INPUTS = dict(BLOG_TITLE='M|text|Blog Title', BLOG_DESCRIPTION='O|text|Blog Description',
    MYSQL_ENDPOINT='M|text|MySQL Endpoint', MYSQL_USER='O|password|MySQL User',
    MYSQL_PASSWORD='O|password|MySQL Password', MYSQL_ADDITIONAL='O|boolean|Define additional parameters',
    MYSQL_SOCKET='O|text|MySQL Socket', MYSQL_CHARSET='O|text|MySQL Charset')
GROUPED_INPUTS = dict(ONEAPP_BLOG_CONF_TITLE='M|text|Blog Title',
    ONEAPP_BLOG_CONF_DESCRIPTION='O|text|Blog Description',
    ONEAPP_MYSQL_CONFIG_ENDPOINT='M|text|MySQL Endpoint',
    ONEAPP_MYSQL_CONFIG_USER='O|password|MySQL User',
    ONEAPP_MYSQL_CONFIG_PASSWORD='O|password|MySQL Password',
    ONEAPP_MYSQL_ADDITIONAL_ENABLED='O|boolean|Define additional parameters',
    ONEAPP_MYSQL_ADDITIONAL_SOCKET='O|text|MySQL Socket',
    ONEAPP_MYSQL_ADDITIONAL_CHARSET='O|text|MySQL Charset')
INPUT_METADATA = [dict(NAME='BLOG', TITLE='Blog', TYPE='APP',
    DESCRIPTION='This tab includes all the information about the blog section in this template.'),
    dict(NAME='MYSQL', TITLE='MySQL', TYPE='APP'),
    dict(NAME='CONFIG', TITLE='Configuration', TYPE='GROUP', DESCRIPTION='MySQL configuration parameters'),
    dict(NAME='ADDITIONAL', TITLE='Additional parameters', TYPE='GROUP', DESCRIPTION='Additional MySQL parameters')]


def progress(message):
    print('[VM, Network and Backups] ' + message, flush=True)


def one(*args, input=None, timeout=90):
    result = subprocess.run(['su', '-', 'oneadmin', '-c', shlex.join(map(str, args))],
                            input=input, text=True, capture_output=True, timeout=timeout)
    if result.returncode:
        raise RuntimeError(str(args[0]) + ' failed: ' + result.stderr.strip())
    return result.stdout


def one_file(*args, input, timeout=90):
    # Some commands require an explicit filename even though other OpenNebula
    # CLIs accept stdin. Use a real private file readable after switching users;
    # reopening /dev/stdin can fail when its pipe belongs to root.
    with tempfile.NamedTemporaryFile(mode='w', prefix='vm-operations-', suffix='.one', dir='/tmp') as template:
        template.write(input)
        template.flush()
        account = pwd.getpwnam('oneadmin')
        os.fchown(template.fileno(), account.pw_uid, account.pw_gid)
        return one(*args, template.name, timeout=timeout)


def pool(kind):
    command, tag = COMMANDS[kind]
    return ET.fromstring(one(command, 'list', '-x')).findall(tag)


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


def require_owned(record, resource):
    if (resource.findtext('ID') != record['id'] or resource.findtext('UID') != '0' or
            resource.findtext('NAME') != record['name']):
        raise RuntimeError('Recorded resource identity changed; leaving the lab for inspection.')
    return resource


def existing(state, key):
    record = state['resources'].get(key)
    if record is None:
        return None
    resource = next((row for row in pool(record['kind']) if row.findtext('ID') == record['id']), None)
    return require_owned(record, resource) if resource is not None else None


def identity(state, key):
    return state['resources'][key]['id']


def remember(state, key, kind, output, name=None):
    match = re.search(r'(?:VM |Template )?ID:\s*(\d+)', output)
    if match is None:
        raise RuntimeError('Cannot read the allocated resource ID: ' + output.strip())
    state['resources'][key] = dict(kind=kind, id=match.group(1), name=name or NAMES[key])
    save(state)  # Save every allocation before another action can fail.
    return match.group(1)


def ensure(state, key, kind, *args, input=None, file_input=False):
    if existing(state, key) is not None:
        return identity(state, key)
    progress('Creating ' + NAMES[key])
    execute = one_file if file_input else one
    return remember(state, key, kind, execute(*args, input=input, timeout=300))


def wait_for(description, predicate, timeout=600):
    deadline = time.monotonic() + timeout
    next_report = 0
    while not predicate():
        now = time.monotonic()
        if now >= deadline:
            raise RuntimeError('Timed out waiting for ' + description + '; inspect the retained lab.')
        if now >= next_report:
            progress('Waiting for ' + description)
            next_report = now + 15
        time.sleep(3)


def ssh_ready(args):
    try:
        return subprocess.run(args, capture_output=True, timeout=10).returncode == 0
    except subprocess.TimeoutExpired:
        return False


def set_value(template, path, value):
    node = template.find(path)
    if node is None:
        parent = template
        for name in path.split('/'):
            child = parent.find(name)
            if child is None:
                child = ET.SubElement(parent, name)
            parent = child
        node = parent
    node.text = str(value)


def configure_template(state, key, user_inputs=None, metadata=False):
    template = info('templates', identity(state, key)).find('TEMPLATE')
    for tag in ('NIC', 'CONTEXT', 'USER_INPUTS', 'USER_INPUTS_METADATA', 'SCHED_ACTION',
                'SCHED_REQUIREMENTS', 'SCHED_DS_REQUIREMENTS', 'VROUTER', 'BACKUP_CONFIG'):
        for node in template.findall(tag):
            template.remove(node)
    for tag, value in [('CPU', CPU), ('VCPU', '1'), ('MEMORY', MEMORY)]:
        set_value(template, tag, value)
    nic = ET.SubElement(template, 'NIC')
    for tag, value in [('NETWORK_ID', state['source_network']), ('SECURITY_GROUPS', identity(state, 'security_group')),
                       ('SSH', 'YES'), ('MODEL', 'virtio')]:
        ET.SubElement(nic, tag).text = value
    context = ET.SubElement(template, 'CONTEXT')
    # Password login is used by Guacamole. Install only the public key through
    # the startup script so SSH_PUBLIC_KEY does not select Guacamole's key mode.
    public_key = Path('/var/lib/one/.ssh/id_rsa.pub').read_text().strip()
    startup = ('#!/bin/sh\nmkdir -p /root/.ssh\nchmod 700 /root/.ssh\n'
        'printf "%s\\n" ' + shlex.quote(public_key) + ' >> /root/.ssh/authorized_keys\n'
        'chmod 600 /root/.ssh/authorized_keys\n'
        'printf "%s\\n" ' + shlex.quote('root:' + LAB_PASSWORD) + ' | chpasswd\n'
        "sed -i '/^PasswordAuthentication /d; /^PermitRootLogin /d' /etc/ssh/sshd_config\n"
        "printf '%s\\n' 'PasswordAuthentication yes' 'PermitRootLogin yes' "
        "'HostkeyAlgorithms +ssh-rsa' 'PubkeyAcceptedAlgorithms +ssh-rsa' >> /etc/ssh/sshd_config\n"
        'rc-service sshd restart || systemctl restart sshd || service ssh restart\n')
    for tag, value in [('NETWORK', 'YES'), ('USERNAME', 'root'), ('PASSWORD', LAB_PASSWORD),
                       ('START_SCRIPT_BASE64', base64.b64encode(startup.encode()).decode())]:
        ET.SubElement(context, tag).text = value
    backup = ET.SubElement(template, 'BACKUP_CONFIG')
    for tag, value in [('FS_FREEZE', 'NONE'), ('KEEP_LAST', '3'), ('MODE', 'FULL')]:
        ET.SubElement(backup, tag).text = value
    if user_inputs:
        node = ET.SubElement(template, 'USER_INPUTS')
        for tag, value in user_inputs.items():
            ET.SubElement(node, tag).text = value
    if metadata:
        for entry in INPUT_METADATA:
            node = ET.SubElement(template, 'USER_INPUTS_METADATA')
            for tag, value in entry.items():
                ET.SubElement(node, tag).text = value
    one('onetemplate', 'update', identity(state, key), input=ET.tostring(template, encoding='unicode'))


def configure_charters(state):
    # Preserve exact original contents and ownership for teardown. These leases
    # only populate the unsubmitted Charter dialog; no timed action is added.
    updates = {
        '/etc/one/fireedge/sunstone/sunstone-server.conf': [
            dict(path=['leases'], value=dict(terminate=dict(edit=False, execute_after_weeks=3),
                                            poweroff=dict(edit=True, execute_after_minutes=5)))],
        '/etc/one/fireedge/sunstone/views/admin/vm-tab.yaml': [
            dict(path=['info-tabs', 'sched_actions', 'enabled'], value=True),
            dict(path=['info-tabs', 'sched_actions', 'actions', 'charter_create'], value=True)]}
    ruby = '''path = ARGV[0]; data = YAML.load_file(path, aliases: true); changed = false
JSON.parse(STDIN.read).each do |edit|
  keys = edit['path']; node = data
  keys[0...-1].each { |key| node[key] ||= {}; node = node[key] }
  changed ||= node[keys[-1]] != edit['value']; node[keys[-1]] = edit['value']
end
STDOUT.write(changed ? YAML.dump(data) : File.read(path))'''
    changed = False
    for filename, edits in updates.items():
        path = Path(filename)
        content = path.read_text()
        modified = subprocess.check_output(['ruby', '-ryaml', '-rjson', '-e', ruby, filename],
                                           input=json.dumps(edits), text=True)
        if modified == content:
            continue
        stat = path.stat()
        state.setdefault('config_files', {}).setdefault(filename,
            dict(content=content, uid=stat.st_uid, gid=stat.st_gid, mode=stat.st_mode & 0o777))
        state['config_files'][filename]['applied_sha256'] = hashlib.sha256(modified.encode()).hexdigest()
        save(state)
        path.write_text(modified)  # Existing file permissions and ownership stay intact.
        changed = True
    if changed:
        subprocess.run(['systemctl', 'restart', 'opennebula-fireedge'], check=True, timeout=90)


def prepare_encrypted_image(state):
    if existing(state, 'encrypted_image') is not None:
        return
    state.setdefault('luks_uuid', str(uuid.uuid4()))
    filename = '/var/tmp/operations-encrypted-' + state['luks_uuid'] + '.luks'
    state['encrypted_source'] = filename
    save(state)
    # This is a real, small LUKS data disk and a matching libvirt secret. It is
    # never used as the Alpine boot image. The passphrase is disposable lab data.
    secret = ET.Element('secret', ephemeral='no', private='yes')
    ET.SubElement(secret, 'uuid').text = state['luks_uuid']
    ET.SubElement(ET.SubElement(secret, 'usage', type='volume'), 'volume').text = filename
    one_file('virsh', '-c', 'qemu:///system', 'secret-define',
             input=ET.tostring(secret, encoding='unicode'))
    one('virsh', '-c', 'qemu:///system', 'secret-set-value', '--secret', state['luks_uuid'],
        '--base64', base64.b64encode(LAB_PASSWORD.encode()).decode())
    if not Path(filename).exists():
        subprocess.run(['qemu-img', 'create', '-f', 'luks', '--object',
                        'secret,id=lab-key,data=' + LAB_PASSWORD,
                        '-o', 'key-secret=lab-key,iter-time=10', filename, '16M'],
                       check=True, capture_output=True, timeout=90)
    account = pwd.getpwnam('oneadmin')
    os.chown(filename, account.pw_uid, account.pw_gid)
    ensure(state, 'encrypted_image', 'images', 'oneimage', 'create', '--datastore', state['image_datastore'],
           input=f'NAME={json.dumps(NAMES["encrypted_image"])}\nTYPE="DATABLOCK"\n'
           f'PATH={json.dumps(filename)}\nDRIVER="raw"\nLUKS_SECRET="{state["luks_uuid"]}"\n')
    wait_for('encrypted image READY', lambda: info('images', identity(state, 'encrypted_image')).findtext('STATE') == '1')


def capture_backup_images(state, vm):
    for node in vm.findall('BACKUPS/BACKUP_IDS/ID'):
        image = info('images', node.text)
        if image.findtext('DATASTORE_ID') == identity(state, 'backup_datastore'):
            key = 'backup_image_' + node.text
            record = dict(kind='images', id=node.text, name=image.findtext('NAME'))
            require_owned(record, image)
            state['resources'][key] = record
            save(state)


def backup(state):
    vm = require_owned(state['resources']['vm'], info('vms', identity(state, 'vm')))
    capture_backup_images(state, vm)
    def ready_images():
        records = [record for key, record in state['resources'].items() if key.startswith('backup_image_')]
        states = [require_owned(record, info('images', record['id'])).findtext('STATE') for record in records]
        if '5' in states:
            raise RuntimeError('The backup image is in ERROR; inspect the retained lab.')
        return bool(records) and all(value == '1' for value in states)
    if vm.findtext('LCM_STATE') == '3' and ready_images():
        return
    if not any(key.startswith('backup_image_') for key in state['resources']):
        # A local rsync backup uses the real KVM host and its existing oneadmin SSH.
        one('ssh', '-oBatchMode=yes', '-oStrictHostKeyChecking=accept-new', 'localhost', 'true')
        progress('Creating a real full backup of ' + NAMES['vm'])
        one('onevm', 'backup', identity(state, 'vm'), '--datastore', identity(state, 'backup_datastore'))
    else:
        progress('Waiting for the recorded full backup')
    def finished():
        current = info('vms', identity(state, 'vm'))
        capture_backup_images(state, current)
        return (current.findtext('STATE') == '3' and current.findtext('LCM_STATE') == '3' and
                ready_images())
    wait_for('full backup to finish and VM to return to RUNNING', finished, timeout=900)


def prepare():
    previous = json.loads(MARKER.read_text()) if MARKER.exists() else {}
    state = previous if previous.get('lab_id') == socket.gethostname() else dict(
        lab_id=socket.gethostname(), resources={})
    save(state)
    templates = pool('templates')
    source = min((row for row in templates if row.findtext('NAME', '').casefold().startswith(SOURCE_TEMPLATE.casefold())),
                 key=lambda row: int(row.findtext('ID')), default=None)
    if source is None:
        raise RuntimeError('Missing preinstalled Alpine template; no appliance download is attempted.')
    networks = pool('networks')
    source_network = next((row for row in networks if row.findtext('NAME') == 'vnet'), None)
    if source_network is None:
        raise RuntimeError('Expected the preinstalled management vnet for the VM and SSH console.')
    state['source_network'] = source_network.findtext('ID')
    bridge = source_network.findtext('TEMPLATE/BRIDGE') or source_network.findtext('BRIDGE')
    if not bridge:
        raise RuntimeError('The preinstalled vnet has not reported its bridge.')
    state['bridge'] = bridge
    image_store = next((row for row in pool('datastores') if row.findtext('TYPE') == '0'), None)
    if image_store is None:
        raise RuntimeError('Expected a preinstalled Image Datastore.')
    state['image_datastore'] = image_store.findtext('ID')
    save(state)
    configure_charters(state)

    # 1. Real security groups and the independent private-network examples.
    for key, port in [('security_group', '22,80,443'), ('extra_security_group', '9100')]:
        ensure(state, key, 'security_groups', 'onesecgroup', 'create', file_input=True, input=
            f'NAME={json.dumps(NAMES[key])}\nRULE=[PROTOCOL="TCP",RULE_TYPE="INBOUND",RANGE="{port}"]\n'
            'RULE=[PROTOCOL="ALL",RULE_TYPE="OUTBOUND"]\n')
    network_body = (f'VN_MAD="bridge"\nBRIDGE={json.dumps(bridge)}\n'
                    'AR=[TYPE="IP4",IP="192.168.50.10",SIZE=32]\n')
    ensure(state, 'network', 'networks', 'onevnet', 'create', input=
           f'NAME={json.dumps(NAMES["network"])}\n' + network_body)
    ensure(state, 'network_template', 'network_templates', 'onevntemplate', 'create', input=
           f'NAME={json.dumps(NAMES["network_template"])}\n' + network_body)

    # 2. Template clones share the preinstalled read-only source disk. No
    # recursive clone or Marketplace import is needed for these form examples.
    for key, inputs, metadata in [('template', None, False), ('flat', FLAT_INPUTS, False),
                                 ('grouped', GROUPED_INPUTS, False), ('metadata', GROUPED_INPUTS, True)]:
        ensure(state, key, 'templates', 'onetemplate', 'clone', source.findtext('ID'), NAMES[key])
        configure_template(state, key, inputs, metadata)

    # 3. Instantiate the one real workload VM here. Add further launch calls
    # here when extending the examples; the other templates stay uninstantiated.
    ensure(state, 'vm', 'vms', 'onetemplate', 'instantiate', identity(state, 'template'), '--name', NAMES['vm'])
    wait_for(NAMES['vm'] + ' RUNNING', lambda: info('vms', identity(state, 'vm')).findtext('LCM_STATE') == '3')
    vm = info('vms', identity(state, 'vm'))
    state['vm_address'] = vm.findtext('TEMPLATE/NIC/IP')
    save(state)
    ssh_args = ['ssh', '-i', '/var/lib/one/.ssh/id_rsa', '-oBatchMode=yes', '-oConnectTimeout=5',
                '-oStrictHostKeyChecking=accept-new', '-oUserKnownHostsFile=/root/screenshot-lab/guest_known_hosts',
                'root@' + str(state['vm_address']), 'true']
    wait_for('Alpine contextualization and SSH', lambda: ssh_ready(ssh_args), timeout=300)

    # 4. A native router object with a NIC, without appliance VMs. The separate
    # diskless form template is never instantiated as a routing appliance.
    ensure(state, 'router_template', 'templates', 'onetemplate', 'create', input=
           f'NAME={json.dumps(NAMES["router_template"])}\nVROUTER="YES"\nCPU="0.5"\nMEMORY="256"\n')
    ensure(state, 'router', 'routers', 'onevrouter', 'create', input=
           f'NAME={json.dumps(NAMES["router"])}\nNIC=[NETWORK_ID="{identity(state, "network")}"]\n')
    prepare_encrypted_image(state)

    # 5. Real local rsync backup datastore and one completed backup, reused by
    # later pages. The screenshot dialogs themselves remain unsubmitted.
    ensure(state, 'backup_datastore', 'datastores', 'onedatastore', 'create', input=
           f'NAME={json.dumps(NAMES["backup_datastore"])}\nTYPE="BACKUP_DS"\nDS_MAD="rsync"\n'
           'TM_MAD="-"\nRSYNC_HOST="localhost"\nRSYNC_USER="oneadmin"\n')
    backup_path = Path('/var/lib/one/datastores') / identity(state, 'backup_datastore')
    backup_path.mkdir(exist_ok=True)
    account = pwd.getpwnam('oneadmin')
    os.chown(backup_path, account.pw_uid, account.pw_gid)
    backup(state)
    publish(state)
    progress('Ready: templates, running VM, network resources, encrypted image and full backup')


def publish(state):
    values = {}
    for key, record in state['resources'].items():
        values['LAB_' + key.upper() + '_ID'] = record['id']
        values['LAB_' + key.upper() + '_NAME'] = record['name']
    values.update(LAB_VM_ADDRESS=state['vm_address'], LAB_BRIDGE=state['bridge'], LAB_LUKS_UUID=state['luks_uuid'])
    VARIABLES.write_text(json.dumps(values) + '\n')
    VARIABLES.chmod(0o600)


def libvirt_secret_ids():
    # secret-list prints UUIDs in the first table column; unlike some other
    # virsh list commands, it has no --uuid option. Never query secret values.
    output = one('virsh', '-c', 'qemu:///system', 'secret-list')
    identities = set()
    for line in output.splitlines():
        fields = line.split()
        if not fields:
            continue
        try:
            identities.add(str(uuid.UUID(fields[0])))
        except ValueError:
            continue
    return identities


def cleanup():
    if not MARKER.exists():
        return
    state = load()
    pending = {}
    # Preflight every identity before terminating/deleting any resource.
    for key, record in state['resources'].items():
        resource = existing(state, key)
        if resource is not None:
            if record['kind'] == 'routers' and resource.findall('VMS/ID'):
                raise RuntimeError('The example router has appliance VMs attached; leaving it for inspection.')
            pending[key] = record
    for filename, original in state.get('config_files', {}).items():
        current = hashlib.sha256(Path(filename).read_bytes()).hexdigest()
        if current not in (original['applied_sha256'], hashlib.sha256(original['content'].encode()).hexdigest()):
            raise RuntimeError('Sunstone configuration changed outside this workflow; leaving it untouched.')
    if state.get('encrypted_source'):
        expected = '/var/tmp/operations-encrypted-' + state['luks_uuid'] + '.luks'
        if state['encrypted_source'] != expected:
            raise RuntimeError('Encrypted source path changed; leaving it untouched.')
    secrets = libvirt_secret_ids() if state.get('luks_uuid') else set()
    if state.get('luks_uuid') in secrets:
        secret = ET.fromstring(one('virsh', '-c', 'qemu:///system', 'secret-dumpxml', state['luks_uuid']))
        if (secret.findtext('uuid') != state['luks_uuid'] or
                secret.findtext('usage/volume') != state.get('encrypted_source')):
            raise RuntimeError('The recorded libvirt secret changed; leaving it untouched.')
    for kind in ('vms', 'routers', 'templates', 'images', 'network_templates', 'networks', 'security_groups', 'datastores'):
        for key, record in pending.items():
            if record['kind'] != kind:
                continue
            if kind == 'vms':
                one('onevm', 'terminate', '--hard', record['id'])
                wait_for('VM termination', lambda: info('vms', record['id']).findtext('STATE') == '6')
            elif kind == 'images':
                if existing(state, key) is None:
                    continue
                one('oneimage', 'delete', record['id'])
                wait_for('image ' + record['id'] + ' removal',
                         lambda identity=record['id']: all(row.findtext('ID') != identity for row in pool('images')),
                         timeout=300)
            else:
                one(COMMANDS[kind][0], 'delete', record['id'])
    if state.get('luks_uuid') in secrets:
        one('virsh', '-c', 'qemu:///system', 'secret-undefine', state['luks_uuid'])
    if state.get('encrypted_source'):
        Path(expected).unlink(missing_ok=True)
    for filename, original in state.get('config_files', {}).items():
        path = Path(filename)
        path.write_text(original['content'])
        os.chown(path, original['uid'], original['gid'])
        path.chmod(original['mode'])
    if state.get('config_files'):
        subprocess.run(['systemctl', 'restart', 'opennebula-fireedge'], check=True, timeout=90)
    MARKER.unlink()
    VARIABLES.unlink(missing_ok=True)
    progress('Removed recorded resources and restored Sunstone charter settings')


if __name__ == '__main__':
    {'prepare': prepare, 'cleanup': cleanup}[sys.argv[1]]()
PY
python3 -u /root/screenshot-lab/vm-operations.py prepare
