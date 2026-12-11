---
title: "Known Issues"
date: "2025-10-06"
description:
categories:
pageintoc: "248"
tags:
weight: "6"
---

<a id="known-issues"></a>

<!--# Known Issues -->

This page highlights selected known issues affecting OpenNebula 7.6. See [open issues tracked for OpenNebula 7.6](https://github.com/OpenNebula/one/issues?q=is%3Aopen%20is%3Aissue%20milestone%3A%22Release%207.6%22) for their current status.

This page will be updated with relevant information about bugs affecting OpenNebula, as well as possible workarounds until a patch is officially published.

## Configuration Upgrades

Installing an optional OpenNebula package after the package upgrade but before `onecfg upgrade` can cause its configuration files to be removed during configuration migration. Complete `onecfg upgrade` before installing additional optional packages. See [issue #8262](https://github.com/OpenNebula/one/issues/8262).

## Host Maintenance

The `onehost forceupdate` command can re-enable a disabled Host. Avoid using it on Hosts that must remain disabled for maintenance. See [issue #8357](https://github.com/OpenNebula/one/issues/8357).

## Image Locks

When the last VM using a non-persistent Image terminates, the Image can lose its manually applied USE lock as it returns to `READY`. This can permit new instantiations before an administrator explicitly unlocks it. See [issue #8371](https://github.com/OpenNebula/one/issues/8371).

## LVM Datastores

### Leftover Backup Snapshots Can Cause Data Loss During Migration (Fixed 7.4.2)

LVM VMs created before OpenNebula 7.4.2 can retain [snapshot overlays after a backup operation](https://github.com/OpenNebula/one/issues/8226), particularly after an interactive backup. Migrating an affected VM while its thin pool is active on the destination Host can load stale thin-pool metadata and cause guest data loss.

Before migrating one of these VMs, verify that its LVM thin pools are inactive on the destination Host. VMs created with OpenNebula 7.4.2 or later are not affected. After upgrading to 7.4.2, running a new backup of an older VM also removes the leftover snapshots on the source Host and prevents this issue.

### Image Imports Use `/var/tmp`

The LVM Image Datastore driver [ignores `STAGING_DIR`](https://github.com/OpenNebula/one/issues/8114) during image imports and writes the temporary image to `/var/tmp/one_img<ID>.<random>`. When `BRIDGE_LIST` is configured, this path is on the selected bridge Host. Otherwise, it is on the Front-end Host. This affects both RAW and QCOW2 image imports.

Before importing an image, ensure that `/var/tmp` on the applicable Host has enough free space for the complete image. A failed or interrupted download can leave a partial `one_img...` file in `/var/tmp`. After confirming that no image import is using it, remove the stale file to recover the occupied space.

## Ceph Datastores

Failed Ceph image imports can leave downloaded images and conversion files in `STAGING_DIR` on the bridge Host. Check this directory after failed imports and remove only files confirmed to belong to inactive operations. See [issue #8187](https://github.com/OpenNebula/one/issues/8187).

## NetApp Datastores

Listing multiple aggregates in `NETAPP_AGGREGATES` can create a FlexGroup volume and cause LUN creation or image imports to fail. Configure a single aggregate per datastore. See [issue #8239](https://github.com/OpenNebula/one/issues/8239).

## Veeam Backups

### Memory Exhaustion During Worker Deployment and Restores

Large uploads during Veeam worker deployment or interactive restores can exhaust Front-end memory. The OneBEX writer buffers an entire DATA frame before writing it. An OOM kill of the writer can also stop the OpenNebula service. See [issue #8334](https://github.com/OpenNebula/one/issues/8334).

### Backing Devices Larger Than the Configured Disk Size

Veeam backups can fail with `Received an area which goes beyond disk size` when the backing device is larger than the disk's configured `SIZE`. Restore size rounding can also omit trailing data for disks whose size is not a whole number of MiB. See [issue #8333](https://github.com/OpenNebula/one/issues/8333).

### RAW Disks on Third-Party Storage Drivers

The oVirt API can reject RAW-disk backups on third-party storage drivers even when their `TM_MAD_CONF` enables interactive backups. It also uses fixed driver checks when determining incremental-backup availability. See [issue #8332](https://github.com/OpenNebula/one/issues/8332).

### Leader Changes During Image Transfers

When active-transfer state is stored locally, a Front-end HA leader change during an image transfer can prevent the backup from finalizing. See [issue #8342](https://github.com/OpenNebula/one/issues/8342).

### Temporary Files After Failed Restores

Failed interactive restores can leave temporary `onebex-*.img` files on the Front-end. After confirming that no active restore uses them, remove files left by failed transfers to recover space. See [issue #8322](https://github.com/OpenNebula/one/issues/8322).

## Monitoring

Long-term forecasting can block regular KVM Host monitoring for extended periods while VM monitoring continues. To prevent further long-term runs, set `host.forecast_far.enabled` to `false` in `/var/lib/one/remotes/etc/im/kvm-probes.d/forecast.conf` and synchronize the probes with `onehost sync --force`. See [issue #8257](https://github.com/OpenNebula/one/issues/8257).

## OneSwap

Conversions using `--network` can fail with `undefined method '[]' for nil` when preserving guest IP addresses, after Images and Address Ranges have already been created. Use `--skip-ip` to bypass IP preservation and configure the required addresses separately. Inspect resources created by a failed conversion before retrying it. See [issue #8237](https://github.com/OpenNebula/one/issues/8237).

## Sunstone

### OneForm User Inputs Form Malfunction

When provisioning a Cluster with OneForm through Sunstone, fields in the **User Inputs** step cannot be entered normally because a user interface bug causes the form content to be re-rendered after each change.

As a workaround, enter the values into a notepad or code editor then copy and paste each complete value into each field in a single operation.
