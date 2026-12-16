# Hosts and Clusters

Draft workflows for the three entries in the master inventory's Hosts and
Clusters section. Screenshot polish follows functional testing of all groups.

| Document | Manifest | Capture points | Light/dark images |
| --- | --- | ---: | ---: |
| Host Management | `hosts.json` | 2 | 4 |
| Cluster Management | `clusters.json` | 5 | 10 |
| Generic PCI Devices | `pci-passthrough.json` | 2 | 4 |

The PCI entry replaces the inventory's removed `hosts_and_clusters/pci_passthrough`
path. Its existing host-inventory capture moves here from `service-and-hosts`;
that group now covers OneSlurm only. The VM-template PCI form is also mapped.

## Lab and fixtures

`provision.json` instantiates one preinstalled OpenNebula 7.4.2 frontend from
template **176**, with 4 vCPUs and 4 GiB RAM. It uses its actual monitored KVM
host. No target VMs, additional appliances, Enterprise package token or image
downloads are needed by this group's fixtures.

`scripts/prepare-hosts-clusters.sh` contains the editable names in `NAMES` and
CPU model preferences in `EVC_PREFERENCE`. The `prepare()` function shows the
native `onecluster create`, `addhost`, `adddatastore` and `addvnet` operations.
It creates `production`, moves the monitored host into it, and shares the
host's existing image/system datastores and networks. File datastores are left
out. Native allocation IDs are saved before changing resource associations.

The private guest state is shared across the three pages. Matching recorded
IDs are reused; the script does not search for fixtures by name or reject
unrelated existing resource names. Names do not have screenshot prefixes.
No public workflow attributes are added to the documented Cluster Attributes
panel. Cleanup validates the recorded ID, name and memberships before acting.

The script publishes `LAB_HOST_ID`, `LAB_HOST_NAME`, `LAB_CLUSTER_ID`,
`LAB_CLUSTER_NAME`, `LAB_EVC_MODEL`, `LAB_PREVIEW_HOST`, `LAB_PREVIEW_CLUSTER`
and `LAB_TEMPLATE_NAME` through the private `capture_env_file`. Recipes need no
hard-coded lab IP or resource ID.

## Recipes

All three recipes pin the sidebar after login and use a 1600×900 viewport.
They follow the login, theme and logout conventions of the tested groups.

- **Hosts:** capture the real host list, then open a KVM host creation form.
  The example hostname is not submitted or registered as an additional host.
- **Clusters:** capture the OpenNebula cluster creation form, list and details.
  Edit `production`, select an EVC model reported by the host, save it through
  Sunstone and verify the resulting native `EVC_MODE` attribute before capturing
  the updated details. `qemu64` is preferred when the host reports it.
- **PCI:** inspect the host's real monitored PCI inventory, then open Advanced
  options → PCI Devices → Attach PCI device in a new VM-template form. The
  form is not submitted, and no device is assigned or detached from the host.
  A nested lab's actual PCI inventory can be empty; passthrough capability is
  not assumed or fabricated.

The final page's teardown restores the host's original cluster, removes only
the example cluster's datastore/network associations, and deletes that cluster.
The baseline host, datastores and networks themselves are preserved. The group
then destroys its disposable frontend after successful capture. Failures retain
the lab for inspection, with earlier pages' fixtures available for later pages.

## Run and review

Validate offline:

```bash
python3 tools/sunstone-screenshots/run-group.py hosts-and-clusters --version 7.4.2 labs --check
```

Run the group:

```bash
python3 tools/sunstone-screenshots/run-group.py hosts-and-clusters --version 7.4.2 labs \
  --debug --keep-open-on-failure
```

Review the timestamped run printed by the launcher:

```bash
tools/sunstone-screenshots/bin/sunstone-screenshots review --version 7.4.2 \
  --run-dir .sunstone-screenshots/labs/hosts-and-clusters-YYYYMMDD-HHMMSS --port 0
```

These recipes are prepared against the 7.4.2 UI source. Offline checks cover
image mappings, catalogue integration, configuration and fixture lifecycle.
A live run is still needed to verify selectors and the EVC save flow on the lab.
