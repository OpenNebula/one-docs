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

This page will contain the list of new features in OpenNebula 7.6.0.

## OpenNebula Core

- [Port Mirroring]({{% relref "port_mirroring" %}}) on Open vSwitch networks supports SPAN, RSPAN, GRE, and ERSPAN destinations, source NIC selection, VLAN filtering, and live updates through dedicated API and CLI operations.
- Restricted-attribute configuration can now [protect a complete vector attribute]({{% relref "oned#oned-conf-restricted-attributes-configuration" %}}), such as `DISK`, `NIC`, or `PCI`, without listing each attribute within the vector separately.

## Sunstone
- Redesigned multi-step creation forms with a responsive layout, adaptive step navigation, and a dedicated creation header with progress and cancellation controls [#8038](https://github.com/OpenNebula/one/issues/8038).

## API and CLI
- New parameter `--keep-ha` for CLI command `onezone serversync`, which keeps local [RAFT configuration]({{% relref "frontend_ha.md#server-sync-ha" %}}). Usefull for asymmetric HA deployments.
- IP and VCPU are listed now as default columns in the output of `onevm list`

## OpenNebula Form

* Improved control of Provision lifecycle actions. OneForm now tracks Terraform and Ansible executions across service restarts, enables recovery of interrupted operations, and allows users to [cancel an active Provision operation]({{% relref "product/cluster_provisioning/cluster_operations/provision_operations.md#cancelling-an-active-operation" %}}).

## Integrations

- Added [BlueCat IPAM integration]({{% relref "solutions/integration_blueprints/bluecat_ipam" %}}) using BlueCat Address Manager REST API v2. The integration enables OpenNebula to allocate, reserve, and release IP addresses through BlueCat, supporting both dynamic and explicit IP allocation [#7668](https://github.com/OpenNebula/one/issues/7668).

## OneSwap

- Add [OpenVDDK support]({{% relref "software/migration_from_vmware/oneswap.md#vddk-transfer-support" %}}) as an open-source alternative to VMware VDDK, reducing vendor lock-in. Introduce `--vddk-config` to enable custom VDDK tuning for both implementations, including Delta base disk transfers [#8159](https://github.com/OpenNebula/one/issues/8159).

## Packaging

- OpenNebula packages for SUSE Linux Enterprise Server 15 now use Ruby 3.4 instead of the distribution default Ruby 2.5 (see the [Compatibility Guide]({{% relref "compatibility#sles15-ruby34" %}})).

## Features Backported to 7.4.x

Additionally, the following functionalities are present that were not in OpenNebula 7.4.0, although they debuted in subsequent maintenance releases of the 7.4.x series:

* Add a [OneKS Application Catalog]({{% relref "platform_services/oneks/management/k8s_cluster_lifecycle_management/#managing-applications" %}}) to install, inspect, and uninstall managed Helm applications through Sunstone, the CLI, or the REST API. Application management requires monitor support enabled when the Kubernetes Cluster is created. This feature was backported to 7.4.2 [#7302](https://github.com/OpenNebula/one/issues/7302).
* Support [manually imported OneKS appliances]({{% relref "platform_services/oneks/management/configuration/#air-gapped-environments" %}}) when the Front-end cannot access the OpenNebula Marketplace. Administrators can disable automatic appliance import and identify imported images with `ONEKS_APPLIANCE_ID`. This feature was backported to 7.4.1 [#7984](https://github.com/OpenNebula/one/issues/7984).
- Log HA hearbeat and replication messages at log level 5
- Option to configure network lease policy for internal Address Ranges. The policy can be set globally in [oned.conf]({{% relref "oned#virtual-networks" %}}) or [overridden for each Virtual Network]({{% relref "manage_vnets#lease-allocation-policy" %}}).
- Added a dedicated [FINISH frame to gracefully finalize interactive restore transfers]({{% relref "product/integration_references/infrastructure_drivers_development/interactive_backup.md#restoring-interactive-backups" %}}), eliminating the need to manually terminate the OneBEX writer process
- OpenNebula packages for [SUSE Linux Enterprise Server 16]({{% relref "software/installation_process/frontend_installation/opennebula_repository_configuration_ce/#suse" %}}), which replaces SUSE Linux Enterprise Server 15 as a supported platform (see [Platform Notes]({{% relref "platform_notes" %}})).
- Add a dedicated [FINISH frame to gracefully finalize interactive restore transfers]({{% relref "product/integration_references/infrastructure_drivers_development/interactive_backup.md#restoring-interactive-backups" %}}), eliminating the need to manually terminate the OneBEX writer process.

- Add the OneSwap [`--machine` and `--cpu-features`]({{% relref "software/migration_from_vmware/oneswap.md#customizing-the-created-vm-template" %}}) options to set the KVM machine type and CPU model features per migration profile, allowing migration projects to use their own target hardware settings. This feature was backported to 7.4.2; `--cpu-features` requires `--cpu-model` [#8112](https://github.com/OpenNebula/one/issues/8112).

* Add [SR-IOV PF/VF relationship monitoring]({{% relref "product/cluster_configuration/hosts_and_clusters/hosts.md#host-pci-devices" %}}) and [VF selection by parent PF]({{% relref "product/cluster_configuration/pci_passthrough_sriov/network_interfaces.md#selecting-virtual-functions-by-physical-function" %}}) through `PF_IFNAME` or `PF_ADDRESS`. Select the same PF to keep VFs together (affinity), or different PFs to spread them (anti-affinity). This feature was backported to 7.4.2. Monitoring also reports passthrough eligibility and the network PF e-switch mode when available [#7671](https://github.com/OpenNebula/one/issues/7671), [#7619](https://github.com/OpenNebula/one/issues/7619).

## Other Issues Solved

List of new issues solved in OpenNebula 7.6.
* Fix groupadmin vm configuration file [#7766](https://github.com/OpenNebula/one/issues/7766).
* Fix Host monitoring and driver failures caused by inconsistent remote script paths and cleanup of `/var/tmp/one` [#7899](https://github.com/OpenNebula/one/issues/7899).
* Fix deployment failures for KVM VMs with `FIRMWARE="UEFI"` on ARM64 and x86_64 hosts running SUSE Linux Enterprise Server [#8315](https://github.com/OpenNebula/one/issues/8315).
* Fix KVM Hosts going into `ERROR` state after several months of libvirt daemon uptime. The KVM monitoring probes opened a new libvirt connection for every `virsh` call, eventually exhausting an internal libvirt counter. The probes now use the libvirt Ruby bindings with a single connection per probe run [#8209](https://github.com/OpenNebula/one/issues/8209).
* Fix `onezone serversync` omitting OneForm, OneKS, and FireEdge configuration files and the corresponding service restarts when those files change [#8039](https://github.com/OpenNebula/one/issues/8039).

### OneKS

* Fix OneKS Kubernetes Cluster provisioning failures on shared Virtual Networks when the user has `USE` permission but does not own the networks [#8128](https://github.com/OpenNebula/one/issues/8128), [#8254](https://github.com/OpenNebula/one/issues/8254), [#8271](https://github.com/OpenNebula/one/issues/8271).
* Fix OneKS deployment failures when the appliance uses an image datastore other than the default datastore [#8081](https://github.com/OpenNebula/one/issues/8081).
* Fix Sunstone displaying `Cluster: Unknown (0)` for OneKS worker VMs instead of their OpenNebula Cluster [#8189](https://github.com/OpenNebula/one/issues/8189).

### OneSwap

* Fix intermittent `SSL_read: unexpected eof while reading` errors during VDDK migrations by retrieving the vCenter certificate directly after the TLS handshake, without unnecessary HTTP operations [#8105](https://github.com/OpenNebula/one/issues/8105).
* Add TLS certificate chain and hostname verification for automatic VDDK thumbprint discovery, using the system CA trust store. Preserve `--accept-cert` for unverified connections and support DNS SNI and IP-based certificate validation [#8258](https://github.com/OpenNebula/one/issues/8258).
* Fix insecure TLS handling in OneSwap single-stream datastore downloads by enabling certificate and hostname verification by default. Preserve `--accept-cert` for explicitly unverified connections [#8261](https://github.com/OpenNebula/one/issues/8261).
* Fix insecure TLS handling in OneSwap hybrid striped datastore downloads by enabling certificate and hostname verification by default for HTTP Range probes and parallel download workers. Preserve `--accept-cert` for explicitly unverified connections [#8263](https://github.com/OpenNebula/one/issues/8263).
