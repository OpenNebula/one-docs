set -eu
install -d -m 700 /root/screenshot-lab
umask 077
cat > /root/screenshot-lab/gui-views-workflow.py <<'PY'
"""Guest-only fixtures for the GUI views screenshot group."""
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET

MARKER = Path('/root/screenshot-lab/gui-views-workflow.json')
# Edit the visible names here; update matching recipe logins/selectors too.
NAMES = {
    'group': 'devops',
    'admin': 'group-admin',
    'cloud': 'cloud-user',
    'network': 'network',
    'template': 'Alpine 3.24',
    'cloud_vm': 'Test VM',
    'member_vm': 'member-vm',
    'private_template': 'team-template',
    'router_template': 'router',
    'saved_template': 'saved-template',
    'service_template': 'service-template',
    'service': 'service',
}
PASSWORD = 'lab-only'
USER_QUOTA = 'VM=[VMS=8,CPU=8,MEMORY=4096,SYSTEM_DISK_SIZE=20480]'
MARKETPLACE_IMAGE_TIMEOUT = 1800  # Seconds; large downloads can take several minutes.
COMMANDS = {'groups': ('onegroup', 'GROUP'), 'users': ('oneuser', 'USER'),
            'templates': ('onetemplate', 'VMTEMPLATE'), 'images': ('oneimage', 'IMAGE'),
            'networks': ('onevnet', 'VNET'), 'vms': ('onevm', 'VM')}


def prepare():
    # Each attempt starts a new record. Restart or manually clean the disposable
    # lab when necessary; old markers and resource names do not block setup.
    state = dict(version=1, workflow_id=os.environ['SUNSTONE_WORKFLOW_ID'],
                 resources={kind: {} for kind in COMMANDS}, acls={},
                 service=None, service_template=None)
    MARKER.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    save(state)

    # 1. Accounts and network used by the templates and VMs below.
    progress('Creating fixture accounts')
    prepare_accounts(state)
    progress('Creating the fixture network')
    prepare_network(state)

    # 2. VM templates. Clone the preinstalled Alpine template and its disk.
    alpine = clone_template(state, source=source_template('Alpine'),
                            name=NAMES['template'], cpu=0.5, memory=256)
    state['template'] = alpine
    save(state)

    # Import additional VM appliances from the Marketplace here. Use the app's
    # exact name or ID from `onemarketapp list`; choose its CPU/RAM requirements.
    # ubuntu = import_template(state, app='Ubuntu 24.04', name='Ubuntu',
    #                           datastore='default', cpu=1, memory=512)

    # 3. Launch VMs. Each call instantiates one VM; add more calls here.
    # The cloud recipe uses this VM for poweroff and save-template checkpoints.
    state['cloud_vm'] = launch_vm(state, template=alpine, name=NAMES['cloud_vm'],
                                  owner=state['cloud'])
    save(state)
    state['member_vm'] = launch_vm(state, template=alpine, name='Database VM',
                                   owner=state['admin'])
    save(state)
    state['member_vm_1'] = launch_vm(state, template=alpine, name='Web server', owner=state['cloud'])
    save(state)
    state['member_vm_2'] = launch_vm(state, template=alpine, name='Worker', owner=state['admin'])
    save(state)

    # 4. Templates for the sharing/router dialogs, and a running OneFlow service.
    progress('Creating templates for the sharing and router examples')
    prepare_example_templates(state)
    progress('Creating the OneFlow service')
    prepare_service(state)
    progress('GUI views accounts, templates, VMs, network and service are ready.')


def source_template(name):
    # Prefer an exact name, then the oldest matching preinstalled template.
    # Additional Alpine clones left by previous attempts are allowed.
    templates = pool('templates')
    matches = [t for t in templates if t.findtext('NAME', '').casefold() == name.casefold()]
    if not matches:
        matches = [t for t in templates if t.findtext('NAME', '').casefold().startswith(name.casefold())]
    if not matches:
        raise RuntimeError('Missing source VM template: ' + name)
    return min(matches, key=lambda t: int(t.findtext('ID'))).findtext('ID')


def clone_template(state, source, name, cpu=0.5, memory=256):
    """Clone a local VM template and its disks, then attach the lab network."""
    progress(f'Cloning template {source} as {name!r}')
    identity = create(state, 'templates', 'onetemplate', 'clone', source, name, '--recursive')
    template_images(state, identity)
    configure_template(state, identity, cpu, memory)
    return identity


def import_template(state, app, name, datastore='default', cpu=0.5, memory=256,
                    image_timeout=MARKETPLACE_IMAGE_TIMEOUT):
    """Import one Marketplace VM appliance and track its disks for cleanup."""
    progress(f'Importing Marketplace app {app!r} as {name!r} into {datastore}')
    output = one('onemarketapp', 'export', app, name, '--datastore', datastore, timeout=900)
    # Export prints sections such as IMAGE / ID: 10 and VMTEMPLATE / ID: 11.
    sections = {}
    section = None
    for line in output.splitlines():
        if line.strip() in ('IMAGE', 'VMTEMPLATE'):
            section = line.strip()
        elif re.fullmatch(r'\s*ID:\s*\d+\s*', line) and section:
            sections.setdefault(section, []).append(allocated(line))
        else:
            section = None
    for kind, section in (('images', 'IMAGE'), ('templates', 'VMTEMPLATE')):
        for identity in sections.get(section, []):
            record(state, kind, identity)
            update(kind, identity, 'SCREENSHOT_WORKFLOW_ID="' + state['workflow_id'] + '"')
            ownership(kind, identity, state['admin'], state['group'])
    templates = sections.get('VMTEMPLATE', [])
    if len(templates) != 1:
        raise RuntimeError('Expected one imported VM template; inspect the Marketplace export and lab.')
    identity = templates[0]
    template_images(state, identity, timeout=image_timeout)
    configure_template(state, identity, cpu, memory)
    return identity


def launch_vm(state, template, name, owner):
    """Instantiate one VM, assign its owner and wait for RUNNING."""
    progress('Launching VM ' + name)
    identity = create(state, 'vms', 'onetemplate', 'instantiate', template, '--name', name)
    one('onevm', 'chown', identity, owner, state['group'])
    wait_for(name + ' RUNNING', lambda: info('vms', identity).findtext('LCM_STATE') == '3')
    return identity


# Guest CLI and cleanup helpers. The editable setup is in prepare() above.
def progress(message):
    print('[GUI views] ' + message, flush=True)


def one(*args, input=None, timeout=90):
    # Log only the command and action: oneuser create includes the password.
    action = ' '.join(map(str, args[:2]))
    if len(args) > 1 and args[1] not in ('list', 'show'):
        progress('Running ' + action)
    try:
        result = subprocess.run(['su', '-', 'oneadmin', '-c', shlex.join(map(str, args))],
                                input=input, text=True, capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f'{action} timed out after {timeout}s') from exc
    if result.returncode:
        # Do not include arguments: oneuser create carries the disposable password.
        raise RuntimeError(str(args[0]) + ' failed: ' + result.stderr.strip())
    return result.stdout


def pool(kind):
    command, tag = COMMANDS[kind]
    return ET.fromstring(one(command, 'list', '-x')).findall(tag)


def info(kind, identity):
    return ET.fromstring(one(COMMANDS[kind][0], 'show', identity, '-x'))


def save(state):
    temporary = MARKER.with_suffix('.tmp')
    temporary.write_text(json.dumps(state, indent=2) + '\n')
    temporary.chmod(0o600)
    temporary.replace(MARKER)


def load():
    state = json.loads(MARKER.read_text())
    if state.get('workflow_id') != os.environ['SUNSTONE_WORKFLOW_ID']:
        raise RuntimeError('GUI views marker belongs to another invocation; leaving it untouched.')
    return state


def allocated(output):
    match = re.search(r'(?:Template )?ID:\s*(\d+)', output)
    if not match:
        raise RuntimeError('Allocation returned no resource ID; inspect the retained guest marker.')
    return match.group(1)


def record(state, kind, identity):
    current = info(kind, identity)
    expected = state['resources'][kind].get(identity)
    if expected and current.findtext('NAME') != expected:
        raise RuntimeError('Recorded resource was renamed; refusing to adopt the new identity.')
    state['resources'][kind][identity] = current.findtext('NAME')
    save(state)
    return identity


def create(state, kind, *args, input=None):
    identity = allocated(one(*args, input=input, timeout=300))
    return record(state, kind, identity)


def update(kind, identity, template):
    one(COMMANDS[kind][0], 'update', identity, '--append', input=template)


def ownership(kind, identity, uid, gid, mode='640'):
    command = COMMANDS[kind][0]
    one(command, 'chown', identity, uid, gid)
    one(command, 'chmod', identity, mode)


def wait_for(description, predicate, timeout=600):
    started = time.monotonic()
    deadline = started + timeout
    next_report = started
    while not predicate():
        now = time.monotonic()
        if now >= deadline:
            raise RuntimeError(f'Timed out after {timeout}s waiting for {description}; inspect the retained lab.')
        if now >= next_report:
            progress(f'Waiting for {description} ({int(now - started)}s / {timeout}s)')
            next_report = now + 15
        time.sleep(3)
    progress('Ready: ' + description)


def template_images(state, identity, timeout=600):
    current = info('templates', identity)
    images = set()
    for disk in current.findall('TEMPLATE/DISK'):
        image = disk.findtext('IMAGE_ID')
        if image is None:
            continue
        images.add(image)
        if image not in state['resources']['images']:
            record(state, 'images', image)
            update('images', image, 'SCREENSHOT_WORKFLOW_ID="' + state['workflow_id'] + '"')
            ownership('images', image, state['admin'], state['group'])
    # Check this template's disks. Other tracked disks may already be USED by
    # running VMs by the time the save-template checkpoint creates more images.
    for image in sorted(images, key=int):
        last_state = None

        def usable():
            nonlocal last_state
            current = info('images', image)
            status = current.findtext('STATE')
            names = {'0': 'INIT', '1': 'READY', '2': 'USED', '3': 'DISABLED',
                     '4': 'LOCKED (import or disk operation in progress)', '5': 'ERROR',
                     '6': 'CLONE', '7': 'DELETE'}
            if status != last_state:
                progress(f'Image {image} {current.findtext("NAME")!r}: {names.get(status, status)}')
                last_state = status
            if status in ('3', '5', '7'):
                error = current.findtext('TEMPLATE/ERROR') or 'Inspect the image in Sunstone or with oneimage show.'
                raise RuntimeError(f'Image {image} is {names[status]}: {error}')
            return status in ('1', '2')

        wait_for(f'image {image} ({state["resources"]["images"][image]}) to become usable', usable, timeout=timeout)


def group_acls(state):
    acls = ET.fromstring(one('oneacl', 'list', '-x')).findall('ACL')
    return {acl.findtext('ID'): ET.tostring(acl, encoding='unicode') for acl in acls
            if re.search(r'@' + state['group'] + r'\b', acl.findtext('STRING', ''))}


def flow_pool(command):
    output = one(command, 'list', '--json').strip()
    data = json.loads(output or '[]')
    if isinstance(data, dict):
        documents = data.get('DOCUMENT_POOL')
        if not isinstance(documents, dict):
            raise RuntimeError('Unexpected OneFlow pool format; refusing to guess ownership.')
        # Empty OneFlow template pools serialize as {"DOCUMENT_POOL": {}}.
        data = documents.get('DOCUMENT')
        if data is None:
            data = []
    if (not isinstance(data, list) or
            any(not isinstance(row, dict) or 'ID' not in row or
                not isinstance(row.get('NAME'), str) for row in data)):
        raise RuntimeError('Unexpected OneFlow pool format; refusing to guess ownership.')
    return data


def prepare_accounts(state):
    state['group'] = create(state, 'groups', 'onegroup', 'create', NAMES['group'])
    save(state)
    update('groups', state['group'], 'SCREENSHOT_WORKFLOW_ID="' + state['workflow_id'] + '"\n'
           'FIREEDGE=[VIEWS="cloud,user",DEFAULT_VIEW="cloud",'
           'GROUP_ADMIN_VIEWS="groupadmin,cloud,user",GROUP_ADMIN_DEFAULT_VIEW="groupadmin"]')
    # onegroup create also creates this group's default CREATE ACL. Capture its
    # exact contents so teardown can refuse an externally modified rule.
    state['acls'] = group_acls(state)
    save(state)
    for key, view in [('admin', 'groupadmin'), ('cloud', 'cloud')]:
        state[key] = create(state, 'users', 'oneuser', 'create', NAMES[key], PASSWORD,
                            '--group', state['group'])
        save(state)
        update('users', state[key], 'SCREENSHOT_WORKFLOW_ID="' + state['workflow_id'] + '"\n'
               'FIREEDGE=[SCHEME="system",DEFAULT_VIEW="' + view + '",LANG="en_US",DISABLE_ANIMATIONS="YES"]')
        # Unlike template update, the quota CLI opens an editor when its file
        # argument is omitted. Supply a real file readable by guest oneadmin.
        with tempfile.NamedTemporaryFile(mode='w', prefix='gui-views-quota-') as quota:
            quota.write(USER_QUOTA)
            quota.flush()
            os.chmod(quota.name, 0o644)
            one('oneuser', 'quota', state[key], quota.name)
    one('onegroup', 'addadmin', state['group'], state['admin'])
    # Core adds group-admin ACLs as part of addadmin. Track those as well.
    state['acls'] = group_acls(state)
    save(state)


def prepare_network(state):
    networks = [n for n in pool('networks') if n.findtext('NAME') == 'vnet']
    if len(networks) != 1:
        raise RuntimeError('Expected one bridge-backed miniONE vnet.')
    bridge = info('networks', networks[0].findtext('ID')).findtext('TEMPLATE/BRIDGE')
    if not bridge or not re.fullmatch(r'[a-zA-Z0-9_.:-]+', bridge):
        raise RuntimeError('Expected a bridge-backed miniONE vnet.')
    # The documentation subnet is isolated at L3. Reuse the existing bridge
    # without modifying its configuration or the source vnet's permissions.
    state['network'] = create(state, 'networks', 'onevnet', 'create', input=
        'NAME="' + NAMES['network'] + '"\nVN_MAD="dummy"\nBRIDGE="' + bridge + '"\n'
        'AR=[TYPE="IP4",IP="192.0.2.10",SIZE=16]\n'
        'SCREENSHOT_WORKFLOW_ID="' + state['workflow_id'] + '"')
    ownership('networks', state['network'], state['admin'], state['group'])
    save(state)


def configure_template(state, identity, cpu, memory):
    """Attach the lab network and context; set the requested VM size."""
    template = info('templates', identity).find('TEMPLATE')
    for tag in ('NIC', 'NIC_DEFAULT', 'CONTEXT', 'SCHED_REQUIREMENTS', 'SCHED_DS_REQUIREMENTS',
                'SCREENSHOT_WORKFLOW_ID'):
        for node in template.findall(tag):
            template.remove(node)
    ET.SubElement(template, 'SCREENSHOT_WORKFLOW_ID').text = state['workflow_id']
    ET.SubElement(template, 'NIC').append(ET.Element('NETWORK_ID'))
    template.find('NIC/NETWORK_ID').text = state['network']
    context = ET.SubElement(template, 'CONTEXT')
    ET.SubElement(context, 'NETWORK').text = 'YES'
    ET.SubElement(context, 'SSH_PUBLIC_KEY').text = '$USER[SSH_PUBLIC_KEY]'
    for tag, value in [('CPU', str(cpu)), ('VCPU', '1'), ('MEMORY', str(memory))]:
        node = template.find(tag)
        if node is None:
            node = ET.SubElement(template, tag)
        node.text = value
    one('onetemplate', 'update', identity, input=ET.tostring(template, encoding='unicode'))
    ownership('templates', identity, state['admin'], state['group'])


def prepare_example_templates(state):
    # Separate private template used to demonstrate sharing by the group admin.
    state['private_template'] = create(state, 'templates', 'onetemplate', 'clone', state['template'],
                                       NAMES['private_template'])
    save(state)
    ownership('templates', state['private_template'], state['admin'], state['group'], '600')
    # A VM template with VROUTER=YES is the source of the router wizard.
    state['router_template'] = create(state, 'templates', 'onetemplate', 'clone', state['template'],
                                      NAMES['router_template'])
    save(state)
    update('templates', state['router_template'], 'VROUTER="YES"')
    ownership('templates', state['router_template'], state['admin'], state['group'])


def prepare_service(state):
    body = dict(name=NAMES['service_template'], deployment='straight', ready_status_gate=False,
                description='GUI views screenshot fixture', screenshot_workflow_id=state['workflow_id'],
                roles=[dict(name='web', cardinality=1, vm_template=int(state['template']), min_vms=1, max_vms=3)])
    state['service_template'] = allocated(one('oneflow-template', 'create', input=json.dumps(body)))
    save(state)
    one('oneflow-template', 'chown', state['service_template'], state['cloud'], state['group'])
    one('oneflow-template', 'chmod', state['service_template'], '640')
    state['service'] = allocated(one('oneflow-template', 'instantiate', state['service_template'],
                                     input=json.dumps(dict(name=NAMES['service']))))
    save(state)
    one('oneflow', 'chown', state['service'], state['cloud'], state['group'])
    wait_for('OneFlow service RUNNING', lambda: service_document(state)['TEMPLATE']['BODY']['state'] == 2)
    service_nodes(state, service_document(state))


def service_document(state):
    return json.loads(one('oneflow', 'show', state['service'], '--json'))['DOCUMENT']


def service_nodes(state, document):
    body = document['TEMPLATE']['BODY']
    if (body.get('screenshot_workflow_id') != state['workflow_id'] or
            document['NAME'] != NAMES['service']):
        raise RuntimeError('OneFlow service identity changed; refusing cleanup.')
    for role in body['roles']:
        for node in role.get('nodes', []):
            identity = str(node['deploy_id'])
            record(state, 'vms', identity)
            require_owned(state, 'vms', info('vms', identity))


def checkpoint(stage):
    state = load()
    if stage == 'poweroff':
        current = info('vms', state['cloud_vm'])
        require_owned(state, 'vms', current)
        one('onevm', 'poweroff', state['cloud_vm'], '--hard')
        wait_for('cloud VM POWEROFF', lambda: info('vms', state['cloud_vm']).findtext('STATE') == '8')
    elif stage == 'save-template':
        require_owned(state, 'vms', info('vms', state['cloud_vm']))
        name = NAMES['saved_template']
        state['saved_template'] = allocated(one('onevm', 'save', state['cloud_vm'], name, timeout=600))
        record(state, 'templates', state['saved_template'])
        template_images(state, state['saved_template'])
        ownership('templates', state['saved_template'], state['cloud'], state['group'], '600')
    else:
        raise RuntimeError('Unknown GUI views checkpoint.')


def require_owned(state, kind, current):
    identity = current.findtext('ID')
    expected = state['resources'][kind].get(identity)
    if not expected or current.findtext('NAME') != expected:
        raise RuntimeError('Resource identity changed; refusing cleanup: ' + kind)
    token = current.findtext(('USER_TEMPLATE' if kind == 'vms' else 'TEMPLATE') + '/SCREENSHOT_WORKFLOW_ID')
    if token != state['workflow_id']:
        raise RuntimeError('Resource workflow marker changed; refusing cleanup: ' + kind)


def cleanup():
    if not MARKER.exists():
        return
    state = load()
    # Validate all recorded identities before the first deletion. Missing records
    # are fine on a retry; changed records must be inspected by the operator.
    current = {kind: {r.findtext('ID'): r for r in pool(kind)} for kind in COMMANDS}
    for kind, identities in state['resources'].items():
        for identity in identities:
            if identity in current[kind]:
                require_owned(state, kind, info(kind, identity))
    if state.get('group'):
        for identity, rule in group_acls(state).items():
            if state['acls'].get(identity) != rule:
                raise RuntimeError('Group ACLs changed; refusing cleanup.')
    if state['service_template']:
        doc = json.loads(one('oneflow-template', 'show', state['service_template'], '--json'))['DOCUMENT']
        if (doc['TEMPLATE']['BODY'].get('screenshot_workflow_id') != state['workflow_id'] or
                doc['NAME'] != NAMES['service_template']):
            raise RuntimeError('OneFlow template identity changed; refusing cleanup.')
    if state['service'] and any(str(r['ID']) == state['service'] for r in flow_pool('oneflow')):
        service_nodes(state, service_document(state))
        if not state.get('service_delete_requested'):
            one('oneflow', 'delete', state['service'])
            state['service_delete_requested'] = True
            save(state)
    # Terminate only VMs whose names and inherited invocation marker match.
    for identity in state['resources']['vms']:
        vm = info('vms', identity)
        if vm.findtext('STATE') != '6':
            require_owned(state, 'vms', vm)
            one('onevm', 'terminate', identity, '--hard')
        wait_for('VM DONE', lambda: info('vms', identity).findtext('STATE') == '6', timeout=300)
    if state['service']:
        wait_for('OneFlow service deletion',
                 lambda: all(str(r['ID']) != state['service'] for r in flow_pool('oneflow')), timeout=300)
        state['service'] = None
        save(state)
    if state['service_template']:
        one('oneflow-template', 'delete', state['service_template'])
        state['service_template'] = None
        save(state)
    for kind in ('templates', 'images', 'networks', 'users'):
        available = {r.findtext('ID') for r in pool(kind)}
        for identity in state['resources'][kind]:
            if identity in available:
                require_owned(state, kind, info(kind, identity))
                one(COMMANDS[kind][0], 'delete', identity)
    acls = {r.findtext('ID'): r for r in ET.fromstring(one('oneacl', 'list', '-x')).findall('ACL')}
    for identity, original in state['acls'].items():
        if identity in acls:
            if ET.tostring(acls[identity], encoding='unicode') != original:
                raise RuntimeError('Group ACL changed; refusing to delete it.')
            one('oneacl', 'delete', identity)
    for identity in state['resources']['groups']:
        if identity in {r.findtext('ID') for r in pool('groups')}:
            require_owned(state, 'groups', info('groups', identity))
            if group_acls(state):
                raise RuntimeError('Unrecorded group ACLs remain; refusing group deletion.')
            one('onegroup', 'delete', identity)
    MARKER.unlink()
    print('Removed this invocation\'s GUI views fixtures.')


if __name__ == '__main__':
    if sys.argv[1] == 'prepare':
        prepare()
    elif sys.argv[1] == 'cleanup':
        cleanup()
    else:
        checkpoint(sys.argv[1])
PY
python3 -u /root/screenshot-lab/gui-views-workflow.py prepare
