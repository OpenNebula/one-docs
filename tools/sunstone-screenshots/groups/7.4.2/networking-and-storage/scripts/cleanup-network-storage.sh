set -eu
if [ -e /root/screenshot-lab/network-storage-workflow.json ]; then
    python3 -u /root/screenshot-lab/network-storage.py cleanup
fi
