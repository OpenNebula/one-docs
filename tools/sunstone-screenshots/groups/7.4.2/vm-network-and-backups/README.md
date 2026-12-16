# VM, Network and Backup Operations

The Virtual Machines, Virtual Networks and Backups inventory sections share one
OpenNebula 7.4.2 frontend from preinstalled template **176**. The lab has 4 vCPUs
and 4 GiB RAM. Each page keeps its own manifest and recipe.

| Page | Manifest | Capture points | PNGs |
| --- | --- | ---: | ---: |
| VM Templates | `vm-templates.json` | 9 | 18 |
| VM Instances | `vm-instances.json` | 7 | 13 |
| Images | `images.json` | 2 | 4 |
| Virtual Network Templates | `network-templates.json` | 2 | 4 |
| Security Groups | `security-groups.json` | 2 | 4 |
| Virtual Routers | `virtual-routers.json` | 2 | 4 |
| Backup Operations | `backup-operations.json` | 5 | 10 |

The 29 capture points produce 57 PNGs. The SSH console has only a light image
in the current documentation; the other captures have light/dark variants.
Every recipe uses a 1600×900 viewport and pins the sidebar after login.

As requested, the three Windows/RDP capture points are deferred: NIC RDP
configuration, the RDP menu, and the RDP desktop. These account for five PNGs.
The `vm_exec_architecture.svg` diagram is also deferred from browser capture.
Each excluded asset has a reason in `vm-instances.json`.

## Editable setup and prerequisites

`scripts/prepare-vm-operations.sh` writes the guest helper
`/root/screenshot-lab/vm-operations.py`. Edit `NAMES`, `CPU`, `MEMORY` and
`SOURCE_TEMPLATE` at its top to change the examples. `FLAT_INPUTS`,
`GROUPED_INPUTS` and `INPUT_METADATA` reproduce the documentation's user-input
examples. `prepare()` contains the ordered native resource creation commands.
Step 3 contains the `onetemplate instantiate` call that launches
`application-server`; add further launch calls there when extending the group.

The preinstalled lab must contain its Alpine template and cached image, the
management network named `vnet`, a working monitored KVM host and image/system
datastores. It also needs the normal preinstalled KVM tools, including
`qemu-img`, `virsh`, rsync, SSH, Ruby and Guacamole. Setup does not import
Marketplace appliances or fetch Enterprise packages.

Template clones share the cached source disk. A single Alpine VM runs with one
vCPU and 256 MiB RAM. Its NIC uses the real management network so the frontend
can reach its SSH service. The guest startup script configures the disposable
`root` / `lab-only` login used by Guacamole and authorizes only the frontend's
public SSH key for readiness checks. No private key is copied into templates or
the repository. The SSH console recipe requires a real connected session.

The shared setup also creates:

- `web-access` and `monitoring-access` security groups. The VM's NIC uses the
  first, leaving the second available in the Attach Security Group dialog.
- A separate `private-network` and selectable network template for the network
  and router pages. The preinstalled network itself is not reconfigured.
- Three uninstantiated VM-template variants for flat, grouped and annotated
  user inputs, alongside the normal `Alpine server` template.
- A native `application-router` object attached to the example network. Its
  separate diskless template is a form fixture. No routing appliance VM is
  instantiated and no forwarding service is claimed.
- A real 16 MiB LUKS data image, a matching libvirt secret and the native image's
  `LUKS_SECRET` attribute. This data image is separate from the Alpine boot disk.
- A real `local-backups` rsync datastore on the frontend/KVM host and one full
  backup of the Alpine VM. Setup waits for both the backup image to become
  READY and the VM to return to RUNNING. Filesystem freezing is disabled for
  this lab example.

The guest's Sunstone charter configuration is temporarily set to the guide's
fixed three-week termination and editable five-minute poweroff examples. The
Charter dialog is never submitted, so those actions are not scheduled. Original
configuration contents, permissions and ownership are saved for restoration.
The preinstalled provisioning mode does not load an Enterprise token.

## Recipes and state

The VM Templates recipe opens the vTPM selector and the three user-input
variants, then captures the template list and details. It does not instantiate
the form examples or enable vTPM on the running VM.

VM Instances covers the NIC security-group menu and attach dialog, charter
menu and form, VNC graphics configuration, SSH menu and connected SSH console.
Images covers the real encrypted image's attribute and the image creation form.
The network pages cover network templates, security groups in use, and router
creation/network details. Forms remain unsubmitted throughout these pages.

Backup Operations shows the template's backup configuration, the VM's actual
backup list, its configuration dialog, a one-shot backup form, and a scheduled
backup form with the real local datastore selected. The completed backup is
created once by shared setup. Capture does not submit another backup or schedule
future actions.

Each allocation is recorded immediately in a private guest marker. Later pages
and retries reuse only this lab's matching recorded IDs. Unrelated names and
markers from other labs do not block preparation and are never adopted.
Runtime `LAB_*` variables supply names, IDs, the bridge, VM address and public
LUKS secret UUID to recipes. Resource names have no screenshot prefixes.

The final page's cleanup validates all recorded identities before acting. It
terminates the workload VM, removes the example router, templates, images,
networks, security groups and backup datastore in dependency order, then removes
the matching libvirt secret and temporary encrypted source. It restores exact
Sunstone charter configuration contents and file permissions. Preinstalled
resources are preserved. Cleanup stops if the router has acquired appliance
VMs or the saved configuration has been changed outside this workflow.
Image deletion is asynchronous, so cleanup waits for each image to disappear
before deleting its datastore. Libvirt secret IDs are read from the standard
`virsh secret-list` table; secret values are never queried.

Successful groups destroy the frontend after cleanup. Failures retain the lab
and logs; setup and cleanup support partial allocations/deletions without
adopting pre-existing fixtures by name.

## Run and review

Validate offline:

```bash
python3 tools/sunstone-screenshots/run-group.py vm-network-and-backups --version 7.4.2 labs --check
```

Run all seven pages:

```bash
python3 tools/sunstone-screenshots/run-group.py vm-network-and-backups --version 7.4.2 labs \
  --debug --keep-open-on-failure
```

The launcher prints a timestamped run directory and a ready-to-copy review
command at the end, including after capture or teardown failure. Manually:

```bash
tools/sunstone-screenshots/bin/sunstone-screenshots review --version 7.4.2 \
  --run-dir .sunstone-screenshots/labs/vm-network-and-backups-YYYYMMDD-HHMMSS --port 0
```

To debug only the backup recipe against a prepared retained lab:

```bash
python3 tools/sunstone-screenshots/run-group.py vm-network-and-backups --version 7.4.2 \
  labs/vm-network-and-backups-20261202-094220 --reuse \
  --recipe backup-operations --skip-hooks --debug --keep-open-on-failure
```

Use the same form with `--recipe vm-templates`, `--recipe vm-instances` or any
other recipe filename/stem in this group. Repeat `--recipe` to select several;
the group order is preserved. Selected runs retain the frontend. `--skip-hooks`
skips the shared native setup, theme hooks and final resource cleanup; the normal
recipe login/logout still runs. Fixtures and the browser-theme setting must
already be prepared, and manual cleanup/restoration is your responsibility.
Omit `--skip-hooks` to run the selected pages' normal guest hooks. Each selected
recipe starts at its first step.

These draft recipes follow the OpenNebula 7.4 UI source and the existing group
conventions. Offline checks cover all document-image mappings, explicit
deferrals, catalogue integration, configuration and fixture lifecycle. Live
selector, guest SSH, LUKS and full-backup verification is still required.
