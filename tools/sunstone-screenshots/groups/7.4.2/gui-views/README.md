# GUI Views

Draft manifests for the three GUI pages in
`content/product/control_plane_configuration/graphical_user_interface`:

| Page | Recipe | Captures | Images |
| --- | --- | ---: | ---: |
| Self-service Cloud View | `recipes/cloud-view.json` | 12 | 24 |
| Group Admin View | `recipes/groupadmin-view.json` | 12 | 24 |
| Configuration | `recipes/configuration.json` | 5 | 10 |

Each capture produces light and dark variants in documentation order. The three
existing standalone console images (`sunstone-vnc.png`, `sunstone-rdp.png`, and
`sunstone-ssh.png`) are explicitly deferred in `configuration.json`. They need
desktop guests or routed SSH/RDP connectivity and credentials beyond this lab.
The VNC configuration dialog itself is covered.

The Cloud View service-instantiation image pair is also deferred. The local
Sunstone source has no `cloud/service-template-tab.yaml`, and its route permission
filter excludes the Service Templates route for this view. The manifest records
this dependency rather than switching to an administrator to make the capture.
Check the target build for a supported cloud service-instantiation path before
adding this capture. Service list and details remain covered.

## Lab and fixtures

The group uses `../getting-started/provision.json`, creating its own disposable
VM with the standard provisioning settings. It does not join the existing
example suite or change the Overview/Labels group. It requires the miniONE
Alpine template, its ready disk image, the bridge-backed `vnet`, nested KVM,
and a working OneFlow API. The recipes assume the standard
`/fireedge/sunstone/` application path. Setup starts from the preinstalled Alpine
appliance; additional Marketplace imports are configured in the setup script.

For each page, guest setup creates a dedicated group, a real group administrator,
a regular cloud user, a cloned Alpine template and disk, running VMs, a
private template for the sharing example, a router template, and a one-role
OneFlow service. The network uses the existing bridge with the documentation
subnet `192.0.2.0/24`; it does not provide guest internet or routed SSH access.
The source Alpine resources and the original `vnet` are not modified.
The group administrator sees both users' VMs; the cloud user owns their own VM
and service. Both accounts have quotas, view defaults, and system colour scheme.
Their password is a public, disposable lab fixture recorded in the recipes.

### Adjust the setup

Edit `scripts/prepare-views.sh`:

- `NAMES` at the top contains the visible names, including `cloud_vm: Test VM`.
  Update matching logins and selectors in `recipes/*.json` when renaming a fixture.
- `USER_QUOTA` sets the capacity available to each fixture account.
- `MARKETPLACE_IMAGE_TIMEOUT` sets the image download wait (30 minutes by default).
  Pass `image_timeout=...` to an import call to override it for one appliance.
- Section 2 in `prepare()` clones the preinstalled template. Add `import_template()`
  calls here for Marketplace VM appliances; a commented example shows the app,
  destination name, datastore, CPU and memory arguments. Find the exact app name
  or ID with `onemarketapp list` in the guest as oneadmin.
- Section 3 launches the VMs with individual `launch_vm()` calls. Change each
  call's template, name or owner, or copy a call to launch another VM. Every
  launched VM is recorded for cleanup, including calls without a named state key.

`state['cloud_vm']` identifies the VM used by the poweroff and save-template
checkpoints; keep this assignment when editing its launch. The default name is
`Test VM`, matching the recipes. Template lookup is case insensitive and prefers
an exact name, then the oldest matching template, so additional Alpine clones do
not make source selection ambiguous.

The cloud recipe opens VM creation forms without deploying additional
instances. Its guest checkpoints power off its VM and save its actual disks into
a new private template after the Save dialog capture. The group admin recipe
opens user creation and router instantiation without submitting, and enables
group use on its private template, then signs in as the regular cloud user to
show that template in the VM creation selector before returning to group admin.
Accounting and showback capture the real
report controls; a fresh lab may have empty reports. No historical usage or
billing records are fabricated.

The configuration recipe logs in as the lab oneadmin to show the view dropdown,
preferences, admin/user navigation, and the VM graphics configuration dialog.
The standard theme hooks restore oneadmin's complete original template after
each page, including view changes. Dedicated fixture accounts are removed.

The guest helper records created IDs and names in the private
`/root/screenshot-lab/gui-views-workflow.json` marker, with the invocation ID
in resource templates. Cleanup validates identities and markers before deleting
resources, removes the service and VMs before disks and templates, and validates
the group's CREATE and group-admin ACLs before removing them.

Setup replaces an older marker and does not check for resource-name collisions
or a previous attempt. It runs the creation commands directly; OpenNebula can
still reject duplicate account or resource names. For retries, manually clean
up leftovers or start a fresh lab from the preinstalled image. A new marker only
tracks the new attempt; older resources and original settings are not recovered
by that attempt's cleanup. Cleanup still checks recorded IDs and ownership.

Setup writes its stages, template imports and VM launches to `guest-commands.log`.
Image messages include the resource ID, name and state. `LOCKED` means an import
or disk operation is in progress; waits report elapsed time every 15 seconds.
An image entering `ERROR` stops setup immediately with its driver error. Follow
the log from another terminal while a group runs:

```bash
tail -f <run-directory>/guest-commands.log
```

## Run and review

Validate without contacting infrastructure:

```bash
python3 tools/sunstone-screenshots/run-group.py gui-views --version 7.4.2 labs --check
```

Capture in a fresh lab:

```bash
python3 tools/sunstone-screenshots/run-group.py gui-views --version 7.4.2 labs \
  --debug --keep-open-on-failure
```

The launcher prints the timestamped run directory. The VM is destroyed after
successful captures and guest cleanup, and retained after a failure. Screenshots,
logs, and QA reports remain in that directory. Review it with:

```bash
tools/sunstone-screenshots/bin/sunstone-screenshots review --version 7.4.2 \
  --run-dir .sunstone-screenshots/labs/gui-views-YYYYMMDD-HHMMSS --port 0
```

These manifests are drafts pending a complete live run and visual review. Offline
checks verify paths, capture mappings, and coverage; they cannot establish live
selector compatibility, deployment readiness, or successful guest cleanup.
