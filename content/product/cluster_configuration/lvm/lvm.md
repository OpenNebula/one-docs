---
title: "LVM SAN Datastore"
linktitle: "LVM"
date: "2025-02-17"
description:
categories:
pageintoc: "72"
tags:
weight: "5"
---

With LVM SAN Datastore, both disks images and actual VM drives are stored as Logical Volumes
(LVs) in the SAN storage. This allows for fast and efficient VM instantiation, as no data needs to
be copied or moved.

Use this option for high-end Storage Area Networks (SANs) when a dedicated driver for that hardware,
such as [NetApp]({{% relref "netapp" %}}), is not available. The same LUN can be exported to all the
Hosts while Virtual Machines will be able to run directly from the SAN.

## How Should I Read This Chapter

Before performing the operations outlined in this chapter, you must configure access to the SAN following one of the setup guides in the [LVM Overview]({{% relref "overview#san-appliance-setup" %}}) section.

## Hypervisor Configuration

In this first step, you will configure hypervisors for LVM operations over the shared SAN storage.

For Hosts using shared DM Multipath devices, see [Storage-aware Host Monitoring]({{% relref "generic_guide#storage-aware-host-monitoring" %}}) for optional storage failure detection and integration with VM HA.

### Hosts LVM Configuration

Prerequisites: 
* LVM2 must be available on Hosts.
* `lvmetad` must be disabled. Set this parameter in `/etc/lvm/lvm.conf`: `use_lvmetad = 0`, and disable the `lvm2-lvmetad.service` if running.
* `oneadmin` needs to belong to the `disk` group.
* All the nodes need to have access to the same LUNs.

{{< alert title="Note" type="info" >}}
The LVM Datastore does not need CLVM configured in your cluster. The drivers refresh LVM metadata each time an image is needed on another Host.
{{< /alert >}}

In case of rebooting the virtualization Host, the volumes need to be activated to have them available for the hypervisor again. There are two possibilities:
* If the [node package]({{% relref "kvm_node_installation#kvm-node" %}}) is installed, they will be automatically activated by the `/etc/cron.d/opennebula-node` cron file.
* Otherwise, manual activation will be required. For each volume device of the Virtual Machines running on the Host before the reboot, run `lvchange -K -ay $DEVICE`. You can also run on the Host the activation script `/var/lib/one-remotes/tm/lvm/activate`, located in the remote scripts.

Virtual Machine disks are symbolic links to the block devices. However, additional VM files like checkpoints or deployment files are stored under `/var/lib/one/datastores/<id>`. To prevent filling local disks, allocate plenty of space for these files.

## Front-end Configuration

The Front-end needs to be configured as it’s described in the corresponding section of either [Everpure]({{% relref "everpure_guide#front-end-and-hosts-configuration" %}}), [NetApp]({{% relref "netapp_guide#front-end-and-host-configuration" %}}) or [Generic SAN]({{% relref "generic_guide#front-end-configuration" %}}) depending on the SAN type you have.

## OpenNebula Configuration

In this step you configure OpenNebula to interface with the SAN. For this purpose, create the two required OpenNebula datastores: Image and System. Both of them use the `lvm` transfer driver (TM_MAD).

### Create System Datastore

To create a new SAN/LVM System Datastore, set the following template parameters:

| Attribute     | Description                                                  |
|---------------|--------------------------------------------------------------|
| `NAME`        | Name of the Datastore                                        |
| `TYPE`        | `SYSTEM_DS`                                                  |
| `TM_MAD`      | `lvm`                                                        |
| `DISK_TYPE`   | `BLOCK` (used for volatile disks)                            |
| `BRIDGE_LIST` | Bridge Hosts for monitoring the System Datastore filesystem. |

For example:

```default
> cat ds_system.conf
NAME   = lvm_system
TM_MAD = lvm
TYPE   = SYSTEM_DS
DISK_TYPE = BLOCK

> onedatastore create ds_system.conf
ID: 100
```

### Create Image Datastore

To create a new LVM Image Datastore, set following template parameters:

| Attribute         | Description                                                                                                 |
| ----------------- | ----------------------------------------------------------------------------------------------------------- |
| `NAME`            | Name of Datastore                                                                                           |
| `TYPE`            | `IMAGE_DS`                                                                                                  |
| `DS_MAD`          | `lvm`                                                                                                       |
| `TM_MAD`          | `lvm`                                                                                                       |
| `DISK_TYPE`       | `BLOCK`                                                                                                     |
| `BRIDGE_LIST`     | Front-end will use hosts in the list to proxy SAN operations                                                |

The example below illustrates the creation of an LVM Image Datastore:

```default
> cat ds_image.conf
NAME = lvm_image
DS_MAD = lvm
TM_MAD = lvm
DISK_TYPE = "BLOCK"
TYPE = IMAGE_DS
SAFE_DIRS="/var/tmp /tmp"

> onedatastore create ds_image.conf
ID: 101
```

Afterwards, create an LVM VG in the shared LUN for the image datastore **with the
following name: `vg-one-<image_ds_id>`**. This step is performed once, either in one host,
or the front-end if it has access. This VG is where both images and VM disks will be located, and
OpenNebula will take care of creating and managing the LVs for each of them.

{{< alert title="Note" type="info" >}}
If the Front-end does not have direct access to the SAN, set `BRIDGE_LIST` in both the System and
Image datastores. The listed Hosts must have access to the SAN storage and the required LVM tools
installed. For example: `BRIDGE_LIST = "host1 host2"`.
{{< /alert >}}

For example, assuming `/dev/mapper/mpatha` is the LUN (iSCSI/multipath) block device:

```
# pvcreate /dev/mapper/mpatha
# vgcreate vg-one-101 /dev/mapper/mpatha
```

<a id="lvm-driver-conf"></a>

### Driver Configuration

The following attributes can be set in `/var/lib/one/remotes/etc/datastore/datastore.conf`:

* `SUPPORTED_FS`: Comma-separated list with every filesystem supported for creating formatted datablocks.
* `FS_OPTS_<FS>`: Options for creating the filesystem for formatted datablocks. Can be set for each filesystem type.
* `ONEBEX_TMP_DIR`: Front-end directory for temporary interactive restore files when the destination datastore is not available locally (default: `/var/tmp`). Set in `/var/lib/one/remotes/etc/datastore/datastore.conf`. See [Temporary Restore Files]({{% relref "product/integration_references/infrastructure_drivers_development/interactive_backup.md#temporary-restore-files" %}}) for space and permission requirements.

{{< alert title="Warning" type="warning" >}}
Before adding a new filesystem to the `SUPPORTED_FS` list, verify that the corresponding `mkfs.<fs_name>` command is available in all Hosts including the front-end and hypervisors. The system will revert to the default filesystem if an unsupported one is detected.
{{< /alert >}}

## Live Migration

When live-migrating a KVM VM with disks managed by `TM_MAD=lvm`, OpenNebula pauses the VM on the source Host before flushing its disk writes and activating its volumes on the destination Host. The VM remains paused throughout the memory transfer and resumes on the destination only after its volumes have been deactivated on the source. This prevents guest writes from being lost because of stale LVM thin-pool metadata on the destination.

{{< alert title="Note" type="info" >}}
The pause interrupts guest execution and application availability for the duration of the migration. VMs with large memory allocations or slow migration links may remain paused for longer. Plan migrations accordingly when workloads require continuous availability.
{{< /alert >}}

## System Datastore Migration

Migrating a KVM VM between LVM System Datastores moves its working directory.
Its logical volumes remain in their current volume groups.

After upgrading, check the `TM_MAD_CONF` entry for `lvm` in `oned.conf`. If
it still sets `DS_MIGRATE` or `DS_LIVE_MIGRATE` to `NO`, set both to `YES`
and restart the OpenNebula service to load the configuration.

Existing LVM System Datastores store their own copy of these settings. To
refresh them without replacing the datastore template, run the following
for each existing LVM System Datastore you intend to use for migration:

```bash
onedatastore update --append <SYSTEM_DS_ID> <<'EOF'
TM_MAD = "lvm"
EOF
onedatastore show <SYSTEM_DS_ID>
```

Check that the datastore template reports `DS_MIGRATE=YES` and
`DS_LIVE_MIGRATE=YES`.

## VM Disk Migration Between Image Datastores

Use `--image-datastore` to move a KVM VM's disks to another LVM Image
Datastore. The Host and System Datastore stay the same.

```bash
onevm migrate --image-datastore <VM_ID> <CURRENT_HOST_ID> <TARGET_IMAGE_DS_ID>
onevm migrate --live --image-datastore <VM_ID> <CURRENT_HOST_ID> <TARGET_IMAGE_DS_ID>
```

Use `--live` for a running VM when you want to keep it running. Without
`--live`, OpenNebula saves and restores the session by default. Use `--poff`
or `--poff-hard` instead to shut down the guest and reboot it. VMs that
are already powered off or suspended remain in that state.

The current Host must have access to the source and destination volume
groups. The destination must be different from every source Image Datastore.
The VM must have writable, image-backed LVM OS or DATABLOCK disks. Volatile
disks, CD-ROMs, VM or disk snapshots, multiple disks from the same image or
nonpersistent base, and persistent images used by other VMs or with active
clones are not supported. Permissions, datastore capacity, and quotas apply.

Persistent images keep their IDs. For nonpersistent disks, OpenNebula leaves
the source base in place and creates or reuses a compatible destination base
owned by the requester. A new copy appears in `oneimage list` as
`migrated-base-<ORIGINAL_IMAGE_ID>-ds<TARGET_IMAGE_DS_ID>`. OpenNebula checks
the recorded origin, not just the name. If the copy is still being prepared
by another migration, wait for that migration to finish and retry. Renaming
the copy frees the name, so a later migration may create another copy.

Cold migration copies persistent disks sparsely. For nonpersistent disks,
install `thin_delta` on the Host to copy only blocks allocated to the VM's
private disk. Without it, OpenNebula copies the entire disk. Cold migration
verifies the full contents before switching disk links.

After verifying the destination and recording the new location, OpenNebula
removes the old persistent LV or private nonpersistent LV and its thin pool
if empty. Shared image bases are not removed. Cleanup failures are logged
without failing the migration. If saving or shutting down the VM fails before
the transfer starts, OpenNebula releases its reservations so you can retry.
If the transfer or the update of the recorded disk locations fails, inspect
the VM log, disk links, and both sets of volumes before attempting recovery.
During a failed live migration some disks may already be in use at the
destination; do not delete either set of volumes without checking.

## Changing Persistency Mode

Persistent and non-persistent images use different Logical Volume layouts in the LVM SAN datastore. Changing the `PERSISTENT` attribute directly does not convert the underlying LVM layout.

To convert a persistent image to a non-persistent one:

1. Instantiate a VM using the persistent image.
2. Use the **Save As** operation on the VM disk to create a new non-persistent image in the LVM Image Datastore.
3. Once the operation completes, verify that the new image is in the `READY` state.

<a id="datastore-internals"></a>

## Datastore Internals

To benefit from LVM Thin Provisioning, both images and disks are stored on the same VG
which is the one associated to the OpenNebula **Image Datastore**. So, there is not a direct mapping
from the System Datastore to any VG; VM disks instantiated from a given image are located at the
same VG/LUN as the image they came from.

{{< image path="/images/lvm_datastore.svg" align="center" width="90%" mb="20px" border="false" >}}

Images are stored in a different format depending on whether they are persistent or not.

- Persistent images are stored as a Thin Pool called `img-one-<imgid>-pool`, containing at least
a Thin Volume called `img-one-<imgid>`. Example for image ID 162:

```default
# lvs
  LV               VG         Attr       LSize   Pool
  img-one-162      vg-one-101 Vwi---tz-k 512.00m img-one-162-pool
  img-one-162-pool vg-one-101 twi---tz-k 512.00m
```

The images are automatically activated when a VM runs them. After activation, volume looks like this from the
host. Include the `-a` flag to see also the hidden pool data/metadata LVs:

```default
# lvs -a
  LV                       VG         Attr       LSize   Pool             Data%  Meta%
  img-one-162              vg-one-101 Vwi-aotz-k 512.00m img-one-162-pool 42.41
  img-one-162-pool         vg-one-101 twi---tz-k 512.00m                  42.41  12.30
  [img-one-162-pool_tdata] vg-one-101 Twi-ao---- 512.00m
  [img-one-162-pool_tmeta] vg-one-101 ewi-ao----   4.00m
```

Note the **a**ctive state and the **o**pen device bits both in the Thin Volume and both Pool LVs.
Additionally, the output of the command displays usage statistics.

Disk snapshots made during the VM lifetyme are created within the Pool, and preserved across VM
instantiations. Here is the situation after creating a couple of snapshots and then terminating the
VM following the previous example:

```default
# lvs
  LV               VG         Attr       LSize   Pool             Origin
  img-one-162      vg-one-101 Vwi---tz-k 512.00m img-one-162-pool
  img-one-162-pool vg-one-101 twi---tz-k 512.00m
  img-one-162_s0   vg-one-101 Vwi---tz-k 512.00m img-one-162-pool img-one-162
  img-one-162_s1   vg-one-101 Vwi---tz-k 512.00m img-one-162-pool img-one-162
```

Upon image deletion, the Thin Pool and all its Thin Volumes like disks and snapshots are deleted.

- Non-persistent images are stored as a regular LV called `img-one-<imgid>`. Example for image ID
 27:

```default
# lvs
  LV               VG         Attr       LSize   Pool
  img-one-27       vg-one-101 -ri------k 512.00m
```

On activation, a **Thin Snapshot** called `vm-one-<vmid>-<diskid>` is created inside a per-VM Thin
Pool called `vm-one-<vmid>-pool`. For example, launching a VM containing the previous image as a
disk results in the following:

```default
# lvs
  LV               VG         Attr       LSize   Pool             Origin     Data%  Meta%
  img-one-27       vg-one-101 ori------k 512.00m
  vm-one-228-0     vg-one-101 Vwi-aotz-k 512.00m vm-one-228-pool  img-one-27 1.03
  vm-one-228-pool  vg-one-101 twi---tz-k 512.00m                             1.03   10.94
```

Note the **o**rigin flag now being set on the base image, as it is now used as `vm-one-228-0`'s
origin. Given that the base image is also set to **r**ead-only, the same image can be used as the
origin of several disks. The disk volume (`vm-one-228-0`) is a thinly provisioned copy-on-write
read-write volume that only stores the changed blocks from its origin.

When the disk is not needed anymore (e.g., VM terminated or disk detached) the volume is deleted as
well as its snapshots (if any).

{{< alert title="Note" type="info" >}}
This model makes over-provisioning easy, by having pools smaller than the sum of its LVs. The current version of this driver does not allow such cases to happen though, as the pool grows dynamically to be always able to fit all of its Thin LVs even if they were full.{{< /alert >}}

For more details about the inner workings of LVM Thin Provisioning, please refer to the [lvmthin(7)](https://man7.org/linux/man-pages/man7/lvmthin.7.html) man page.
