"""Refresh a cloned miniONE lab without installing packages or downloading images."""

import ipaddress
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys


def verify_version(expected):
    if not re.fullmatch(r'\d+\.\d+(?:\.\d+)?', expected):
        raise ValueError('opennebula_version must be MAJOR.MINOR or MAJOR.MINOR.PATCH for a preinstalled lab.')
    command = (['dpkg-query', '-W', '-f=${Version}', 'opennebula'] if shutil.which('dpkg-query')
               else ['rpm', '-q', '--qf', '%{VERSION}', 'opennebula'])
    actual = subprocess.check_output(command, text=True).strip().split(':')[-1]
    if not re.match(re.escape(expected) + r'(?:[.\-+~]|$)', actual):
        raise ValueError(f'Expected OpenNebula {expected}; the baseline contains {actual}.')
    print(f'Preinstalled OpenNebula version: {actual}', flush=True)


def proxy_config(text, address):
    ports = []
    pattern = r'(?m)^([ \t]*-[ \t]*:remote_addr:[ \t]*)[^\n]+(\n[ \t]*:remote_port:[ \t]*(2633|10780)\b)'

    def replace(match):
        ports.append(match.group(3))
        return match.group(1) + address + match.group(2)

    result = re.sub(pattern, replace, text)
    if sorted(ports) != ['10780', '2633']:
        raise ValueError('Expected miniONE API and OneKS TPROXY entries in OpenNebulaNetwork.conf.')
    return result


def hosts_config(text, hostname, address):
    aliases = {hostname, hostname.split('.')[0]}
    if 'localhost' in aliases:
        raise ValueError('The cloned lab needs a contextualized hostname other than localhost.')
    lines = []
    for line in text.splitlines():
        entry, marker, comment = line.partition('#')
        fields = entry.split()
        if len(fields) > 1 and aliases.intersection(fields[1:]):
            remaining = [name for name in fields[1:] if name not in aliases]
            if remaining:
                lines.append(fields[0] + '\t' + ' '.join(remaining) + (' #' + comment if marker else ''))
            elif marker:
                lines.append('#' + comment)
        else:
            lines.append(line)
    lines.append(address + '\t' + ' '.join(sorted(aliases)))
    return '\n'.join(lines) + '\n'


def prepare(address, expected_version, sunstone_port, root=Path('/')):
    address = str(ipaddress.ip_address(address))
    port = int(sunstone_port)
    if not 0 < port <= 65535:
        raise ValueError('Invalid sunstone_port.')
    verify_version(expected_version)
    markers = sorted((root / 'root/screenshot-lab').glob('*-workflow.json'))
    if markers:
        raise ValueError('Baseline contains screenshot workflow markers: ' + ', '.join(p.name for p in markers))
    network = root / 'var/lib/one/remotes/etc/vnm/OpenNebulaNetwork.conf'
    network_text = proxy_config(network.read_text(), address)
    hosts = root / 'etc/hosts'
    hosts_text = hosts_config(hosts.read_text(), socket.gethostname(), address)
    fireedge = root / 'etc/one/fireedge-server.conf'
    fireedge_text, count = re.subn(r'(?m)^port:[ \t]*\d+[^\n]*$', f'port: {port}', fireedge.read_text())
    if count != 1:
        raise ValueError('Expected one port setting in fireedge-server.conf.')
    network.write_text(network_text)
    hosts.write_text(hosts_text)
    fireedge.write_text(fireedge_text)
    print(f'Updated miniONE proxy addresses and hostname resolution for {address}; Sunstone port {port}.', flush=True)


if __name__ == '__main__':
    try:
        prepare(*sys.argv[1:])
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        raise SystemExit(f'Preinstalled lab preparation failed: {exc}')
