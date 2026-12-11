---
title: "Platform Notes"
date: "2025-02-17"
description:
categories:
pageintoc: "245"
tags:
weight: "2"
---

<a id="uspng"></a>

<!--# Platform Notes 7.6 -->

This page will show you the specific considerations when using an OpenNebula cloud, according to the different supported platforms.

The following sections list certified platform components, bundled software versions, and additional platform requirements. Platform certification follows the [OpenNebula Quality Assurance and Certification Process](https://github.com/OpenNebula/one/wiki/Quality-Assurance).

{{< alert title="Note" type="info" >}}
In all supported deployment scenarios, each OpenNebula Cloud must run the same OpenNebula version across all OpenNebula Servers (all Front-end and Hypervisor Nodes). In addition:

* For supported Single Front-end and High-Availability Front-end deployments, all OpenNebula Servers within the same Zone must run the same OS and version, and should have the same patch or minor release version to avoid differences in behaviour across OpenNebula Servers.

* For supported Federated deployments, each individual Zone's OpenNebula Servers may run a different OS, provided that the Front-end and Hypervisor Nodes within each specific Zone run the same OS and version and, ideally, the same patch or minor release version.{{< /alert >}}

## Certified Components Version

### Front-end Components

| **Component**                | **Version**                                    | **More information**                                                                                                                                                                           |
|--------------------------|--------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Red Hat Enterprise Linux | 9, 10                                      | [Front-end Installation]({{% relref "frontend_install" %}})                                                     |
| AlmaLinux                | 9, 10                                      | [Front-end Installation]({{% relref "frontend_install" %}})                                                     |
| Rocky Linux              | 9, 10                                      | [Front-end Installation]({{% relref "frontend_install" %}}).<br/>Available through Red Hat packages.                 |
| Ubuntu Server            | 24.04 (LTS), 26.04 (LTS)                   | [Front-end Installation]({{% relref "frontend_install" %}})                                                     |
| Debian                   | 12, 13                                     | [Front-end Installation]({{% relref "frontend_install" %}})  |
| SUSE Linux Enterprise    | 16                                         | [Front-end Installation]({{% relref "frontend_install" %}})                                                     |
| openSUSE                 | 16                                         | [Front-end Installation]({{% relref "frontend_install" %}})                                                     |
| MariaDB or MySQL         | Version included in the Linux distribution | [MySQL Setup]({{% relref "software/installation_process/frontend_installation/database#mysql" %}})              |
| SQLite                   | Version included in the Linux distribution | Default DB, no configuration needed                                                                             |

{{< alert title="Note" type="info" >}}
Support for nodes’ operating system ensures that the latest two LTS releases feature certified packages.{{< /alert >}}

### KVM Nodes

| **Component**                | **Version**                                                                                                    | **More information**                                                                                                                    |
|--------------------------|------------------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------|
| Red Hat Enterprise Linux | 9, 10                                                                                                      | [KVM Driver]({{% relref "../../../product/operation_references/hypervisor_configuration/kvm_driver#kvmg" %}})                           |
| AlmaLinux                | 9, 10                                                                                                      | [KVM Driver]({{% relref "../../../product/operation_references/hypervisor_configuration/kvm_driver#kvmg" %}})                           |
| Rocky Linux              | 9, 10                                                                                                      | [KVM Driver]({{% relref "../../../product/operation_references/hypervisor_configuration/kvm_driver#kvmg" %}}).<br/>Available through Red Hat packages. |
| Ubuntu Server            | 24.04 (LTS), 26.04 (LTS)                                                                                   | [KVM Driver]({{% relref "../../../product/operation_references/hypervisor_configuration/kvm_driver#kvmg" %}})                           |
| Debian                   | 12, 13                                                                                                     | [KVM Driver]({{% relref "../../../product/operation_references/hypervisor_configuration/kvm_driver#kvmg" %}})                           |
| SUSE Linux Enterprise    | 16                                                                                                         | [KVM Driver]({{% relref "../../../product/operation_references/hypervisor_configuration/kvm_driver#kvmg" %}})                           |
| openSUSE                 | 16                                                                                                         | [KVM Driver]({{% relref "../../../product/operation_references/hypervisor_configuration/kvm_driver#kvmg" %}})                           |
| KVM/Libvirt              | Version included in the Linux distribution, except for NVIDIA Grace platforms (see [NVIDIA](#nvidia)).       | [KVM Node Installation]({{% relref "kvm_node_installation" %}}) |

### LXC Nodes

| **Component**     | **Version**                                                | **More information**                                                                                                                     |
|---------------|--------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------|
| Ubuntu Server | 24.04 (LTS), 26.04 (LTS)                               | [LXC Driver]({{% relref "product/operation_references/hypervisor_configuration/lxc_driver#lxcmg" %}})                          |
| Debian        | 12, 13                                                 | [LXC Driver]({{% relref "product/operation_references/hypervisor_configuration/lxc_driver#lxcmg" %}})                          |
| AlmaLinux     | 9, 10                                                  | [LXC Driver]({{% relref "product/operation_references/hypervisor_configuration/lxc_driver#lxcmg" %}})                          |
| Rocky Linux   | 9, 10                                                  | [LXC Driver]({{% relref "product/operation_references/hypervisor_configuration/lxc_driver#lxcmg" %}}).<br/>Available through Red Hat packages.              |
| LXC           | Support for version included in the Linux distribution | [LXC Node Installation]({{% relref "lxc_node_installation#lxc-node" %}}) |

<a id="context-supported-platforms"></a>

### [Linux and Windows Contextualization Packages](https://github.com/OpenNebula/one-apps/wiki/linux_release)

Refer to: [one-apps release](https://github.com/OpenNebula/one-apps/releases/latest)

More information: [one-apps wiki](https://github.com/OpenNebula/one-apps/wiki)

### Networking Infrastructure

| **Component**           | **Version**                                    | **More information**                                                                                                                             |
|---------------------|--------------------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------|
| 8021q kernel module | Version included in the Linux distribution | [802.1Q VLAN]({{% relref "product/cluster_configuration/networking_system/vlan#hm-vlan" %}})             |
| Open vSwitch        | Version included in the Linux distribution | [Open vSwitch]({{% relref "product/cluster_configuration/networking_system/openvswitch#openvswitch" %}}) |
| iproute2            | Version included in the Linux distribution | [VXLAN]({{% relref "product/cluster_configuration/networking_system/vxlan#vxlan" %}})                    |
| Spectrum-X          | N/A | [Spectrum-X documentation]({{% relref "product/cluster_configuration/networking_system/spectrumx" %}})                    |
| InfiniBand          | N/A | [InfiniBand]({{% relref "product/cluster_configuration/networking_system/infiniband/" %}}) |

### Storage Infrastructure

| **Component** | **Version**  | **More information**                                                                                             |
|-----------|--------------------------------------------|--------------------------------------------------------------------------------------------------------------|
| NFS       | v4.2                                       | [NFS/NAS Datastore]({{% relref "product/cluster_configuration/storage_system/nas_ds#nas-ds" %}})     |
| iSCSI     | Version included in the Linux distribution | [LVM Drivers]({{% relref "product/cluster_configuration/lvm" %}})                                   |
| LVM2      | Version included in the Linux distribution | [LVM Drivers]({{% relref "product/cluster_configuration/lvm" %}})                                   |
| Ceph      | Squid v19.2.x<br/>Tentacle v20.2.x         | [The Ceph Datastore]({{% relref "product/cluster_configuration/storage_system/ceph_ds#ceph-ds" %}}) |
| NetApp    | ONTAP 9.16.1P1.                            | [NetApp ONTAP Drivers]({{% relref "product/cluster_configuration/san_storage/netapp" %}})           |
| Everpure    | 6.7.2              | [Everpure SAN Datastore]({{% relref "product/cluster_configuration/san_storage/everpure" %}})           |

### Accelerated Infrastructure

#### NVIDIA

| **Product Family** | **Models/Generations** |
|-----------|--------------------------------------------|
| Ampere GPUs  | A10, A30, A40, A100 |
| Ada Lovelace GPUs   | L4, L40, L40S |
| Hopper GPUs      | H100, H200, GH200  |
| Blackwell GPUs   | B200, B300, GB200, GB300  |
| BlueField DPUs   | 2, 3 |

NVIDIA Grace Hopper and Grace Blackwell Hosts require NVIDIA-provided QEMU and libvirt packages with Grace virtualization support. See [NVIDIA Grace Platform]({{% relref "product/cluster_configuration/pci_passthrough_sriov/nvidia_grace_platform#requirements" %}}) for the required stack and [versions used for verification]({{% relref "product/cluster_configuration/pci_passthrough_sriov/nvidia_grace_platform#versions-used-for-verification" %}}).

#### Axelera

| **Product Family** | **Models/Generations** |
|-----------|--------------------------------------------|
| Metis  | Server 150p, Edge 130p, Embedded 110m, 113m, 111c  |

### Authentication

| **Component**             | **Version**                                    | **More information**                                                                                                        |
|-----------------------|--------------------------------------------|-------------------------------------------------------------------------------------------------------------------------|
| net-ldap Ruby library | 0.21.0 (bundled)                           | [LDAP Authentication]({{% relref "../../../product/cloud_system_administration/authentication_configuration/ldap#ldap" %}})      |
| openssl               | Version included in the Linux distribution | [x509 Authentication]({{% relref "../../../product/cloud_system_administration/authentication_configuration/x509#x509-auth" %}}) |

### Scheduler Dependencies

| **Component** | **Required Version** | **More information** |
|---------------|----------------------|----------------------|
| PuLP (OneDRS optimizer) | 3.3.2 or 4.x | [Solver Configuration]({{% relref "drs#solver-configuration" %}}) |

With PuLP 4, the `COINMP` solver is no longer available. Review the `SOLVER` setting in `/etc/one/schedulers/one_drs.conf` and select an available solver, such as `CBC` or `GLPK`.

### Monitoring and Backups

| **Component**                     | **Version**   | **More information**                                                                                                                    |
|-------------------------------|-----------|-------------------------------------------------------------------------------------------------------------------------------------|
| Prometheus monitoring toolkit | 2.53.1    | [Monitoring and Alerting Installation]({{% relref "../../../product/cloud_system_administration/prometheus/install.md#monitor-alert-installation" %}}) |
| OVS exporter                  | 2.3.1     | [Optional Exporters]({{% relref "../../../product/cloud_system_administration/prometheus/install.md#monitor-alert-extra-exporters" %}}) |
| MySQL exporter (mysqld_exporter) | 0.19.0 | [Optional Exporters]({{% relref "../../../product/cloud_system_administration/prometheus/install.md#monitor-alert-extra-exporters" %}}) |
| SMART exporter                | 0.14.0    | [Optional Exporters]({{% relref "../../../product/cloud_system_administration/prometheus/install.md#monitor-alert-extra-exporters" %}}) |
| LVM exporter                  | 0.6.2     | [Optional Exporters]({{% relref "../../../product/cloud_system_administration/prometheus/install.md#monitor-alert-extra-exporters" %}}) |
| Restic backup backend         | 0.18.1    | [Backup Datastore: Restic]({{% relref "../../../product/cluster_configuration/backup_system/restic.md#vm-backups-restic" %}})                                        |
| Veeam B&R                     | >=13.0    | [Veeam Backup (EE)]({{% relref "../../../product/cluster_configuration/backup_system/veeam.md" %}}) |

### VMware Migration

| **Component** | **Supported Platform Versions** | **More information** |
|---------------|---------------------------------|----------------------|
| OneSwap       | VMware vSphere 8.x and 9.x       | [Migrating VMs with OneSwap]({{% relref "software/migration_from_vmware/oneswap" %}}) |

### Sunstone

| **Browser** | **Required API Available Since** |
|-------------|----------------------------------|
| Chrome      | 98                               |
| Firefox     | 94                               |

<!-- 7.6 QA: confirm the certified browser releases. API availability alone does not establish compatibility with all Sunstone features. -->

### Billing

| **Component**   | **Version**     |
|-------------|-------------|
| WHMCS       | 8.13.1      |

### Kubernetes

| **K8s Version** | **Documentation** |
|-------------|---------------|
| 1.34.2      | [v1.34](https://v1-34.docs.kubernetes.io/docs/home/) |
| 1.33.7      | [v1.33](https://v1-33.docs.kubernetes.io/docs/home/) |


## Certified Infrastructure Scale

A single instance of OpenNebula (i.e., a single `oned` process) has been stress-tested to cope with 500 hypervisors without performance degradation. This is the maximum recommended configuration for a single instance, and depending on the underlying configuration of storage and networking, it is mainly recommended to switch to a federated scenario for any larger number of hypervisors.

However, there are several OpenNebula users managing significantly higher numbers of hypervisors (to the order of two thousand) with a single instance. This largely depends, as mentioned, on the storage, networking, and also monitoring configuration.

## Nodes Platform Notes

The following items apply to all distributions:

* When using qcow2 storage drivers you can make sure that the data is written to disk when doing snapshots by setting the `cache` parameter to `writethrough`. This change will make writes slower than other cache modes but safer. To do this edit the file `/etc/one/vmm_exec/vmm_exec_kvm.conf` and change the line for `DISK`:

```default
DISK = [ driver = "qcow2", cache = "writethrough" ]
```
