# Networking and Storage

Five pages share one preinstalled OpenNebula 7.4.2 lab from template **176**.
Each page has its own manifest and recipe. All recipes pin the sidebar after
login, use a 1600×900 viewport, and capture light and dark variants.

| Page | Manifest | Capture points | Images |
| --- | --- | ---: | ---: |
| Virtual Networks | `virtual-networks.json` | 5 | 10 |
| Datastores | `datastores.json` | 1 | 2 |
| Local Storage | `local-storage.json` | 1 | 2 |
| Restic | `restic.json` | 1 | 2 |
| Rsync | `rsync.json` | 1 | 2 |

Local Storage's `fs_ssh.svg` and `local_ds_cache.svg` are architecture diagrams.
They are listed in `deferredScreenshots` and remain maintained as SVGs.
The original inventory section labels are preserved; all five rows point to
this shared group.

## Editable setup

`scripts/prepare-network-storage.sh` writes the small guest helper
`/root/screenshot-lab/network-storage.py`. Its top-level `NAMES` and `EXAMPLES`
define the example names, address range, and backup-form values. The native
`onevnet create` and `onevntemplate create` calls are in `prepare()`; edit
`network_attributes()` to change their templates.

The frontend is instantiated by `provision.json`, using 4 vCPUs and 4 GiB RAM.
The fixtures use the preinstalled cloud's bridge, cluster, and existing image
datastore. They create `private-network` with an IPv4 address range and
`private-network-template` for the template picker. No additional VMs or image
downloads are required.

Each allocation ID is recorded immediately. Subsequent pages and retries reuse
only the matching IDs from this lab's private guest state. Preparation does not
search for or adopt resources by name, and unrelated names or markers from an
older lab do not prevent a new run. Public resources have readable names without
screenshot prefixes or workflow attributes.

The helper publishes names and the discovered bridge through the private
`capture_env_file`, using `LAB_*` variables. Recipes do not need lab addresses
or native resource IDs edited into them.

## Capture behavior

- **Virtual Networks:** list the real networks, open the creation-source dialog,
  fill the General step, show the advanced bridge configuration, and open the
  network-template picker with the real example template selected. Creation and
  instantiation forms remain unsubmitted.
- **Datastores:** show the preinstalled cloud's actual datastore list.
- **Local Storage:** open a new Image Datastore using the local-SSH filesystem
  backend, enable the distributed-cache fields, and show their configuration.
- **Restic:** open a new Backup Datastore using Restic's SFTP configuration.
  `example-only` is an illustrative, masked form password.
- **Rsync:** open a new Backup Datastore using the Rsync backend and show its
  host/user configuration.

The backup forms use documentation example address `192.0.2.20`. They do not
submit datastores, contact a backup server, or execute backups. Existing
datastores and cache settings are not modified. Backup/restore operations belong
to the later Backups Operations workflow. The group does not load an Enterprise
token for its preinstalled provisioning or fixtures.

The final page's teardown removes only the recorded example network and network
template, after checking their IDs, names, ownership and network usage. Baseline
networks, datastores, templates and hosts are preserved. The frontend is destroyed
after every page and cleanup succeeds; failures retain the lab and logs.

## Run and review

Validate without contacting infrastructure:

```bash
python3 tools/sunstone-screenshots/run-group.py networking-and-storage --version 7.6.0 labs --check
```

Run all five pages:

```bash
python3 tools/sunstone-screenshots/run-group.py networking-and-storage --version 7.6.0 labs \
  --debug --keep-open-on-failure
```

The launcher prints the actual timestamped run directory. At the end it prints
a ready-to-copy review command, including after a capture or teardown failure.
To open a run manually:

```bash
tools/sunstone-screenshots/bin/sunstone-screenshots review --version 7.6.0 \
  --run-dir .sunstone-screenshots/labs/networking-and-storage-YYYYMMDD-HHMMSS --port 0
```

These are draft recipes prepared from the OpenNebula 7.4 UI source and the
existing group conventions. Offline checks cover document-image mappings,
catalogue integration and fixture lifecycle. Live selector verification and
visual review are still required.
