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

The OpenNebula team is excited to announce the availability of **OpenNebula 7.6 "Lighthouse"**! This release expands OpenNebula's capabilities for private AI, cloud-native application management, large-scale infrastructure operations, enterprise storage, and migration from VMware. It introduces OneLLM for deploying and serving Large Language Models on private cloud infrastructure, adds an integrated catalog for deploying validated Helm-based applications on OneKS Clusters, accelerates VMware migrations with new open-source transfer options, and delivers greater control across Sunstone, storage, networking, and Virtual Machine operations.

{{< image
  path="images/release_notes/7.6/light/onellm_dashboard.png"
  pathDark="images/release_notes/7.6/dark/onellm_dashboard.png"
  alt="OpenNebula AI Operator dashboard showing Virtual Machines, Kubernetes Clusters, models, and deployments" align="center" width="100%" mb="20px"
>}}

Key highlights of this release include:

* **Private AI Cloud with OneLLM**, a new integrated platform for registering models from Hugging Face and deploying them for inference on private infrastructure through Sunstone, the CLI, and the API. OpenNebula 7.6 also adds a Sunstone profile for NVIDIA GB200 and H100 GPU systems.
* **Cloud-native application management with the [OneKS Application Catalog]({{% relref "platform_services/oneks/management/k8s_cluster_lifecycle_management/#managing-applications" %}})**, providing validated Helm-based applications that can be deployed on running Kubernetes Clusters and managed through Sunstone or the CLI, with lifecycle monitoring and configurable installation options.
* **Accelerated VMware migration with OneSwap**, including OpenVDDK support, direct-to-datastore Image imports that avoid staging complete disks on the Front-end, and optimized NetApp Shift migration workflows.
* **More flexible enterprise storage**, with Ceph RBD clone flattening and concurrency controls, a supported workflow for exporting LVM-backed Images, and configurable disk snapshot freeze modes for consistent snapshots with less disruption.
* **Stronger platform security and networking**, including an internal PKI for OpenNebula services, VRRP-specific Security Group rules, configurable Virtual Machine NIC queue lengths, and improved PCIe topology preservation for passthrough devices.
* **Expanded Sunstone operations**, with Hook management, deep Virtual Machine search, redesigned multi-step forms, improved snapshot management, and VCPU information in Virtual Machine views.
* **Updated Linux Containers Marketplace support**, with refreshed guest customization and the ability to use contextualization packages bundled with the Front-end.
* Multiple fixes and stability improvements across the platform, and much more! Continue reading for the complete details.

{{% if-version is="7.5" %}}
**Please note**: As a beta release, this version is intended for testing and validation purposes only; we do not recommend it for production use at this stage. We encourage you to explore the new features and help us stabilize the final release by reporting any bugs through [GitHub](https://github.com/OpenNebula/one). We also recommend reviewing the [Known Issues]({{% relref "software/release_information/release_notes/known_issues" %}}) before upgrading.
{{% /if-version %}}

Thank you to our community and partners for your continued support in building the future of open-source cloud orchestration!

## OpenNebula Core

- Manage [service certificates]({{% relref "product/operation_references/opennebula_services_configuration/service_certificates.md" %}}) with `onecert` and the `one.pki.*` API. Each Zone has its own certificate authority, so Veeam can trust oVirtAPI and all OneBEX Hosts with a single CA certificate. OpenNebula checks local certificates daily and refreshes OneBEX certificates before interactive backups. OneBEX serves TLS on the Hosts itself, so the NGINX proxy is no longer needed [#8217](https://github.com/OpenNebula/one/issues/8217).
- Add selectable [disk snapshot freeze modes]({{% relref "product/virtual_machines_operation/virtual_machines/vm_resources.md#creating-disk-snapshots" %}}) through the API and CLI: `NONE`, `AGENT`, `SUSPEND`, and `AGENT_TRY`. Running KVM VMs can use guest-agent filesystem freezing or pause the VM during snapshot creation without saving memory. Backups also support [`AGENT_TRY`]({{% relref "product/virtual_machines_operation/virtual_machine_backups/operations.md#backup-modes" %}}), which uses guest-agent freeze/thaw support when available and falls back to pausing the VM [#7272](https://github.com/OpenNebula/one/issues/7272).

- [Port Mirroring]({{% relref "port_mirroring" %}}) on Open vSwitch networks supports SPAN, RSPAN, GRE, and ERSPAN destinations, source NIC selection, VLAN filtering, and live updates through dedicated API and CLI operations.
- Restricted-attribute configuration can now [protect a complete vector attribute]({{% relref "oned#oned-conf-restricted-attributes-configuration" %}}), such as `DISK`, `NIC`, or `PCI`, without listing each attribute within the vector separately [#7967](https://github.com/OpenNebula/one/issues/7967).
- PCI passthrough devices can now [retain their physical PCIe switch grouping]({{% relref "product/cluster_configuration/pci_passthrough_sriov/generic_devices.md#preserving-pcie-switch-topology" %}}) inside Virtual Machines running on KVM by sharing a `SWITCH` label. [#8280](https://github.com/OpenNebula/one/issues/8280)
- The updated [Service Virtual Router appliance]({{% relref "product/virtual_machines_operation/virtual_machines_networking/vrouter.md" %}}) supports IPv6 forwarding and floating IPv6 addresses. On NICs with `FLOATING_ONLY="YES"`, static IPv4 and IPv6 routes now follow the floating address during VRRP failover. See the [upgrade instructions for existing Virtual Routers]({{% relref "software/release_information/release_notes/compatibility.md#virtual-routers-with-floating-ipv6-addresses" %}}) [#2330](https://github.com/OpenNebula/one/issues/2330).
- Add VRRP as a dedicated Security Group rule protocol for IPv4 and IPv6, allowing Virtual Router peers to exchange VRRP advertisements without opening all IP protocols [#8269](https://github.com/OpenNebula/one/issues/8269).
- Add `DISABLE` support to `CPU_MODEL/FEATURES`, so administrators can disable CPU features that prevent live migration between different processor generations without using raw KVM XML [#6650](https://github.com/OpenNebula/one/issues/6650).
- Allow the RX and TX queue lengths of KVM Virtual Machine network interfaces to be configured, including through the advanced NIC options in Sunstone [#6178](https://github.com/OpenNebula/one/issues/6178).
- Add optional storage-aware Host monitoring for shared DM Multipath storage, enabling detection of storage connectivity failures even when the Host remains reachable through the management network and allowing VM HA recovery to be triggered [#8388](https://github.com/OpenNebula/one/issues/8388).
- Add a Redfish-based Host fencing example for VM High Availability, providing an alternative to traditional IPMI utilities and hardware-specific fencing agents [#8394](https://github.com/OpenNebula/one/issues/8394).

## Storage and Backups

- Add Ceph RBD instantiation options to flatten cloned Images and tune the number of concurrent RBD management operations, allowing deployments to balance clone independence and storage performance [#8283](https://github.com/OpenNebula/one/issues/8283).
- Add a supported workflow to export LVM-backed Images to external `raw` or `qcow2` files and to storage that uses a different datastore driver [#7902](https://github.com/OpenNebula/one/issues/7902).
- Support parallel writes to the same Image during interactive restores, improving restore throughput when several clients send data concurrently [#8321](https://github.com/OpenNebula/one/issues/8321).
- Improve OneBEX NBD read concurrency and handling to reduce Veeam backup times, particularly for large Virtual Machines [#8265](https://github.com/OpenNebula/one/issues/8265).

## Sunstone
- Add hook management to Sunstone, allowing administrators to create and manage API-call and state-change hooks for VMs, Hosts, Images, and Virtual Networks. They can configure triggers and execution settings and review execution history, including exit codes, standard output, and standard error, directly in Sunstone [#6863](https://github.com/OpenNebula/one/issues/6863).
- Redesigned multi-step creation forms with a responsive layout, adaptive step navigation, and a dedicated creation header with progress and cancellation controls [#8038](https://github.com/OpenNebula/one/issues/8038).
- Add [**Copy link**]({{% relref "fireedge_sunstone#sharing-resource-links" %}}) to Sunstone resource drawers. Users can share a direct link that preserves the target resource and zone through sign-in [#8144](https://github.com/OpenNebula/one/issues/8144).
- Manage [VM and disk snapshots]({{% relref "product/virtual_machines_operation/virtual_machines/vm_resources.md#vm-guide-2-disk-snapshots" %}}) from separate panels in the VM Snapshot tab. Users can choose a VM or single-disk snapshot, inspect snapshot details and disk snapshot relationships, and manage disk snapshots from the same tab. For KVM disk snapshots, the creation dialog also provides filesystem quiescing options [#7272](https://github.com/OpenNebula/one/issues/7272).
- Add configurable deep VM search, allowing Sunstone to filter on selected VM Template attributes instead of only the visible table columns [#7548](https://github.com/OpenNebula/one/issues/7548).
- Split the Sunstone tab manifest into separate files per tab, simplifying the addition and maintenance of Sunstone extensions [#7597](https://github.com/OpenNebula/one/issues/7597).
- Add a Sunstone profile for NVIDIA GB200 and H100 GPU systems [#7556](https://github.com/OpenNebula/one/issues/7556).
- Display VCPU information in Sunstone VM cards and lists, including the VM list for each Host [#8278](https://github.com/OpenNebula/one/issues/8278).

## API and CLI
- New parameter `--keep-ha` for CLI command `onezone serversync`, which keeps local [RAFT configuration]({{% relref "frontend_ha.md#server-sync-ha" %}}). Usefull for asymmetric HA deployments.
- IP and VCPU are listed now as default columns in the output of `onevm list` [#8278](https://github.com/OpenNebula/one/issues/8278).

## AI Factories

- Introduce OneLLM for LLM inference, with a Sunstone interface, a REST API, reusable instance types, and a Hugging Face Hub driver for synchronizing models into OpenNebula datastores [#7596](https://github.com/OpenNebula/one/issues/7596).

## OpenNebula Form

* Improved control of Provision lifecycle actions. OneForm now tracks Terraform and Ansible executions across service restarts, enables recovery of interrupted operations, and allows users to [cancel an active Provision operation]({{% relref "product/cluster_provisioning/cluster_operations/provision_operations.md#cancelling-an-active-operation" %}}).

## Storage & Backups

- Add Fibre Channel support to the native [NetApp]({{% relref "product/cluster_configuration/san_storage/netapp#use-fibre-channel" %}}) and [Everpure]({{% relref "product/cluster_configuration/san_storage/everpure#use-fibre-channel" %}}) SAN Datastores. Setting `NETAPP_PROTOCOL` or `PUREFA_PROTOCOL` to `fc` attaches the LUNs through the array's FC ports, listed by WWPN in the datastore target, instead of iSCSI. The Everpure driver also creates the FlashArray Hosts from the WWPNs of each Host [#8106](https://github.com/OpenNebula/one/issues/8106).

## Integrations

- Add a [configurable temporary directory for interactive restores]({{% relref "product/integration_references/infrastructure_drivers_development/interactive_backup.md#temporary-restore-files" %}}) through `ONEBEX_TMP_DIR` in `datastore.conf` [#8345](https://github.com/OpenNebula/one/issues/8345).
- Allow Hosts to define an alternative FQDN for Veeam transfer URLs, so backup traffic can use a dedicated storage network instead of the management network [#8337](https://github.com/OpenNebula/one/issues/8337).
- Report the guest operating system detected by the contextualization agent through the oVirtAPI VM endpoint, allowing Veeam to identify the guest OS correctly [#8296](https://github.com/OpenNebula/one/issues/8296).
- Update OneDRS for compatibility with the PuLP 4 API [#8316](https://github.com/OpenNebula/one/issues/8316).

- Added [BlueCat IPAM integration]({{% relref "solutions/integration_blueprints/bluecat_ipam" %}}) using BlueCat Address Manager REST API v2. The integration enables OpenNebula to allocate, reserve, and release IP addresses through BlueCat, supporting both dynamic and explicit IP allocation [#7668](https://github.com/OpenNebula/one/issues/7668).

## Marketplace

- Update Linux Containers Marketplace customization for the latest supported guest releases and install the appropriate OpenNebula contextualization package for each distribution [#8372](https://github.com/OpenNebula/one/issues/8372).
- Prefer the contextualization packages bundled with the Front-end when importing Linux Containers Marketplace appliances, while retaining release downloads as a fallback [#8379](https://github.com/OpenNebula/one/issues/8379).

## OneSwap

- Import converted Images directly from a OneSwap worker into the target Image Datastore without staging the complete disk on the Front-end [#7983](https://github.com/OpenNebula/one/issues/7983).
- Add [OpenVDDK support]({{% relref "software/migration_from_vmware/oneswap.md#vddk-transfer-support" %}}) as an open-source alternative to VMware VDDK, reducing vendor lock-in. Introduce `--vddk-config` to enable custom VDDK tuning for both implementations, including Delta base disk transfers [#8159](https://github.com/OpenNebula/one/issues/8159).
- Add end-to-end [NetApp Shift migrations]({{% relref "software/migration_from_vmware/oneswap.md#migrating-with-netapp-shift" %}}). OneSwap creates the Shift sites, resource group and blueprint for each batch of VMs through the Shift API, converts the whole batch in one Shift execution and imports the VMs, with no need to use the Shift UI [#8253](https://github.com/OpenNebula/one/issues/8253).
- Add direct-to-datastore imports for NetApp Shift migrations. When the Image Datastore directory is on the Shift NFS mount, the converted disks are moved into their Images instead of copied, so even large VMs are imported without transferring their disk data [#8253](https://github.com/OpenNebula/one/issues/8253).
- Add [`--dry-run` support for NetApp Shift migrations]({{% relref "software/migration_from_vmware/oneswap.md#checking-a-batch-with-dry-run" %}}). It checks OpenNebula, vCenter, the Shift sites, VM discovery, the ONTAP export and `--shift-mount`, and shows the blueprint it would create, without changing anything on the appliance [#8253](https://github.com/OpenNebula/one/issues/8253).
- Add [`--shift-cleanup`]({{% relref "software/migration_from_vmware/oneswap.md#converting-a-vm-again" %}}) to delete the Shift blueprint, its resource groups and the leftover converted disks after a successful import, and the [`shift_reset.rb` and `shift_logs.rb` scripts]({{% relref "software/migration_from_vmware/oneswap.md#shift-scripts" %}}) to empty a Shift appliance and download its logs for troubleshooting [#8253](https://github.com/OpenNebula/one/issues/8253).
- Add [`--shift-verify-cert`]({{% relref "software/migration_from_vmware/oneswap.md#shift-options" %}}) to verify the Shift appliance's TLS certificate against the system trust store, and `--shift-strict-morph` to fail a VM whose OS morph fails instead of importing it unmorphed with a warning [#8253](https://github.com/OpenNebula/one/issues/8253).

## Packaging

- OpenNebula packages for SUSE Linux Enterprise Server 15 now use Ruby 3.4 instead of the distribution default Ruby 2.5 (see the [Compatibility Guide]({{% relref "compatibility#sles15-ruby34" %}})).

## Features Backported to 7.4.x

Additionally, the following functionalities are present that were not in OpenNebula 7.4.0, although they debuted in subsequent maintenance releases of the 7.4.x series:

### Backported to 7.4.1

* Add an [option to block OneDRS migrations]({{% relref "product/cloud_system_administration/scheduler/drs/#blocking-vm-migrations" %}}) in Sunstone [#7783](https://github.com/OpenNebula/one/issues/7783).
* Allow [assignment of deployed VMs to VM Groups]({{% relref "affinity#dynamic-vmg" %}}) in Sunstone [#4159](https://github.com/OpenNebula/one/issues/4159).
* Add an [Exec tab]({{% relref "product/virtual_machines_operation/virtual_machines/vm_instances.md#executing-a-command-from-sunstone" %}}) in Sunstone to run, monitor, retry, and cancel commands inside VMs and copy their output [#7559](https://github.com/OpenNebula/one/issues/7559).
* Allow [permissions editing when updating groups]({{% relref "manage_groups#manage-groups-permissions" %}}) in Sunstone [#6394](https://github.com/OpenNebula/one/issues/6394).
* Add support for creating and configuring [Restic backup datastores with AWS S3 and S3-compatible backends]({{% relref "product/cluster_configuration/backup_system/restic#sunstone" %}}) in Sunstone [#7906](https://github.com/OpenNebula/one/issues/7906).
* Add the `--keep-ha` option to `onezone serversync` to preserve the local [RAFT configuration]({{% relref "frontend_ha.md#server-sync-ha" %}}) [#7936](https://github.com/OpenNebula/one/issues/7936).
* Add an [option to log HA heartbeat and replication messages]({{% relref "product/operation_references/opennebula_services_configuration/troubleshooting/#configure-logging-system" %}}) at log level 5 [#7977](https://github.com/OpenNebula/one/issues/7977).
* Allow the default lease allocation policy for internal Address Ranges to be configured globally using `REUSE_ADDRESS` in [oned.conf]({{% relref "oned#virtual-networks" %}}) [#7971](https://github.com/OpenNebula/one/issues/7971).
* Add support for [OneKS deployments in air-gapped environments]({{% relref "platform_services/oneks/management/configuration/#air-gapped-environments" %}}) by allowing appliance auto-import to be disabled and manually imported appliances to be discovered [#7984](https://github.com/OpenNebula/one/issues/7984).
* Extend [PCI network Physical Function (PF) control]({{% relref "product/cluster_configuration/pci_passthrough_sriov/network_interfaces#legacy-and-switchdev-modes" %}}) to support PF flags in switchdev mode [#7679](https://github.com/OpenNebula/one/issues/7679).
* Bring up network [Physical Functions when using Virtual Functions]({{% relref "product/cluster_configuration/pci_passthrough_sriov/network_interfaces#physical-functions-and-virtual-functions" %}}) as PCI network interfaces, regardless of the SR-IOV mode [#7679](https://github.com/OpenNebula/one/issues/7679).
* Add OpenNebula packages for [SUSE Linux Enterprise Server 16]({{% relref "software/installation_process/frontend_installation/opennebula_repository_configuration_ce/#suse" %}}), supported in addition to SUSE Linux Enterprise Server 15 (see [Platform Notes]({{% relref "platform_notes" %}})).

### Backported to 7.4.2

* Add a dedicated [FINISH frame to gracefully finalize interactive restore transfers]({{% relref "product/integration_references/infrastructure_drivers_development/interactive_backup.md#restoring-interactive-backups" %}}), eliminating the need to manually terminate the OneBEX writer process [#8064](https://github.com/OpenNebula/one/issues/8064).
* Add an option to [cancel an ongoing Virtual Machine backup from Sunstone]({{% relref "product/virtual_machines_operation/virtual_machine_backups/operations#cancel-backup" %}}) [#8069](https://github.com/OpenNebula/one/issues/8069).
* Add [Port Mirroring]({{% relref "product/cluster_configuration/networking_system/port_mirroring.md" %}}) for Virtual Networks using the `ovswitch` and `ovswitch_vxlan` drivers, supporting RSPAN, GRE, and ERSPAN types II and III, traffic direction selection, and optional source VLAN filters. Manage mirrors and source interfaces through the API, `onevnet mirror-*` commands, or [Sunstone]({{% relref "product/cluster_configuration/networking_system/manage_vnets.md#port-mirroring" %}}). Driver updates are asynchronous and capture is reconstructed after VM migration [#7638](https://github.com/OpenNebula/one/issues/7638), [#6783](https://github.com/OpenNebula/one/issues/6783).
* Improve selection controls in Sunstone forms with icons and descriptions, using Card Buttons, Button Groups, radio buttons, and dropdowns according to the type of choice [#8216](https://github.com/OpenNebula/one/issues/8216).
* Add [SPICE console support]({{% relref "product/operation_references/hypervisor_configuration/kvm_driver.md#graphics" %}}) in Sunstone for KVM Virtual Machines [#7667](https://github.com/OpenNebula/one/issues/7667).
* Add support for Ceph VM backups through the [interactive backup integration]({{% relref "product/integration_references/infrastructure_drivers_development/interactive_backup.md#interactive-backup-integration" %}}) [#7900](https://github.com/OpenNebula/one/issues/7900).
* Allow oneadmin users and members of the oneadmin group to override `CLUSTER_IDS` when instantiating Virtual Network Templates [#8065](https://github.com/OpenNebula/one/issues/8065).
* Improve OneBEX performance by allowing concurrent reads when exposing disk data and removing the idle-session and overall export timeouts [#7961](https://github.com/OpenNebula/one/issues/7961).
* Add a [log warning when a driver's action queue is larger than its number of threads]({{% relref "product/operation_references/opennebula_services_configuration/oned.md#action-queue-warning" %}}) [#7079](https://github.com/OpenNebula/one/issues/7079).
* Add a [OneKS Application Catalog]({{% relref "platform_services/oneks/management/k8s_cluster_lifecycle_management/#managing-applications" %}}) of validated Helm-based applications that can be deployed on running K8s Clusters and managed through Sunstone or the CLI, with application lifecycle monitoring and configurable installation options [#7302](https://github.com/OpenNebula/one/issues/7302).
* Enable [OneDRS balancing by storage space]({{% relref "product/cloud_system_administration/scheduler/drs#load-balancing-objectives" %}}) through the `STORAGE_WEIGHT` Cluster attribute, configurable in Sunstone. Administrators can combine datastore space utilization with other balancing objectives, such as disk I/O, to optimize storage distribution across the Cluster [#7930](https://github.com/OpenNebula/one/issues/7930).
* Add [automatic bridge management for switchdev SR-IOV networks]({{% relref "product/cluster_configuration/pci_passthrough_sriov/network_interfaces.md#switchdev-mode" %}}) through `BRIDGE="switchdev"` with the `ovswitch` driver. OpenNebula creates or reuses a dedicated Open vSwitch bridge for each parent Physical Function (PF) and connects the PF and its VF representors, allowing one Virtual Network to serve VFs from multiple PFs without separate per-PF network definitions [#7960](https://github.com/OpenNebula/one/issues/7960).
* Add the OneSwap [`--machine` and `--cpu-features`]({{% relref "software/migration_from_vmware/oneswap.md#customizing-the-created-vm-template" %}}) options to set the KVM machine type and CPU model features for a migration profile. Configure them in `/etc/one/oneswap.yaml` or on the command line; `--cpu-features` requires a CPU model set with `--cpu-model` or `:cpu_model` [#8112](https://github.com/OpenNebula/one/issues/8112).
* Add support for VDDK transport in OneSwap delta migrations, allowing `--delta` and `--vddk` to be used together. vSAN-backed VMs are not supported [#7903](https://github.com/OpenNebula/one/issues/7903).
* Add [SR-IOV PF/VF relationship monitoring]({{% relref "product/cluster_configuration/hosts_and_clusters/hosts.md#host-pci-devices" %}}) and [VF selection by parent PF]({{% relref "product/cluster_configuration/pci_passthrough_sriov/network_interfaces.md#selecting-virtual-functions-by-physical-function" %}}) through `PF_IFNAME` or `PF_ADDRESS`. Select the same PF to keep VFs together (affinity), or different PFs to spread them (anti-affinity). Monitoring also reports passthrough eligibility and the network PF e-switch mode when available [#7671](https://github.com/OpenNebula/one/issues/7671), [#7619](https://github.com/OpenNebula/one/issues/7619), [#7973](https://github.com/OpenNebula/one/issues/7973).
* Add the [`SSH_PUBLIC_KEY_EXCLUSIVE`]({{% relref "product/operation_references/configuration_references/template#template-context" %}}) context attribute to the Linux contextualization packages. The keys from `SSH_PUBLIC_KEY` are now kept in a managed block of the user `authorized_keys` file, which is synchronized with the context every time the VM is contextualized, so keys removed from the context are also removed from the guest. With `SSH_PUBLIC_KEY_EXCLUSIVE=YES` any key outside of the managed block is removed as well [one-apps#387](https://github.com/OpenNebula/one-apps/issues/387).
* Improve OneBEX NBD and RBD exporters to detect and report zero-filled and sparse (hole) regions during full backups [#8230](https://github.com/OpenNebula/one/issues/8230).
* Improve OneForm provisioning with persistent Ansible and Terraform workflows, [recovery after service restarts]({{% relref "product/cluster_provisioning/cluster_operations/provision_operations.md#recovering-failed-provisions" %}}), and [operation cancellation]({{% relref "product/cluster_provisioning/cluster_operations/provision_operations.md#cancelling-provision-operations" %}}) [#7579](https://github.com/OpenNebula/one/issues/7579), [#7580](https://github.com/OpenNebula/one/issues/7580).
* Display available [GPU utilization, memory bandwidth utilization, and power metrics]({{% relref "product/cloud_system_administration/resource_monitoring/metrics.md#virtual-machine" %}}) in the Sunstone VM PCI tab [#7282](https://github.com/OpenNebula/one/issues/7282).
* Apply the [requested NIC `MTU`]({{% relref "product/cluster_configuration/pci_passthrough_sriov/network_interfaces.md#eswitch-modes" %}}) to SR-IOV Physical Functions and, in switchdev mode, to VF representors, preserving the highest MTU requested on a shared PF [#7926](https://github.com/OpenNebula/one/issues/7926).

## Other Issues Solved

List of new issues solved in OpenNebula 7.6.

OpenNebula 7.6 also includes the fixes delivered in the OpenNebula 7.4 maintenance releases. These fixes are not repeated below; see the complete lists for [OpenNebula 7.4.1](https://docs.opennebula.io/7.4/software/release_information/release_notes/resolved_issues_741/) and [OpenNebula 7.4.2](https://docs.opennebula.io/7.4/software/release_information/release_notes/resolved_issues_742/).

* Fix groupadmin vm configuration file [#7766](https://github.com/OpenNebula/one/issues/7766).
* Fix Host monitoring and driver failures caused by inconsistent remote script paths and cleanup of `/var/tmp/one` [#7899](https://github.com/OpenNebula/one/issues/7899).
* Fix VM Group ID must be a string type error for empty value [#8250](https://github.com/OpenNebula/one/issues/8250).
* Fix deployment failures for KVM VMs with `FIRMWARE="UEFI"` on ARM64 and x86_64 hosts running SUSE Linux Enterprise Server [#8315](https://github.com/OpenNebula/one/issues/8315).
* Fix KVM Hosts going into `ERROR` state after several months of libvirt daemon uptime. The KVM monitoring probes opened a new libvirt connection for every `virsh` call, eventually exhausting an internal libvirt counter. The probes now use the libvirt Ruby bindings with a single connection per probe run [#8209](https://github.com/OpenNebula/one/issues/8209).
* Fix KVM host memory exhaustion caused by duplicate TProxy daemons during repeated VM lifecycle operations [#8328](https://github.com/OpenNebula/one/issues/8328).
* Fix VMs inherit template labels on instantiation [#8301](https://github.com/OpenNebula/one/issues/8301).
* Fix OneKS cluster creation failures when images owned by other users share the same router or node image names [#8255](https://github.com/OpenNebula/one/issues/8255).
* Fix purefa TM mv doesn't check LCM_STATE and fails when the source host is unreachable [#8350](https://github.com/OpenNebula/one/issues/8350).
* Fix user records being created when login through an external authentication driver fails [#7377](https://github.com/OpenNebula/one/issues/7377).
* Fix Linux Containers Marketplace appliances failing on RHEL 10-based Hosts [#7391](https://github.com/OpenNebula/one/issues/7391).
* Prohibit password operations for users managed by non-OpenNebula authentication drivers [#7394](https://github.com/OpenNebula/one/issues/7394).
* Fix `oneprovision` log output behavior in the CLI [#7558](https://github.com/OpenNebula/one/issues/7558).
* Fix non-admin users having limited CPU model visibility when creating VM Templates in Sunstone [#7723](https://github.com/OpenNebula/one/issues/7723).
* Fix pagination in the Sunstone VM list view [#8046](https://github.com/OpenNebula/one/issues/8046).
* Fix a scheduler driver pipe deadlock when many VMs are pending [#8083](https://github.com/OpenNebula/one/issues/8083).
* Fix LVM datastores ignoring `STAGING_DIR` when importing Images [#8114](https://github.com/OpenNebula/one/issues/8114).
* Fix Group Admin users being unable to edit their own group in Sunstone [#8162](https://github.com/OpenNebula/one/issues/8162).
* Fix `onevm updateconf` without `--append` removing protected attributes when their configuration section is omitted [#8231](https://github.com/OpenNebula/one/issues/8231).
* Fix Ceph datastore monitoring reporting metadata pool capacity instead of erasure-coded data pool capacity [#8234](https://github.com/OpenNebula/one/issues/8234).
* Fix disabling restricted attributes [#8248](https://github.com/OpenNebula/one/issues/8248).
* Improve LogDB purge performance to avoid affecting RAFT replication latency [#8260](https://github.com/OpenNebula/one/issues/8260).
* Make `onecfg` aware of the installed OpenNebula packages [#8262](https://github.com/OpenNebula/one/issues/8262).
* Fix OneKS appliance VM Template discovery [#8264](https://github.com/OpenNebula/one/issues/8264).
* Fix Veeam upload transfers being reported as active before the OneBEX writer is ready [#8274](https://github.com/OpenNebula/one/issues/8274).
* Fix OneDRS optimization failing to find a solution for a Cluster [#8277](https://github.com/OpenNebula/one/issues/8277).
* Fix oVirtAPI startup failures caused by Puma being absent from the `opennebula-rubygems` package [#8279](https://github.com/OpenNebula/one/issues/8279).
* Fix Veeam incremental backups failing when unselected RAW disks are attached [#8281](https://github.com/OpenNebula/one/issues/8281).
* Fix LVM backup locking [#8282](https://github.com/OpenNebula/one/issues/8282).
* Fix OneBEX, OneKS, and OneForm configuration loading on SLES 15 with Psych 3.0.2 [#8291](https://github.com/OpenNebula/one/issues/8291).
* Fix OneBEX transfer manager client connectivity issues [#8298](https://github.com/OpenNebula/one/issues/8298).
* Fix stale entries in Veeam mapping files [#8303](https://github.com/OpenNebula/one/issues/8303).
* Fix Images remaining indefinitely in `DELETE` after concurrent deletion operations [#8312](https://github.com/OpenNebula/one/issues/8312).
* Clean up temporary Image files after failed interactive restores [#8322](https://github.com/OpenNebula/one/issues/8322).
* Report OpenNebula Zones, rather than Clusters, as datacenters to Veeam [#8323](https://github.com/OpenNebula/one/issues/8323).
* Fix a disk-detach race condition [#8325](https://github.com/OpenNebula/one/issues/8325).
* Stream Veeam restore uploads to disk so the OneBEX writer does not retain complete uploads in memory [#8334](https://github.com/OpenNebula/one/issues/8334).
* Disable system snapshot operations for powered-off VMs [#8340](https://github.com/OpenNebula/one/issues/8340).
* Fix OneForm Cluster creation after editing the network size [#8344](https://github.com/OpenNebula/one/issues/8344).
* Fix `onedb fsck` changing the size and leased IPs of shared IPv4 Address Ranges [#8355](https://github.com/OpenNebula/one/issues/8355).
* Fix `onehost forceupdate` unexpectedly enabling disabled Hosts [#8357](https://github.com/OpenNebula/one/issues/8357).
* Fix SSH login in Enterprise Linux 8 and 9 Marketplace containers running on Ubuntu 24.04 LXC Hosts [#8369](https://github.com/OpenNebula/one/issues/8369).
* Preserve manually applied Image locks when terminating the last VM using the Image [#8371](https://github.com/OpenNebula/one/issues/8371).
* Fix Veeam NIC attachment retries [#8380](https://github.com/OpenNebula/one/issues/8380).
* Prevent malformed Veeam disk UUIDs from affecting other VMs [#8382](https://github.com/OpenNebula/one/issues/8382).
* Fix LVM HA recovery failures caused by stale disk symlinks [#8385](https://github.com/OpenNebula/one/issues/8385).
* Fix Ceph RBD incremental backups exhausting file descriptors [#8392](https://github.com/OpenNebula/one/issues/8392).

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
