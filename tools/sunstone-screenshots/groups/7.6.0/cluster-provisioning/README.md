# Cluster Provisioning

Draft screenshot workflows for the four local Cluster Provisioning pages in the
master inventory. The six provider/cluster guides hosted in the OneForm registry
wiki remain marked `external`; this group covers repository documentation.

| Page | Manifest | Captured image references | Deferred |
| --- | --- | ---: | ---: |
| On-premises Provider | `onprem-provider.json` | 2 | 0 |
| On-premises NFS Cluster | `onprem-nfs.json` | 22 | 1 architecture SVG |
| On-premises SSH Cluster | `onprem-ssh.json` | 22 | 1 architecture SVG |
| Managing Provisions | `provision-operations.json` | 6 | 2 public-IP images |

Common NFS/SSH screenshots use `sharedFrom`. There are 17 directly captured
points, producing 34 distinct light/dark images. Navigation-only capture points
submit the SSH deployment and recover the scale operation without saving extra
images. The Add Public IPs dialog needs a provider such as AWS or i3Dnet; the
on-premises driver does not advertise `add-ip`.

## Lab

`provision.json` creates four fresh VMs in the local OpenNebula cloud:

- The preinstalled OpenNebula 7.4.2 frontend from template 176: 4 vCPUs and 8 GiB RAM.
- An NFS host, an SSH host and a recovery host from cached Ubuntu 24.04 template
  80: 2 vCPUs and 4 GiB RAM each.

Change template IDs and sizes in that file. Target roles are listed explicitly
under `support_vms`. The templates need working nested KVM, contextualized root
SSH access using the runner's configured key, and a management NIC at the
configured index. All VMs must reach each other on that network. Only the
frontend's public SSH key and nonsecret target metadata are copied to the hosts;
outer-cloud API credentials and private keys remain on the runner.

The runner records every allocated VM ID immediately in the private run's
`state.json`. Failure retains all four VMs. Successful capture and native
OneForm cleanup are followed by termination of the frontend and its recorded
targets. Manual `destroy --run-dir ...` also terminates those targets after
checking every recorded VM's identity.

Cached images avoid another appliance download. OneForm may still fetch
Terraform dependencies and node packages; NFS setup installs `nfs-kernel-server`
on the disposable frontend if needed. The group does not reinstall miniONE or
replace/synchronize the bundled on-premises driver. It adds one inventory
override to its bundled NFS template: `fstab: []` for the frontend group. The
frontend runs as oneadmin without sudo, so its mount is prepared by the lab as
root; OneDeploy's package/mount tasks run on the nodes. Ansible otherwise tries
to run `apt-mark` on the unprivileged frontend even when packages are installed.
Target preparation refreshes APT indexes before OneDeploy looks up its initial
dependencies. The setup script selects `stage2,stage3,network,fstab` so OneDeploy
mounts the NFS export on the target nodes before creating datastore symlinks.

## Credentials

This group sets `oneform_token_env` to `OPENNEBULA_EE_TOKEN` for node package
installation. The launcher loads that variable from the ignored repository
`.env`, even though the frontend itself uses preinstalled provisioning. No token
is needed by `--check`. Set the field to `null` when using a package source that
does not need an Enterprise token.

The token is sent over SSH stdin into the frontend's private OneForm
configuration. It is not put in configuration JSON, VM metadata, command-line
arguments or generated local scripts. The guest configuration uses ownership
`root:oneadmin` and mode 0640 so the daemon can read it. Keep run output below the ignored
`.sunstone-screenshots/` directory.

## Recipes and setup

All recipes use the existing login/theme conventions, a 1600×900 viewport, and
the sidebar fixed toggle once after login. Setup stages and native OneForm
states are written to `guest-commands.log`.

`scripts/prepare-clusters.sh` checks the bundled driver and prepares NFS on the
frontend. The real target addresses and management interfaces are exposed as
`LAB_NFS_HOST`, `LAB_SSH_HOST`, `LAB_RECOVERY_HOST`, their `_INTERFACE` variables,
and `LAB_ADDRESS`. No IPs need to be copied into recipes by hand.

The host autocomplete can start with an empty chip. Both recipes press Backspace
in the empty input before adding the target address. Otherwise the submitted
host list contains an empty string and fails the ownership check. That check
reports the mismatched fields or host list in `guest-commands.log`.

The NFS wizard submits a real deployment, captures its logs and waits up to two
hours for RUNNING. The host reassignment dialog uses the resulting host and
cluster and is closed without applying a change. The SSH recipe submits a
second real deployment; common screenshots reuse the earlier NFS captures.

The operations recipe opens the NFS cluster's host controls. To reproduce the
Retry screenshot, setup removes NFS export access **only for the fresh recovery
target**, then requests a native `oneprovision add-host`. The new host's mount
fails while the frontend and existing NFS host retain access. The recipe captures
the genuine failure logs, restores export access, clicks Retry and waits for
RUNNING before opening the deprovision confirmation. It does not write OneForm
states or fabricate log entries.

The final teardown validates provision IDs, names, owner and target addresses
before using native OneForm deletion. It restores NFS export access first and
does not use `--from-db`. Earlier pages retain their provisions for later pages.
Setup uses a lab-level marker to share those IDs across page invocations;
existing markers and resource names do not block a new frontend.

Edit `NAMES`, NFS paths and `DEPLOYMENT_TIMEOUT` near the top of the setup script
when adjusting fixtures. Match those changes in the recipe inputs and selectors.
The two address pools in the wizard are documentation subnets; this group
validates cluster deployment and management, not guest workload connectivity.
Both recipes leave Network Size at the driver's numeric default of 100.
Editing this field in Sunstone 7.4.2 serializes its value as a string, which
OneForm rejects with `size: must be a number`.

## Run and review

Validate offline:

```bash
python3 tools/sunstone-screenshots/run-group.py cluster-provisioning --version 7.6.0 labs --check
```

Run the group:

```bash
python3 tools/sunstone-screenshots/run-group.py cluster-provisioning --version 7.6.0 labs \
  --debug --keep-open-on-failure
```

Reuse a retained lab by passing its existing output subfolder:

```bash
python3 tools/sunstone-screenshots/run-group.py cluster-provisioning --version 7.6.0 \
  labs/cluster-provisioning-YYYYMMDD-HHMMSS --reuse --debug --keep-open-on-failure
```

Review the timestamped run printed by the launcher:

```bash
tools/sunstone-screenshots/bin/sunstone-screenshots review --version 7.6.0 \
  --run-dir .sunstone-screenshots/labs/cluster-provisioning-YYYYMMDD-HHMMSS --port 0
```

These are drafts pending a full live run and visual review against the target
build. Offline checks cover source paths, image coverage, sharing and fixture
lifecycle behavior; they do not prove live selector compatibility or deployment
readiness.
