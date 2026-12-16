---
title: "What's New"
date: "2026-07-24"
description:
categories:
pageintoc: "244"
tags:
weight: "1"
---

<a id="whats-new"></a>

The OpenNebula team is delighted to announce the release of **OpenNebula 7.6 "Lighthouse**! This release introduces **OneLLM**, OpenNebula's powerful new tool for AI inference orchestration. OneLLM streamlines the deployment and management of LLMs for high-performance inference, administrators can define reusable GPU hardware profiles and curate access-controlled model catalogs, while tenants can select a model and deploy an inference endpoint. OneLLM also includes integrations with LiteLLM and 

OpenNebula 7.6 also introduces new Sunstone workflows, expanded NVIDIA GPU VM profiles, finer Ceph provisioning controls, and configurable OneBEX read concurrency. It also improves authentication, storage operations, and backup integration.

## Highlights

- **[Managed AI Inference with OneLLM]({{% relref "solutions/engineering_blueprints/ai_poc/ai_inference/" %}})**: Deploy LLMs from curated catalogs to GPU-backed inference endpoints through Sunstone.
- **[LiteLLM and Open WebUI Integraions]({{% relref "solutions/engineering_blueprints/ai_poc/ai_inference/" %}})**: Deploy LLMs from curated catalogs to GPU-backed inference endpoints through Sunstone.
- **[NVIDIA GPU VM Profiles](#sunstone)**: Deploy VMs with new profiles for NVIDIA GB200 and H100 GPUs.
- **[Ceph Provisioning Controls](#opennebula-core)**: Choose independent disk copies and configure RBD management concurrency per VM.
- **[Parallel OneBEX Reads](#integrations)**: Configure backup read concurrency and reuse NBD connections for disk reads.
- **[Redesigned Sunstone Forms](#sunstone)**: Create resources through responsive forms with adaptive step navigation and progress controls.
- **[Shareable Sunstone Links](#sunstone)**: Copy direct resource links that preserve the resource and zone through sign-in.
- **[BlueCat IPAM Integration](#integrations)**: Allocate, reserve, and release Virtual Network addresses through BlueCat.
- **[NetApp Shift Migration Batches](#oneswap)**: Create Shift sites and blueprints, convert VM batches, and import the results from OneSwap.
- **[Whole-Vector Attribute Restrictions](#opennebula-core)**: Protect complete `DISK`, `NIC`, and `PCI` vector attributes.

## OneLLM

- New OneLLM service streamlines the deployment and management of LLMs for high-performance inference including tools for model curation, multi-tenant operation, monitoring and troubleshooting. 

## OpenNebula Core

- Restricted-attribute configuration can now [protect a complete vector attribute]({{% relref "oned#oned-conf-restricted-attributes-configuration" %}}), such as `DISK`, `NIC`, or `PCI`, without listing each attribute within the vector separately [#7967](https://github.com/OpenNebula/one/issues/7967).
- Add [`CEPH_FULL_COPY` and `CEPH_RBD_CONCURRENT_MANAGEMENT_OPS`]({{% relref "product/cluster_configuration/storage_system/ceph_ds.md#tune-vm-disk-provisioning" %}}) to control independent copies of non-persistent RBD format 2 disks and RBD management concurrency during disk provisioning [#8283](https://github.com/OpenNebula/one/issues/8283).
- Reduce filesystem Image Datastore staging by writing remote imports directly to the destination and converting eligible local images without an intermediate copy [#7983](https://github.com/OpenNebula/one/issues/7983).
- Add selectable [disk snapshot freeze modes]({{% relref "product/virtual_machines_operation/virtual_machines/vm_resources.md#creating-disk-snapshots" %}}) through the API and CLI: `NONE`, `AGENT`, `SUSPEND`, and `AGENT_TRY`. Running KVM VMs can use guest-agent filesystem freezing or pause the VM during snapshot creation without saving memory. Backups also support [`AGENT_TRY`]({{% relref "product/virtual_machines_operation/virtual_machine_backups/operations.md#backup-modes" %}}), which uses guest-agent freeze/thaw support when available and falls back to pausing the VM [#7272](https://github.com/OpenNebula/one/issues/7272).

- [Port Mirroring]({{% relref "port_mirroring" %}}) on Open vSwitch networks supports SPAN, RSPAN, GRE, and ERSPAN destinations, source NIC selection, VLAN filtering, and live updates through dedicated API and CLI operations.
- Restricted-attribute configuration can now [protect a complete vector attribute]({{% relref "oned#oned-conf-restricted-attributes-configuration" %}}), such as `DISK`, `NIC`, or `PCI`, without listing each attribute within the vector separately.
- PCI passthrough devices can now [retain their physical PCIe switch grouping]({{% relref "product/cluster_configuration/pci_passthrough_sriov/generic_devices.md#preserving-pcie-switch-topology" %}}) inside Virtual Machines running on KVM by sharing a `SWITCH` label. [#8280](https://github.com/OpenNebula/one/issues/8280)
- The updated [Service Virtual Router appliance]({{% relref "product/virtual_machines_operation/virtual_machines_networking/vrouter.md" %}}) supports IPv6 forwarding and floating IPv6 addresses. On NICs with `FLOATING_ONLY="YES"`, static IPv4 and IPv6 routes now follow the floating address during VRRP failover. See the [upgrade instructions for existing Virtual Routers]({{% relref "software/release_information/release_notes/compatibility.md#virtual-routers-with-floating-ipv6-addresses" %}}) [#2330](https://github.com/OpenNebula/one/issues/2330).

## Sunstone
- Add hook management to Sunstone, allowing administrators to create and manage API-call and state-change hooks for VMs, Hosts, Images, and Virtual Networks. They can configure triggers and execution settings and review execution history, including exit codes, standard output, and standard error, directly in Sunstone [#6863](https://github.com/OpenNebula/one/issues/6863).
- Redesigned multi-step creation forms with a responsive layout, adaptive step navigation, and a dedicated creation header with progress and cancellation controls [#8038](https://github.com/OpenNebula/one/issues/8038).
- Add [**Copy link**]({{% relref "fireedge_sunstone#sharing-resource-links" %}}) to Sunstone resource drawers. Users can share a direct link that preserves the target resource and zone through sign-in [#8144](https://github.com/OpenNebula/one/issues/8144).
- Add [VM profiles]({{% relref "product/virtual_machines_operation/guest_operating_systems/os_profile.md#operating-system-profiles" %}}) for NVIDIA GB200 and H100 GPUs, with configurations for one, two, or four GPUs [#7556](https://github.com/OpenNebula/one/issues/7556).
- Load Sunstone navigation from separate YAML files in `/etc/one/fireedge/sunstone/tabs/` instead of a single `tab-manifest.yaml` [#7597](https://github.com/OpenNebula/one/issues/7597).
- Manage [VM and disk snapshots]({{% relref "product/virtual_machines_operation/virtual_machines/vm_resources.md#vm-guide-2-disk-snapshots" %}}) from separate panels in the VM Snapshot tab. Users can choose a VM or single-disk snapshot, inspect snapshot details and disk snapshot relationships, and manage disk snapshots from the same tab. For KVM disk snapshots, the creation dialog also provides filesystem quiescing options [#7272](https://github.com/OpenNebula/one/issues/7272).

## API and CLI

- Include IP and VCPU columns in the default `onevm list` output [#8278](https://github.com/OpenNebula/one/issues/8278).

## Integrations

- Added [BlueCat IPAM integration]({{% relref "solutions/integration_blueprints/bluecat_ipam" %}}) using BlueCat Address Manager REST API v2. The integration enables OpenNebula to allocate, reserve, and release IP addresses through BlueCat, supporting both dynamic and explicit IP allocation [#7668](https://github.com/OpenNebula/one/issues/7668).
- Add configurable [OneBEX read concurrency]({{% relref "product/integration_references/infrastructure_drivers_development/interactive_backup.md#read-concurrency" %}}) through `:max_readers:` and reuse NBD connections for disk reads [#8265](https://github.com/OpenNebula/one/issues/8265).
- Report guest operating-system details and network-interface information collected by the QEMU Guest Agent through the oVirt API [#8296](https://github.com/OpenNebula/one/issues/8296).

## OneSwap

- Add [`--vddk-config`]({{% relref "software/migration_from_vmware/oneswap.md#vddk-transfer-support" %}}) to tune VMware VDDK and OpenVDDK transfers, including Delta base-disk transfers [#8159](https://github.com/OpenNebula/one/issues/8159).
- Add end-to-end [NetApp Shift migrations]({{% relref "software/migration_from_vmware/oneswap.md#migrating-with-netapp-shift" %}}). OneSwap creates the Shift sites, resource group and blueprint for each batch of VMs through the Shift API, converts the whole batch in one Shift execution and imports the VMs, with no need to use the Shift UI [#8253](https://github.com/OpenNebula/one/issues/8253).
- Add direct-to-datastore imports for NetApp Shift migrations. When OneSwap runs on the Front-end with an `fs` Image Datastore on the same Shift NFS filesystem, import converted disks by moving them into their Images [#8253](https://github.com/OpenNebula/one/issues/8253).
- Add [`--dry-run` support for NetApp Shift migrations]({{% relref "software/migration_from_vmware/oneswap.md#checking-a-batch-with-dry-run" %}}). It checks OpenNebula, vCenter, the Shift sites, VM discovery, the ONTAP export and `--shift-mount`, and shows the blueprint it would create, without changing anything on the appliance [#8253](https://github.com/OpenNebula/one/issues/8253).
- Add [`--shift-cleanup`]({{% relref "software/migration_from_vmware/oneswap.md#converting-a-vm-again" %}}) to delete the Shift blueprint, its resource groups and the leftover converted disks after a successful import, and the [`shift_reset.rb` and `shift_logs.rb` scripts]({{% relref "software/migration_from_vmware/oneswap.md#shift-scripts" %}}) to empty a Shift appliance and download its logs for troubleshooting [#8253](https://github.com/OpenNebula/one/issues/8253).
- Add [`--shift-verify-cert`]({{% relref "software/migration_from_vmware/oneswap.md#shift-options" %}}) to verify the Shift appliance's TLS certificate against the system trust store, and `--shift-strict-morph` to fail a VM whose OS morph fails instead of importing it unmorphed with a warning [#8253](https://github.com/OpenNebula/one/issues/8253).

## Packaging

- OpenNebula packages for SUSE Linux Enterprise Server 15 now use Ruby 3.4 instead of the distribution default Ruby 2.5 (see the [Compatibility Guide]({{% relref "compatibility#sles15-ruby34" %}})).

## Features Backported to 7.4.x

The following features were added after OpenNebula 7.4.0 and first delivered in maintenance releases of the 7.4.x series:

- [Port Mirroring]({{% relref "port_mirroring" %}}) on Open vSwitch networks supports SPAN, RSPAN, GRE, and ERSPAN destinations, source NIC selection, VLAN filtering, and live updates through dedicated API and CLI operations. Backported to 7.4.2.
- Add the `--keep-ha` option to `onezone serversync` to preserve the local [RAFT configuration]({{% relref "frontend_ha.md#server-sync-ha" %}}) in asymmetric HA deployments. Backported to 7.4.1.
- Log HA heartbeat and replication messages at log level 5.
- Option to configure network lease policy for internal Address Ranges. The policy can be set globally in [oned.conf]({{% relref "oned#virtual-networks" %}}) or overridden for each Virtual Network.
- Add a dedicated [FINISH frame to gracefully finalize interactive restore transfers]({{% relref "product/integration_references/infrastructure_drivers_development/interactive_backup.md#restoring-interactive-backups" %}}), eliminating the need to manually terminate the OneBEX writer process.
- OpenNebula packages for [SUSE Linux Enterprise Server 16]({{% relref "software/installation_process/frontend_installation/opennebula_repository_configuration_ce/#suse" %}}), which replaces SUSE Linux Enterprise Server 15 as a supported platform (see [Platform Notes]({{% relref "platform_notes" %}})).
- Add the OneSwap [`--machine` and `--cpu-features`]({{% relref "software/migration_from_vmware/oneswap.md#customizing-the-created-vm-template" %}}) options to set the KVM machine type and CPU model features per migration profile, allowing migration projects to use their own target hardware settings. This feature was backported to 7.4.2; `--cpu-features` requires a CPU model supplied through `--cpu-model` or `:cpu_model` [#8112](https://github.com/OpenNebula/one/issues/8112).
- Add [SR-IOV PF/VF relationship monitoring]({{% relref "product/cluster_configuration/hosts_and_clusters/hosts.md#host-pci-devices" %}}) and [VF selection by parent PF]({{% relref "product/cluster_configuration/pci_passthrough_sriov/network_interfaces.md#selecting-virtual-functions-by-physical-function" %}}) through `PF_IFNAME` or `PF_ADDRESS`. Select the same PF to keep VFs together (affinity), or different PFs to spread them (anti-affinity). This feature was backported to 7.4.2. Monitoring also reports passthrough eligibility and the network PF e-switch mode when available [#7671](https://github.com/OpenNebula/one/issues/7671), [#7619](https://github.com/OpenNebula/one/issues/7619).

- <a id="opennebula-form"></a>Improved control of Provision lifecycle actions. OneForm now tracks Terraform and Ansible executions across service restarts, enables recovery of interrupted operations, and allows users to [cancel an active Provision operation]({{% relref "product/cluster_provisioning/cluster_operations/provision_operations.md#cancelling-an-active-operation" %}}). Backported to 7.4.2.

## Other Issues Solved

The following issues are fixed in OpenNebula 7.6:

* Fix LDAP authentication and `oneuser login` for mixed-case or escaped usernames by resolving the existing canonical LDAP account [#7377](https://github.com/OpenNebula/one/issues/7377).
* Reject password changes for LDAP and SAML users and reject passwords supplied through `oneuser create`, `onegroup create`, or when changing to those drivers [#7394](https://github.com/OpenNebula/one/issues/7394).
* Fix missing CPU model, CPU feature, and machine-type choices for non-admin users creating VM Templates in Sunstone [#7723](https://github.com/OpenNebula/one/issues/7723).
* Restore disk snapshot actions in Sunstone's groupadmin view by correcting the action names [#7766](https://github.com/OpenNebula/one/issues/7766).
* Fix driver synchronization and monitoring by moving synchronized scripts to `/var/lib/one-remotes` and removing `SCRIPTS_REMOTE_DIR` [#7899](https://github.com/OpenNebula/one/issues/7899).
* Fix Sunstone VM list pagination reverting to the first page after a page change [#8046](https://github.com/OpenNebula/one/issues/8046).
* Prevent scheduler deadlocks caused by starting placement while holding a plan lock [#8083](https://github.com/OpenNebula/one/issues/8083).
* Fix groupadmin vm configuration file [#7766](https://github.com/OpenNebula/one/issues/7766).
* Fix Host monitoring and driver failures caused by inconsistent remote script paths and cleanup of `/var/tmp/one` [#7899](https://github.com/OpenNebula/one/issues/7899).
* Fix VM Group ID must be a string type error for empty value [#8250](https://github.com/OpenNebula/one/issues/8250).
* Fix deployment failures for KVM VMs with `FIRMWARE="UEFI"` on ARM64 and x86_64 hosts running SUSE Linux Enterprise Server [#8315](https://github.com/OpenNebula/one/issues/8315).
* Fix KVM Hosts going into `ERROR` state after several months of libvirt daemon uptime. The KVM monitoring probes opened a new libvirt connection for every `virsh` call, eventually exhausting an internal libvirt counter. The probes now use the libvirt Ruby bindings with a single connection per probe run [#8209](https://github.com/OpenNebula/one/issues/8209).
* Report Ceph datastore capacity from `EC_POOL_NAME` when an erasure-coded data pool is configured [#8234](https://github.com/OpenNebula/one/issues/8234).
* Fix Sunstone incorrectly disabling disk detach for regular users when restricted attributes appear only in the extended VM Template [#8248](https://github.com/OpenNebula/one/issues/8248).
* Fix OneKS Cluster creation on shared Virtual Networks owned by another user by passing network IDs to the cluster provider [#8254](https://github.com/OpenNebula/one/issues/8254).
* Improve LogDB purge queries and locking, and correct Raft heartbeat and election timeout calculations [#8260](https://github.com/OpenNebula/one/issues/8260).
* Keep oVirtAPI upload transfers in `initializing` until the OneBEX writer is ready, preventing early upload failures [#8274](https://github.com/OpenNebula/one/issues/8274).
* Include Puma in the SLES 15 bundled Ruby gems so the oVirtAPI service can start without a manual workaround [#8279](https://github.com/OpenNebula/one/issues/8279).
* Validate incremental backup eligibility against the selected backup disks so excluded RAW disks do not prevent qcow2-only incremental backups [#8281](https://github.com/OpenNebula/one/issues/8281).
* Serialize LVM backup metadata operations with Front-end volume-group locks for the `lvm` and `fs_lvm_ssh` drivers [#8282](https://github.com/OpenNebula/one/issues/8282).
* Use loopback connections and bypass HTTP proxy discovery for local OneBEX readiness and export requests [#8298](https://github.com/OpenNebula/one/issues/8298).
* Serialize driver pipe writes to prevent interleaved messages and Images remaining in `DELETE` during concurrent deletions [#8312](https://github.com/OpenNebula/one/issues/8312).
* Fix deployment failures for KVM VMs with `FIRMWARE="UEFI"` on ARM64 and x86_64 hosts running SUSE Linux Enterprise Server [#8315](https://github.com/OpenNebula/one/issues/8315).
* Represent the connected OpenNebula Zone as the oVirt datacenter instead of reporting each Cluster as a separate datacenter [#8323](https://github.com/OpenNebula/one/issues/8323).
* Retry KVM disk-detach verification while libvirt completes asynchronous unplugging, avoiding false detach failures [#8325](https://github.com/OpenNebula/one/issues/8325).
* Fix KVM host memory exhaustion caused by duplicate TProxy daemons during repeated VM lifecycle operations [#8328](https://github.com/OpenNebula/one/issues/8328).
* Fix VMs inherit template labels on instantiation [#8301](https://github.com/OpenNebula/one/issues/8301).
* Fix OneKS cluster creation failures when images owned by other users share the same router or node image names [#8255](https://github.com/OpenNebula/one/issues/8255).
* Fix purefa TM mv doesn't check LCM_STATE and fails when the source host is unreachable [#8350](https://github.com/OpenNebula/one/issues/8350).

### OneSwap

* Fix intermittent `SSL_read: unexpected eof while reading` errors during VDDK migrations by retrieving the vCenter certificate directly after the TLS handshake, without unnecessary HTTP operations [#8105](https://github.com/OpenNebula/one/issues/8105).
* Add TLS certificate chain and hostname verification for automatic VDDK thumbprint discovery, using the system CA trust store. Preserve `--accept-cert` for unverified connections and support DNS SNI and IP-based certificate validation [#8258](https://github.com/OpenNebula/one/issues/8258).
* Fix insecure TLS handling in OneSwap single-stream datastore downloads by enabling certificate and hostname verification by default. Preserve `--accept-cert` for explicitly unverified connections [#8261](https://github.com/OpenNebula/one/issues/8261).
* Fix insecure TLS handling in OneSwap hybrid striped datastore downloads by enabling certificate and hostname verification by default for HTTP Range probes and parallel download workers. Preserve `--accept-cert` for explicitly unverified connections [#8263](https://github.com/OpenNebula/one/issues/8263).
* Fix OneSwap Shift migrations failing with `Converted disk(s) not found` after the blueprint ran, because Shift wrote the disks to a different path than the one OneSwap expected. OneSwap now sets the destination volume in the blueprints it creates and waits for the disks to appear on `--shift-mount` [#8240](https://github.com/OpenNebula/one/issues/8240).
* Fix OneSwap Shift migrations failing at Image creation, after the conversion had already run, when the Image Datastore's `SAFE_DIRS` did not include `--shift-mount`. OneSwap now checks `SAFE_DIRS` and `RESTRICTED_DIRS` before starting the conversion, and imports into local `fs` datastores without the datastore driver's copy [#8241](https://github.com/OpenNebula/one/issues/8241).
* Fix unclear OneSwap Shift import failures when the NFS export squashes root. OneSwap now gives the imported disks to `oneadmin` itself and, when the export maps root to an unprivileged user, reports the export policy change needed [#8242](https://github.com/OpenNebula/one/issues/8242).
* Fix missing validation of `--shift-mount` in OneSwap Shift migrations. `--dry-run` now reports when it is not a mount point or not the export Shift writes to, and the documentation states that the datastore must be mounted beforehand [#8244](https://github.com/OpenNebula/one/issues/8244).
* Fix Automatically determine Boot Disk ID [#8366](https://github.com/OpenNebula/one/issues/8366).
