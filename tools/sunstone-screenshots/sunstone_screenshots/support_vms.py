"""Dedicated target VMs for screenshot labs; outer-cloud credentials stay local."""
import json
from pathlib import Path
import re


def validate(cfg):
    from . import provision as lab
    targets = cfg.get('support_vms', [])
    if not isinstance(targets, list):
        raise lab.ProvisionError('support_vms must be a list.')
    roles = set()
    for target in targets:
        if not isinstance(target, dict) or set(target) - {'role', 'template_id', 'vm_resources'}:
            raise lab.ProvisionError('Each support VM needs role, template_id and optional vm_resources.')
        role = target.get('role', '')
        if not isinstance(role, str) or not re.fullmatch(r'[a-z][a-z0-9]*(?:-[a-z0-9]+)*', role) or role in roles:
            raise lab.ProvisionError('Support VM roles must be unique lowercase names separated by hyphens.')
        roles.add(role)
        if type(target.get('template_id')) is not int or target['template_id'] < 0:
            raise lab.ProvisionError('Support VM template_id must be a nonnegative integer.')
        lab.resource_template(target)
    token_env = cfg.get('oneform_token_env')
    if token_env is not None and (not isinstance(token_env, str) or
                                  not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', token_env)):
        raise lab.ProvisionError('oneform_token_env must be an environment variable name or null.')
    variables_file = cfg.get('capture_env_file')
    if variables_file is not None and (not isinstance(variables_file, str) or
            not variables_file.startswith('/root/screenshot-lab/') or '..' in Path(variables_file).parts):
        raise lab.ProvisionError('capture_env_file must be inside /root/screenshot-lab/.')


def with_config(state, target):
    return dict(target, config=state['config'])


def package_cache_setup():
    # OneDeploy installs dependencies before adding repositories. Fresh cloud
    # images can have empty APT indexes, so refresh them before that first lookup.
    return '''if command -v apt-get >/dev/null 2>&1; then
    echo 'Refreshing APT package indexes for OneDeploy.'
    apt-get -o Acquire::Retries=3 -o APT::Update::Error-Mode=any update -qq
fi
'''


def provision(one, state, run_dir):
    from . import provision as lab
    targets = state['config'].get('support_vms', [])
    if not targets:
        return
    if state.get('support_vms'):
        validate_owned(one, state)
        return
    state['phase'] = 'preparing-support-vms'
    state['support_vms'] = []
    state_path = run_dir / 'state.json'
    lab.save(state_path, state)
    # Allocate all targets before waiting so they can boot concurrently. Record
    # every ID immediately, including when a later allocation/readiness fails.
    for target in targets:
        name = state['vm_name'] + '-' + target['role']
        print('Instantiating dedicated VM: ' + target['role'], flush=True)
        extra = lab.resource_template(target)
        identity = (one.template.instantiate(target['template_id'], name, False, extra)
                    if extra else one.template.instantiate(target['template_id'], name))
        state['support_vms'].append(dict(role=target['role'], vm_id=int(identity),
                                        vm_name=name, host_key_alias=name))
        lab.save(state_path, state)
    result = lab.ssh(state, run_dir, 'cat /var/lib/one/.ssh/id_rsa.pub\n')
    if result is None or result.returncode or not result.stdout.startswith(('ssh-', 'ecdsa-')):
        raise lab.ProvisionError('Cannot read the frontend public key for dedicated hosts.')
    public_key = result.stdout.strip()
    for target in state['support_vms']:
        node = with_config(state, target)
        target['address'] = lab.wait_for(lambda: lab.running_address(one, node),
                                        state['config']['boot_timeout'], target['role'] + ' address')
        node['address'] = target['address']
        lab.save(state_path, state)
        lab.wait_for(lambda: lab.guest_ready(node, run_dir), state['config']['boot_timeout'],
                     target['role'] + ' SSH', diagnostic=lambda: node.get('ssh_error', 'No SSH diagnostic'))
        # Only the public key is installed. No outer API auth or private key is
        # copied to the frontend or its dedicated targets.
        script = lab.guest_setup(state['config']) + package_cache_setup() + "python3 - <<'TARGET_HOST'\n" + (
            'from pathlib import Path\n'
            f'key = {public_key!r}\n'
            "directory = Path('/root/.ssh')\n"
            'directory.mkdir(mode=0o700, exist_ok=True)\n'
            "path = directory / 'authorized_keys'\n"
            "keys = path.read_text().splitlines() if path.exists() else []\n"
            'if key not in keys:\n'
            "    path.write_text('\\n'.join(keys + [key]) + '\\n')\n"
            'path.chmod(0o600)\n'
        ) + 'TARGET_HOST\n'
        log_path = run_dir / (target['role'] + '-prepare.log')
        log_path.touch(mode=0o600)
        with log_path.open('a') as log:
            result = lab.ssh(node, run_dir, script, timeout=state['config']['boot_timeout'], log=log)
        if result is None or result.returncode:
            raise lab.ProvisionError('Dedicated VM preparation failed; inspect ' + str(log_path))
        result = lab.ssh(node, run_dir, 'ip -j route show default\n')
        try:
            interface = json.loads(result.stdout)[0]['dev'] if result and result.returncode == 0 else None
        except (ValueError, KeyError, IndexError, TypeError):
            interface = None
        if not isinstance(interface, str) or not re.fullmatch(r'[a-zA-Z0-9_.:-]+', interface):
            raise lab.ProvisionError('Cannot identify the management NIC of ' + target['role'])
        target['interface'] = interface
        lab.save(state_path, state)
    metadata = dict(lab_id=state['vm_name'], frontend=state['address'],
                    targets={target['role']: {key: target[key] for key in ('address', 'vm_id', 'vm_name', 'interface')}
                             for target in state['support_vms']})
    script = ('install -d -m 700 /root/screenshot-lab\numask 077\n'
              "cat > /root/screenshot-lab/cluster-targets.json <<'TARGET_METADATA'\n"
              + json.dumps(metadata) + '\nTARGET_METADATA\n')
    token_env = state['config'].get('oneform_token_env')
    if token_env:
        token = lab.enterprise_token({'minione_token_env': token_env})
        # The token travels over SSH stdin, not an argv or a saved local script.
        # Packaged configs can be root:root and world-readable. Restrict access
        # to root and the daemon's group before writing the runtime token.
        script += "python3 - <<'ONEFORM_AUTH'\n" + (
            'import json, re, shutil\nfrom pathlib import Path\n'
            f'token = {token!r}\n'
            "path = Path('/etc/one/oneform-server.conf')\n"
            'text = path.read_text()\n'
            "line = ':ee_token: ' + json.dumps(token)\n"
            "text, count = re.subn(r'(?m)^:ee_token:.*$', lambda _: line, text)\n"
            "shutil.chown(path, user='root', group='oneadmin')\n"
            'path.chmod(0o640)\n'
            "path.write_text(text if count else text.rstrip() + '\\n' + line + '\\n')\n"
        ) + 'ONEFORM_AUTH\nsystemctl restart opennebula-form\n'
    result = lab.ssh(state, run_dir, script, timeout=90)
    if result is None or result.returncode:
        raise lab.ProvisionError('Could not configure dedicated targets in the screenshot frontend.')
    state['phase'] = 'ready'
    lab.save(state_path, state)


def validate_owned(one, state):
    from . import provision as lab
    for target in state.get('support_vms', []):
        lab.owned_vm(one, target)


def destroy(one, state, state_path):
    from . import provision as lab
    for target in state.get('support_vms', []):
        if int(lab.owned_vm(one, target).STATE) != 6:
            one.vm.action('terminate-hard', target['vm_id'])
            lab.wait_for(lambda: int(lab.owned_vm(one, target).STATE) == 6, 300,
                         target['role'] + ' termination')
        target['phase'] = 'destroyed'
        lab.save(state_path, state)


def capture_variables(state):
    if not state.get('support_vms'):
        return {}
    values = dict(LAB_ADDRESS=state['address'], **{
        'LAB_' + target['role'].upper().replace('-', '_'): target['address']
        for target in state['support_vms']})
    for target in state['support_vms']:
        values['LAB_' + target['role'].upper().replace('-', '_') + '_INTERFACE'] = target['interface']
    return values


def runtime_variables(state, run_dir):
    from . import provision as lab
    path = state['config'].get('capture_env_file')
    if not path:
        return {}
    # Config validation confines this path to the private guest lab directory.
    import shlex
    result = lab.ssh(state, run_dir, 'if [ -f ' + shlex.quote(path) + ' ]; then cat '
                     + shlex.quote(path) + "; else printf '{}'; fi\n")
    try:
        values = json.loads(result.stdout) if result and result.returncode == 0 else None
    except ValueError:
        values = None
    if not isinstance(values, dict) or any(not re.fullmatch(r'LAB_[A-Z0-9_]+', key) or
            not isinstance(value, str) or '\x00' in value for key, value in values.items()):
        raise lab.ProvisionError('Guest capture variables must be a JSON object of LAB_* strings.')
    return values
