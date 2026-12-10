---
title: "Exporter Metrics"

description:
categories:
pageintoc: ""
tags:
weight: "5"
---

<a id="monitor-alert-metrics"></a>

## OpenNebula Exporter

The Front-end exporter exposes cloud inventory and service state on port `9925`. All metric families below are gauges. The tables list labels supplied by the exporter. Prometheus adds target labels such as `job` and `instance` when it scrapes an endpoint.

### Front-end Services

A value of `1` means the service is up and `0` means it is down.

| **Metric** | **Labels** | **Description** |
|---|---|---|
| `opennebula_oned_state` | `one_server_fqdn` | OpenNebula `oned` service state 0:down 1:up |
| `opennebula_scheduler_state` | `one_server_fqdn` | OpenNebula scheduler driver state 0:down 1:up |
| `opennebula_flow_state` | `one_server_fqdn` | OneFlow service state 0:down 1:up |
| `opennebula_hem_state` | `one_server_fqdn` | OpenNebula hook manager service state 0:down 1:up |
| `opennebula_gate_state` | `one_server_fqdn` | OneGate service state 0:down 1:up |
| `opennebula_fireedge_state` | `one_server_fqdn` | OpenNebula FireEdge service state 0:down 1:up |

### High Availability

The exporter reports its own leadership state and counts the servers returned by the zone pool.

| **Metric** | **Labels** | **Description** |
|---|---|---|
| `opennebula_ha_is_leader` | `one_server_fqdn` | This server is RAFT leader (1) or not (0) |
| `opennebula_ha_error_members` | `one_server_fqdn` | Number of HA members with failed or unexpected RAFT state |
| `opennebula_ha_members` | `one_server_fqdn` | Total number of HA members reported by zone pool |

### Hosts

| **Metric** | **Labels** | **Description** |
|---|---|---|
| `opennebula_host_total` | — | Total number of hosts defined in OpenNebula |
| `opennebula_host_state` | `one_host_id` | Host state 0:init 2:monitored 3:error 4:disabled 8:offline |
| `opennebula_host_mem_total_bytes` | `one_host_id` | Total memory capacity |
| `opennebula_host_mem_maximum_bytes` | `one_host_id` | Total memory capacity considering overcommitment |
| `opennebula_host_mem_usage_bytes` | `one_host_id` | Total memory capacity allocated to VMs |
| `opennebula_host_cpu_total_ratio` | `one_host_id` | Total CPU capacity |
| `opennebula_host_cpu_maximum_ratio` | `one_host_id` | Total CPU capacity considering overcommitment |
| `opennebula_host_cpu_usage_ratio` | `one_host_id` | Total CPU capacity allocated to VMs |
| `opennebula_host_vms` | `one_host_id` | Number of VMs allocated to the host |

### Datastores

| **Metric** | **Labels** | **Description** |
|---|---|---|
| `opennebula_datastore_total` | — | Total number of datastores defined in OpenNebula |
| `opennebula_datastore_total_bytes` | `one_datastore_id`, `one_datastore_type`, `one_datastore_name` | Total capacity of the datastore |
| `opennebula_datastore_used_bytes` | `one_datastore_id`, `one_datastore_type`, `one_datastore_name` | Capacity being used in the datastore |
| `opennebula_datastore_free_bytes` | `one_datastore_id`, `one_datastore_type`, `one_datastore_name` | Available capacity in the datastore |
| `opennebula_datastore_images` | `one_datastore_id`, `one_datastore_type`, `one_datastore_name` | Number of images stored in the datastore |

### Virtual Machines

| **Metric** | **Labels** | **Description** |
|---|---|---|
| `opennebula_vm_total` | — | Total number of VMs defined in OpenNebula |
| `opennebula_vm_host_id` | `one_vm_id` | Host ID where the VM is allocated |
| `opennebula_vm_state` | `one_vm_id` | VM state 0:init 1:pending 2:hold 3:active 4:stopped 5:suspended 6:done 8:poweroff 9:undeployed 10:cloning |
| `opennebula_vm_lcm_state` | `one_vm_id` | VM LCM state, only relevant for state 3 (active) |
| `opennebula_vm_mem_total_bytes` | `one_vm_id` | Total memory capacity |
| `opennebula_vm_cpu_ratio` | `one_vm_id` | Total CPU capacity requested by the VM |
| `opennebula_vm_cpu_vcpus` | `one_vm_id` | Total number of virtual CPUs |
| `opennebula_vm_disks` | `one_vm_id` | Total number of disks |
| `opennebula_vm_disk_size_bytes` | `one_vm_id`, `disk_id` | Size of the VM disk |
| `opennebula_vm_nics` | `one_vm_id` | Total number of network interfaces |

### Virtual Networks

| **Metric** | **Labels** | **Description** |
|---|---|---|
| `opennebula_vnet_free_lease_ratio` | `vnet_id`, `vnet_name`, `ar_id` | Fraction of leases available in the address range |

### VM Backup and Restore

The backup and restore hooks record operation results in `/var/lib/one/state.json`. The exporter exposes metrics for a VM after the corresponding hook records an event. To configure the hooks and verify the metrics, see [Backup and Restore Metric Hooks](../alert-catalog/#backup-and-restore-metric-hooks).

| **Metric** | **Labels** | **Description** |
|---|---|---|
| `opennebula_vm_backup_last_status` | `one_vm_id`, `one_vm_name` | Last backup result for VM (1=success, 0=failed) |
| `opennebula_vm_backup_last_timestamp` | `one_vm_id`, `one_vm_name` | Unix timestamp of last backup event for VM |
| `opennebula_vm_restore_last_status` | `one_vm_id`, `one_vm_name` | Last restore result for VM (1=success, 0=failed) |
| `opennebula_vm_restore_last_timestamp` | `one_vm_id`, `one_vm_name` | Unix timestamp of last restore event for VM |

## Libvirt Exporter

The KVM Host exporter listens on port `9926`. Domain metrics are gauges, including cumulative CPU and I/O measurements. Each domain series carries `domain` and `one_vm_id`. Setting `ONE_PROMETHEUS_VM_NAMES` also enables `one_vm_name`. The tables list any additional labels. Available samples depend on the statistics that libvirt returns for the domain.

### Domain State

| **Metric** | **Additional labels** | **Description** |
|---|---|---|
| `opennebula_libvirt_state` | `reason` | State of the domain 0:no_state, 1:running, 2:blocked, 3:paused, 4:shutdown, 5:shutoff, 6:crashed, 7:suspended (PM) |

### CPU

| **Metric** | **Additional labels** | **Description** |
|---|---|---|
| `opennebula_libvirt_cpu_seconds_total` | — | Total CPU time used by the domain |
| `opennebula_libvirt_cpu_system_seconds_total` | — | System CPU time used by the domain |
| `opennebula_libvirt_cpu_user_seconds_total` | — | User CPU time used by the domain |

### Memory

| **Metric** | **Additional labels** | **Description** |
|---|---|---|
| `opennebula_libvirt_memory_total_bytes` | — | Total memory currently used by the domain |
| `opennebula_libvirt_memory_maximum_bytes` | — | Maximum balloon size reported for the domain |
| `opennebula_libvirt_memory_swapin_bytes_total` | — | Amount of data read from swap space |
| `opennebula_libvirt_memory_swapout_bytes_total` | — | Amount of data written out to swap space |
| `opennebula_libvirt_memory_unsed_bytes` | — | Amount of memory left unused by the system |
| `opennebula_libvirt_memory_available_bytes` | — | Amount of usable memory as seen by the domain |
| `opennebula_libvirt_memory_rss_bytes` | — | Resident set size of the running domain |

### Virtual CPUs

| **Metric** | **Additional labels** | **Description** |
|---|---|---|
| `opennebula_libvirt_vcpu_online` | — | Current number of online virtual CPUs |
| `opennebula_libvirt_vcpu_maximum` | — | Maximum number of online virtual CPUs |
| `opennebula_libvirt_vcpu_state` | `vcpu` | State of the virtual CPU 0:offline, 1:running, 2:blocked |
| `opennebula_libvirt_vcpu_time_seconds_total` | `vcpu` | CPU time consumed by this vCPU |
| `opennebula_libvirt_vcpu_wait_seconds_total` | `vcpu` | Time the vCPU wants to run, but the host scheduler has something else running ahead of it |
| `opennebula_libvirt_vcpu_delay_seconds_total` | `vcpu` | Cumulative time the vCPU thread waited in the host runqueue, in seconds |

### Network Interfaces

| **Metric** | **Additional labels** | **Description** |
|---|---|---|
| `opennebula_libvirt_net_devices` | — | Total number of network interfaces on this domain |
| `opennebula_libvirt_net_rx_total_bytes` | `vnic`, `device` | Total bytes received by the vNIC |
| `opennebula_libvirt_net_rx_packets` | `vnic`, `device` | Total number of packets received by the vNIC |
| `opennebula_libvirt_net_rx_errors` | `vnic`, `device` | Total number of receive errors |
| `opennebula_libvirt_net_rx_drops` | `vnic`, `device` | Total number of receive packets dropped by the vNIC |
| `opennebula_libvirt_net_tx_total_bytes` | `vnic`, `device` | Total bytes transmitted by the vNIC |
| `opennebula_libvirt_net_tx_packets` | `vnic`, `device` | Total number of packets transmitted by the vNIC |
| `opennebula_libvirt_net_tx_errors` | `vnic`, `device` | Total number of transmission errors |
| `opennebula_libvirt_net_tx_drops` | `vnic`, `device` | Total number of transmit packets dropped by the vNIC |

### Block Devices

| **Metric** | **Additional labels** | **Description** |
|---|---|---|
| `opennebula_libvirt_block_devices` | — | Total number of block devices on this domain |
| `opennebula_libvirt_block_rd_requests` | `disk`, `device` | Total number of read requests |
| `opennebula_libvirt_block_rd_bytes` | `disk`, `device` | Total number of read bytes |
| `opennebula_libvirt_block_rd_time_seconds` | `disk`, `device` | Total time spent on reads |
| `opennebula_libvirt_block_wr_requests` | `disk`, `device` | Total number of write requests |
| `opennebula_libvirt_block_wr_bytes` | `disk`, `device` | Total number of written bytes |
| `opennebula_libvirt_block_wr_time_seconds` | `disk`, `device` | Total time spent on writes |
| `opennebula_libvirt_block_virtual_bytes` | `disk`, `device` | Virtual size of the device |
| `opennebula_libvirt_block_physical_bytes` | `disk`, `device` | Physical size of the container of the backing image |

### Exporter Health

`opennebula_libvirt_daemon_up` is a gauge. A value of `1` means the exporter successfully ran `virsh domstats` and `0` means the command failed. The exporter also exposes the Rack middleware metrics `opennebula_libvirt_requests_total` (counter), `opennebula_libvirt_request_duration_seconds` (histogram), and `opennebula_libvirt_exceptions_total` (counter).

To inspect the names, types, and labels available in your installation, run the first command on a Front-end and the second on a KVM Host.

```shell
curl -fsS http://localhost:9925/metrics
curl -fsS http://localhost:9926/metrics
```

## Optional Exporters

The [optional OpenNebula sub-packages]({{% relref "install.md#optional-exporters" %}}) ship upstream Prometheus exporters. Each upstream project maintains its metric reference.

| **Sub-package** | **Metric prefixes** | **Default port** | **Upstream reference** |
|---|---|---|---|
| `opennebula-prometheus-ovs` | `ovs_*` | `9475` | [Liquescent-Development/ovs_exporter](https://github.com/Liquescent-Development/ovs_exporter) |
| `opennebula-prometheus-mysql` | `mysql_*`, `mysqld_*` | `9104` | [prometheus/mysqld_exporter](https://github.com/prometheus/mysqld_exporter) |
| `opennebula-prometheus-smartctl` | `smartctl_*` | `9633` | [prometheus-community/smartctl_exporter](https://github.com/prometheus-community/smartctl_exporter) |
| `opennebula-prometheus-lvm` | `lvm_*` | `9845` | [hansmi/prometheus-lvm-exporter](https://github.com/hansmi/prometheus-lvm-exporter) |

Query the running exporter's `/metrics` endpoint to see which metric families your installation exposes. For example, run this on a Host running the OVS exporter to list metric descriptions and types.

```shell
curl -fsS http://localhost:9475/metrics | grep -E '^# (HELP|TYPE) ovs_'
```

Use the port and prefixes in the table to check another exporter. To inspect sample values and their labels, read the full response without the filter.
