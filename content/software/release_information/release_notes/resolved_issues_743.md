---
title: "Resolved Issues in 7.4.3 (EE)"
date: "2026-11-13"
weight: 743
---

<!-- Update verision numbers X.Y.Z, date and milestone number -->

A complete list of solved issues for 7.4.3 are listed in the [project development portal](https://github.com/OpenNebula/one/milestone/97).

## Backported Features

The following new features have been backported to 7.4.3:

* Support [parallel writes to the same image during interactive restores]({{% relref "product/integration_references/infrastructure_drivers_development/interactive_backup#parallel-restore-writes" %}}), allowing backup integrations such as Veeam to upload multiple disk ranges concurrently.
* Add `ONEBEX_TMP_DIR` in `datastore.conf` to configure the [temporary directory for interactive restores]({{% relref "product/integration_references/infrastructure_drivers_development/interactive_backup.md#temporary-restore-files" %}}) on the Front-end when the destination Image Datastore is unavailable locally. The default changes from `/tmp` to `/var/tmp` [#8345](https://github.com/OpenNebula/one/issues/8345).
* Add PuLP 4 support to [OneDRS]({{% relref "product/cloud_system_administration/scheduler/drs#solver-configuration" %}}), allowing its optimizer to use the newer library version. OneDRS supports PuLP 3.3.2 and 4.x; PuLP 3.3.1 and earlier are no longer supported.
* Add guest operating system and network interface reporting to the oVirt API using [QEMU Guest Agent monitoring]({{% relref "/product/operation_references/hypervisor_configuration/kvm_driver#qemu-guest-agent-monitoring" %}}). Veeam can discover guest operating system details and associate guest IP addresses with the corresponding VM NICs.
* Add [Ceph VM disk provisioning options]({{% relref "/product/cluster_configuration/storage_system/ceph_ds#tune-vm-disk-provisioning" %}}) to create independent copies of non-persistent RBD format 2 disks and configure concurrent RBD management operations. Administrators can tune disk provisioning for their storage setup using the `CEPH_FULL_COPY` and `CEPH_RBD_CONCURRENT_MANAGEMENT_OPS` VM template attributes.
* Add Sunstone [profiles]({{% relref "/product/virtual_machines_operation/guest_operating_systems/os_profile" %}}) for NVIDIA GB200 and H100 configurations with one, two, or four GPUs. These profiles pre-fill VM template settings for GPU passthrough, simplifying the creation of GPU-enabled VMs.
* Add vCPU counts in Sunstone VM cards, lists, and Host VM tables [#8278](https://github.com/OpenNebula/one/issues/8278).
* Add VCPU as a configurable column option for `onevm list`.
* Add [`CPU_MODEL/FEATURES_DISABLED`]({{% relref "template#cpu-model-options-section" %}}) to hide selected CPU features from KVM guests. This helps keep the guest CPU compatible across Hosts with different feature sets during live migration.
* Add end-to-end [NetApp Shift migrations]({{% relref "software/migration_from_vmware/oneswap.md#migrating-with-netapp-shift" %}}) to OneSwap. OneSwap creates the Shift sites, resource group and blueprint for each batch of VMs through the Shift API, converts the whole batch in one Shift execution and imports the VMs, with no need to use the Shift UI.
* Add [`--dry-run` support for OneSwap Shift migrations]({{% relref "software/migration_from_vmware/oneswap.md#checking-a-batch-with-dry-run" %}}). It checks OpenNebula, vCenter, the Shift sites, VM discovery, the ONTAP export and `--shift-mount`, and shows the blueprint it would create.
* Add the OneSwap [`--shift-cleanup`]({{% relref "software/migration_from_vmware/oneswap.md#converting-a-vm-again" %}}) option to delete the Shift blueprint, its resource groups and the leftover converted disks after a successful import, so the same VMs can be converted again. The new [`shift_reset.rb` and `shift_logs.rb` scripts]({{% relref "software/migration_from_vmware/oneswap.md#shift-scripts" %}}) empty a Shift appliance and download its logs for troubleshooting.
* Add the OneSwap [`--shift-verify-cert`]({{% relref "software/migration_from_vmware/oneswap.md#shift-options" %}}) option to verify the Shift appliance's TLS certificate against the system trust store, and `--shift-strict-morph` to fail a VM whose OS morph fails instead of importing it unmorphed with a warning.
* Add supported distros autocontextualization for Linuxcontainers marketplace.
* Auto-contextualize Linuxcontainers marketplace with local context packages.
* Add selectable [disk snapshot freeze modes]({{% relref "product/virtual_machines_operation/virtual_machines/vm_resources.md#creating-disk-snapshots" %}}) through the API and CLI: `NONE`, `AGENT`, `SUSPEND`, and `AGENT_TRY`. Running KVM VMs can use guest-agent filesystem freezing or pause the VM during snapshot creation without saving memory. Backups also support [`AGENT_TRY`]({{% relref "product/virtual_machines_operation/virtual_machine_backups/operations.md#backup-modes" %}}), which uses guest-agent freeze/thaw support when available and falls back to pausing the VM [#7272](https://github.com/OpenNebula/one/issues/7272).
* Add a Redfish-based Host fencing example for VM High Availability, providing an alternative to traditional IPMI utilities and hardware-specific fencing agents [#8394](https://github.com/OpenNebula/one/issues/8394).
* Add `PROTOCOL="VRRP"` to [Security Group rules]({{% relref "/product/virtual_machines_operation/virtual_machines_networking/security_groups#defining-a-security-group" %}}). Virtual Routers can now exchange VRRP advertisements over IPv4 and IPv6 without allowing all protocols [#8269](https://github.com/OpenNebula/one/issues/8269).

## Resolved Issues

The following issues have been solved in 7.4.3:

* Fix OneDRS optimization failing when thin-provisioned disk sizes exceed shared datastore capacity and storage migrations are disabled [#8277](https://github.com/OpenNebula/one/issues/8277).
* Fix OneDRS parsing failing when `PREDICTIVE` is missing from the Cluster's `ONE_DRS` configuration [#8324](https://github.com/OpenNebula/one/issues/8324).
* Fix limited visibility of CPU models for non-admin users during VM template creation [#7723](https://github.com/OpenNebula/one/issues/7723).
* Fix disable option for estricted attributes [#8248](https://github.com/OpenNebula/one/issues/8248).
* Fix pagination in VM list mode [#8046](https://github.com/OpenNebula/one/issues/8046).
* Fix Group admin user cannot edit his own group in Sunstone [#8162](https://github.com/OpenNebula/one/issues/8162).
* Fix LDAP authentication and `oneuser login` failures when usernames contain uppercase and special letters [#7377](https://github.com/OpenNebula/one/issues/7377).
* Fix Veeam upload transfers being reported as `transferring` before the OneBEX writer is ready [#8274](https://github.com/OpenNebula/one/issues/8274).
* Fix slow OneBEX backups caused by limited parallel reads and per-request process startup [#8265](https://github.com/OpenNebula/one/issues/8265).
* Fix slow LogDB purges that block Raft replication in high-availability deployments [#8260](https://github.com/OpenNebula/one/issues/8260).
* Fix incremental backups failing when a VM has an unselected RAW disk [#8281](https://github.com/OpenNebula/one/issues/8281).
* Fix OpenNebula accepting and exposing passwords for LDAP and SAML accounts [#7394](https://github.com/OpenNebula/one/issues/7394).
* Fix Ceph datastore monitoring reporting the metadata pool capacity instead of the erasure-coded data pool capacity [#8234](https://github.com/OpenNebula/one/issues/8234).
* Fix remote access to the default Guacamole daemon configuration that allowed files to be overwritten as `oneadmin` [#4582](https://github.com/OpenNebula/one-ee/issues/4582).
* Fix OneBEX TM client connection issues when an HTTP proxy is configured or the server listens on a wildcard address [#8298](https://github.com/OpenNebula/one/issues/8298).
* Fix concurrent LVM backups and storage operations interfering with each other [#8282](https://github.com/OpenNebula/one/issues/8282).
* Fix LVM image imports ignoring the datastore's `STAGING_DIR` setting on the Front-end and on bridge Hosts [#8114](https://github.com/OpenNebula/one/issues/8114).
* Fix images remaining in `DELETE` when multiple images are deleted concurrently [#8312](https://github.com/OpenNebula/one/issues/8312).
* Fix a Scheduler deadlock over driver pipes when many VMs are pending [#8083](https://github.com/OpenNebula/one/issues/8083).
* Fix an authorization flaw that allowed group administrators to assign the `server_cipher` or `server_x509` authentication driver.
* Fix a command injection vulnerability in the image `PATH` attribute when importing images into a datastore.
* Fix deployment failures for KVM VMs configured to boot with UEFI on ARM64 and x86_64 hosts running SUSE Linux Enterprise Server [#8315](https://github.com/OpenNebula/one/issues/8315).
* Fix a race condition in the KVM driver disk detach action [#8325](https://github.com/OpenNebula/one/issues/8325).
* Fix OpenNebula packages for SUSE Linux Enterprise Server 15 to use Ruby 3.4 instead of the distribution default Ruby 2.5 (see the [Compatibility Guide]({{% relref "compatibility#sles15-ruby34" %}})).
* Fix KVM host memory exhaustion caused by duplicate TProxy daemons during repeated VM lifecycle operations [#8328](https://github.com/OpenNebula/one/issues/8328).
* Fix OneForm cluster creation fails after editing Network Size [#8344](https://github.com/OpenNebula/one/issues/8344).
* Fix OneKS cluster creation failures when images owned by other users share the same router or node image names [#8255](https://github.com/OpenNebula/one/issues/8255).
* Fix `onevm updateconf` so it can set missing configuration attributes [#8231](https://github.com/OpenNebula/one/issues/8231).
* Fix OneSwap Shift migrations failing with `Converted disk(s) not found` after the blueprint ran [#8240](https://github.com/OpenNebula/one/issues/8240).
* Fix OneSwap Shift migrations failing at Image creation, after the conversion had already run, when the Image Datastore's `SAFE_DIRS` did not include `--shift-mount`. [#8241](https://github.com/OpenNebula/one/issues/8241).
* Fix unclear OneSwap Shift import failures when the NFS export squashes root. [#8242](https://github.com/OpenNebula/one/issues/8242).
* Fix missing validation of `--shift-mount` in OneSwap Shift migrations. [#8244](https://github.com/OpenNebula/one/issues/8244).
* Fix `onedb fsck` to properly handle shared address ranges [#8355](https://github.com/OpenNebula/one/issues/8355).
* Fix VMs inherit template labels on instantiation [#8301](https://github.com/OpenNebula/one/issues/8301).
* Fix leftover mounts when the LXC client failed to create a container [#8365](https://github.com/OpenNebula/one/issues/8365).
* Fix missing troubleshooting guidance for removing `lxc.apparmor.profile` from exported Linux Containers marketplace templates when the compute host's LXC build lacks AppArmor support [#7391](https://github.com/OpenNebula/one/issues/7391).
* Fix stale Veeam backup mappings left by failed VM backups so they are cleared when a new backup starts for the same VM [#8303](https://github.com/OpenNebula/one/issues/8303).
* Fix hard-coded oVirtAPI timeouts and retry limits for Veeam backups and restores [#8213](https://github.com/OpenNebula/one/issues/8213).
* Fix Automatically determine Boot Disk ID [#8366](https://github.com/OpenNebula/one/issues/8366).
* Fix LXC container SSH login on rhel8 appliances running on Ubuntu 2404 [#8369](https://github.com/OpenNebula/one/issues/8639).
* Fix purefa TM mv doesn't check LCM_STATE and fails when the source host is unreachable [#8350](https://github.com/OpenNebula/one/issues/8350).
* Fix silent failures when deleting system snapshots of powered-off VMs [#8340](https://github.com/OpenNebula/one/issues/8340).
* Fix `onehost forceupdate` so it restarts monitoring without re-enabling disabled hosts [#8357](https://github.com/OpenNebula/one/issues/8357).
* Fix memory exhaustion during large interactive restores image uploads that could cause OOM [#8334](https://github.com/OpenNebula/one/issues/8334).
* Fix temporary image files remaining on the Front-end after failed interactive restores [#8322](https://github.com/OpenNebula/one/issues/8322).
* Fix manually applied Image locks being cleared when the last VM using the image terminates [#8371](https://github.com/OpenNebula/one/issues/8371).
* Fix VM HA recovery failures when a disk symlink on the destination Host already points to the correct LVM logical volume [#8385](https://github.com/OpenNebula/one/issues/8385).
* Fix Sunstone automatically changing the selected memory unit when users edit or clear the memory value in VM or VM Template forms [#8362](https://github.com/OpenNebula/one/issues/8362).
* Fix an issue where a malformed disk UUID could cause the oVirt API to detach the wrong disk from a VM [#8382](https://github.com/OpenNebula/one/issues/8382).
* Fix the oVirt API retrying permanent NIC attachment failures and hiding the underlying error [#8380](https://github.com/OpenNebula/one/issues/8380).
* Fix Ceph RBD incremental backups failing with `Too many open files` when processing a large number of changed extents [#8392](https://github.com/OpenNebula/one/issues/8392).
* Fix Virtual Router VMs using static floating IPv6 addresses as their own addresses and failing to release individual network leases [#2330](https://github.com/OpenNebula/one/issues/2330).
* Fix Sunstone Card views going blank when an image, file, backup, datastore, or virtual machine has a missing or unrecognized state [#8405](https://github.com/OpenNebula/one/issues/8405).

#### Virtual Routers with Floating IPv6 Addresses

**If your Virtual Router does not use floating IPv6 addresses, you can add or replace VMs after upgrading to 7.4.3 without recreating the other VMs.** This includes IPv4-only routers and dual-stack routers that use floating addresses only for IPv4.

If your router uses floating IPv6 addresses, the upgrade leaves existing VMs unchanged. Rebooting them does not apply the fix. If the router is working correctly, you can wait until you need to add or replace a VM.

To avoid mixing old and new configurations, recreate all VMs on that router together. Schedule a maintenance window because traffic through the router will stop while all VMs are offline.

1. Update the Service Virtual Router appliance and VM template to support IPv6 VRRP.
2. Terminate all VMs on the Virtual Router. Keep the router itself.
3. [Instantiate new VMs]({{% relref "vrouter.md#managing-virtual-routers" %}}) on the same router using the updated template.
4. Check the floating IPv6 addresses, prefix lengths, and routes on the active VM.

If the active VM uses the individual IPv6 prefix length for a floating address that requires a different prefix length, you may need to recreate the Virtual Router itself.
