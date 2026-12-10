set -eu
if [ -e /root/screenshot-lab/cluster-provisioning-workflow.json ]; then
    python3 -u /root/screenshot-lab/cluster-provisioning.py cleanup
fi
