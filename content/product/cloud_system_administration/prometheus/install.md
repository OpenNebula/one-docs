---
title: "Installation and Configuration"

description:
categories:
pageintoc: ""
tags:
weight: "2"
---

<a id="monitor-alert-installation"></a>

<!--# Installation and Configuration -->

To install the observability stack with Ansible, see [Observability with OneDeploy]({{% relref "onedeploy" %}}). This guide shows how to install and configure the Prometheus integration manually using packages from the [OpenNebula software repositories]({{% relref "software/installation_process/frontend_installation/opennebula_repository_configuration" %}}). Run package installation and service management commands as root.

## Step 1. Verify the OpenNebula Repositories [Front-end, Hosts]

Verify that the OpenNebula software repositories are configured on the Front-end and each KVM Host. If you need to configure them, follow the [OpenNebula Repositories]({{% relref "software/installation_process/frontend_installation/opennebula_repository_configuration" %}}) guide.

## Step 2. Install Front-end Packages [Front-end]

On the Front-end, install the Prometheus and Prometheus-KVM packages. The Prometheus package provides the following components.

- The [Prometheus monitoring system binary](https://github.com/prometheus/prometheus).
- The [Prometheus Alertmanager binary](https://github.com/prometheus/alertmanager).

The Prometheus-KVM package provides three exporters. On the Front-end, use the OpenNebula exporter and Node Exporter.

- The OpenNebula exporter.
- The OpenNebula libvirt exporter (unused on Front-ends).
- The [Prometheus Node Exporter binary](https://github.com/prometheus/node_exporter/blob/master/LICENSE).

OpenNebula distributes these binaries under the Apache License 2.0. See the licenses for [Prometheus](https://github.com/prometheus/prometheus/blob/main/LICENSE), [Alertmanager](https://github.com/prometheus/alertmanager/blob/main/LICENSE), and [Node Exporter](https://github.com/prometheus/node_exporter/blob/master/LICENSE).

If you already run Prometheus or Alertmanager, you can continue using your existing instances.

**RPM-based distributions (AlmaLinux, RHEL)**

```shell
yum -y install opennebula-prometheus opennebula-prometheus-kvm
```

**Debian-based distributions (Ubuntu, Debian)**

```shell
apt -y install opennebula-prometheus opennebula-prometheus-kvm
```

**SLES/openSUSE**

```shell
zypper install opennebula-prometheus opennebula-prometheus-kvm
```

## Step 3. Install KVM Host Packages [Hosts]

Install the Prometheus-KVM package on each KVM Host. The package includes the following exporters.

- The OpenNebula exporter (unused on KVM Hosts).
- The OpenNebula libvirt exporter.
- The [Prometheus Node Exporter binary](https://github.com/prometheus/node_exporter/blob/master/LICENSE).

OpenNebula distributes Node Exporter under the [Apache License 2.0](https://github.com/prometheus/node_exporter/blob/master/LICENSE).

If you already run Node Exporter on a Host, you can continue using that instance.

**RPM-based distributions (AlmaLinux, RHEL)**

```shell
yum -y install opennebula-prometheus-kvm
```

**Debian-based distributions (Ubuntu, Debian)**

```shell
apt -y install opennebula-prometheus-kvm
```

**SLES/openSUSE**

```shell
zypper install opennebula-prometheus-kvm
```

## Step 4. Configure Prometheus [Front-end]

The OpenNebula Prometheus package includes `patch_datasources.rb` to populate two lists in `/etc/one/prometheus/prometheus.yml`: the exporter endpoints Prometheus scrapes and the Alertmanager endpoints to which it sends alerts. Alertmanager notification routes and receivers are configured separately in `/etc/one/alertmanager/alertmanager.yml`.

{{< alert title="Note" type="info" >}}
Running the script is optional. To manage these lists manually, edit `scrape_configs` and `alerting.alertmanagers` in `prometheus.yml` as described in the [Prometheus configuration reference](https://prometheus.io/docs/prometheus/latest/configuration/configuration/). Then continue with Step 5.
{{< /alert >}}

Before running the script, verify that `onehost list` includes all the Hosts you want to monitor.

```shell
onehost list
```

```default
ID NAME                          CLUSTER    TVM      ALLOCATED_CPU      ALLOCATED_MEM STAT
 1 kvm-local-uimw3-2.test        default      0       0 / 100 (0%)     0K / 1.2G (0%) on
 0 kvm-local-uimw3-1.test        default      0       0 / 100 (0%)     0K / 1.2G (0%) on
```

To generate `/etc/one/prometheus/prometheus.yml`, run the script as `root` or `oneadmin`.

```shell
/usr/share/one/prometheus/patch_datasources.rb
```

The script connects to OpenNebula as oneadmin. Check that the generated configuration includes the expected exporter and Alertmanager endpoints.

```shell
cat /etc/one/prometheus/prometheus.yml
```

```default

---
global:
  scrape_interval: 15s
  evaluation_interval: 15s

alerting:
  alertmanagers:
  - static_configs:
    - targets:
      - 127.0.0.1:9093

rule_files:
- rules.yml

scrape_configs:
- job_name: prometheus
  static_configs:
  - targets:
    - 127.0.0.1:9090
- job_name: opennebula_exporter
  static_configs:
  - targets:
    - 127.0.0.1:9925
- job_name: node_exporter
  static_configs:
  - targets:
    - 127.0.0.1:9100
  - targets:
    - kvm-local-uimw3-2.test:9100
    labels:
      one_host_id: '1'
  - targets:
    - kvm-local-uimw3-1.test:9100
    labels:
      one_host_id: '0'
- job_name: libvirt_exporter
  static_configs:
  - targets:
    - kvm-local-uimw3-2.test:9926
    labels:
      one_host_id: '1'
  - targets:
    - kvm-local-uimw3-1.test:9926
    labels:
      one_host_id: '0'
```

You can adjust scrape intervals or other configuration attributes in this file.

{{< alert title="Note" type="info" >}}
When the Host inventory changes, you can re-run the script. It backs up `prometheus.yml` before writing and replaces the Alertmanager target list and any scrape jobs it regenerates. Review manual changes to those entries before running it again.
{{< /alert >}}

## Step 5. Start the Prometheus Service [Front-end]

Review the Prometheus startup options in the systemd unit file at `/usr/lib/systemd/system/opennebula-prometheus.service`. To list the available flags, run `prometheus -h`.

After adjusting any options your deployment requires, enable and start Prometheus.

```shell
systemctl enable --now opennebula-prometheus.service
```

Enable and start the OpenNebula exporter and Node Exporter.

```shell
systemctl enable --now opennebula-exporter.service opennebula-node-exporter.service
```

Verify that Prometheus and both exporters are listening on the Front-end.

```shell
ss -tapn | grep 'LISTEN.*\(9925\|9100\|9090\)'
```

```default
LISTEN    0      100          0.0.0.0:9925       0.0.0.0:*     users:(("ruby",pid=32402,fd=7))
LISTEN    0      4096               *:9090             *:*     users:(("prometheus",pid=35494,fd=7))
LISTEN    0      4096               *:9100             *:*     users:(("node_exporter",pid=32507,fd=3))
```

Check that the OpenNebula exporter returns Host metrics.

```shell
curl http://localhost:9925/metrics
```

```default
# TYPE opennebula_host_total gauge
# HELP opennebula_host_total Total number of hosts defined in OpenNebula
opennebula_host_total 2.0
# TYPE opennebula_host_state gauge
# HELP opennebula_host_state Host state 0:init 2:monitored 3:error 4:disabled 8:offline
opennebula_host_state{one_host_id="1"} 2.0
opennebula_host_state{one_host_id="0"} 2.0
```

## Step 6. Start Node Exporter and the Libvirt Exporter [Host]

On each KVM Host, enable and start Node Exporter and the libvirt exporter.

```shell
systemctl enable --now opennebula-libvirt-exporter.service opennebula-node-exporter.service
```

Verify that the libvirt exporter and Node Exporter are listening on ports 9926 and 9100, respectively.

```shell
ss -tapn | grep 'LISTEN.*\(9926\|9100\)'
```

```default
LISTEN    0      100          0.0.0.0:9926       0.0.0.0:*     users:(("ruby",pid=38851,fd=7))
LISTEN    0      4096               *:9100             *:*     users:(("node_exporter",pid=38884,fd=3))
```

Check that the libvirt exporter returns metrics.

```shell
curl localhost:9926/metrics
```

```default
# TYPE opennebula_libvirt_requests_total counter
# HELP opennebula_libvirt_requests_total The total number of HTTP requests handled by the Rack application.
opennebula_libvirt_requests_total{code="200",method="get",path="/metrics"} 18.0
...
# TYPE opennebula_libvirt_daemon_up gauge
# HELP opennebula_libvirt_daemon_up State of the libvirt daemon 0:down 1:up
opennebula_libvirt_daemon_up 1.0
```

### Verify Collection from Prometheus

After the first scrape, open `http://<prometheus-host>:9090/targets` in a browser and check that each KVM Host has a `libvirt_exporter` target marked **UP**. In the Prometheus query interface, run `opennebula_libvirt_daemon_up{job="libvirt_exporter"}`. You can also run the query from the Front-end.

```shell
curl -fsSG 'http://localhost:9090/api/v1/query' \
  --data-urlencode 'query=opennebula_libvirt_daemon_up{job="libvirt_exporter"}'
```

Expect one result per monitored KVM Host with a value of `1`. Check the `instance` labels against your Host list. A missing result means Prometheus has no current sample for that Host; a value of `0` means the exporter reported the libvirt daemon as down.

<a id="monitor-alert-extra-exporters"></a>

## Optional Exporters

Install optional exporters on the Hosts or Front-ends that run the corresponding subsystem. You can install each package independently.

| **Sub-package** | **systemd service** | **Where to install** | **Default port** | **Requirements** | **Upstream** |
|-------------|-----------------|--------------------|--------------|--------------|--------------------------------------------------------------------------------|
| `opennebula-prometheus-ovs` | `opennebula-ovs-exporter.service` | KVM Hosts with OVS | 9475         | Open vSwitch daemon running (v3.6) | [Liquescent-Development/ovs_exporter](https://github.com/Liquescent-Development/ovs_exporter) |
| `opennebula-prometheus-mysql` | `opennebula-mysql-exporter.service` | Front-end with MySQL/MariaDB | 9104         | -            | [prometheus/mysqld_exporter](https://github.com/prometheus/mysqld_exporter)    |
| `opennebula-prometheus-smartctl` | `opennebula-smartctl-exporter.service` | Hosts with physical disks | 9633         | `smartmontools` (>= 7.0) installed; elevated/disk group permissions | [prometheus-community/smartctl_exporter](https://github.com/prometheus-community/smartctl_exporter) |
| `opennebula-prometheus-lvm` | `opennebula-lvm-exporter.service` | Hosts using LVM    | 9845         | -            | [hansmi/prometheus-lvm-exporter](https://github.com/hansmi/prometheus-lvm-exporter) |

OpenNebula distributes the prebuilt upstream binaries under their respective licenses.

For example, to install the SMART exporter on a Host with physical disks, run the command for your distribution. For another exporter, use the package and service names in the table above.

**RPM-based distributions (AlmaLinux, RHEL)**

```shell
yum -y install opennebula-prometheus-smartctl
```

**Debian-based distributions (Ubuntu, Debian)**

```shell
apt -y install opennebula-prometheus-smartctl
```

**SLES/openSUSE**

```shell
zypper install opennebula-prometheus-smartctl
```

Each package installs the exporter binary, a systemd unit, and runtime hardening (e.g. file capabilities for `ovs_exporter`, `disk` group membership for `smartctl_exporter`). After installing the SMART exporter, enable and start its service.

```shell
systemctl enable --now opennebula-smartctl-exporter.service
```

The MySQL exporter reads database credentials from `/var/lib/one/.my.cnf`. Set the file owner to `oneadmin` and the permissions to `0600`.

```ini
[client]
user=<db_user>
password=<db_password>
```

### Add Exporters to Prometheus

If you use automatic target configuration, re-run `patch_datasources.rb` on the Front-end after starting the new exporter.

```shell
/usr/share/one/prometheus/patch_datasources.rb
systemctl restart opennebula-prometheus
```

The script probes the OVS, SMART and LVM exporter ports on Hosts returned by `onehost list`. For MySQL it probes the Zone servers and the local Front-end. It adds reachable endpoints to the corresponding scrape jobs in `/etc/one/prometheus/prometheus.yml`. If you manage targets manually, add the exporter endpoint to your scrape configuration and reload or restart Prometheus.

<a id="monitor-alert-existing"></a>

## Use an Existing Prometheus Installation

If you already run Prometheus, adapt Steps 4 through 6 to use your existing instance.

- In Step 4, run `/usr/share/one/prometheus/patch_datasources.rb` and copy the generated scrape jobs into your existing Prometheus configuration.
- In Step 5, enable and start the OpenNebula exporter. Skip the command that starts the packaged Prometheus service.
- In Step 6, if Node Exporter already runs on your KVM Hosts, enable and start only the OpenNebula libvirt exporter.

<a id="monitor-alert-ha"></a>

## Configure Prometheus for High Availability

For details about configuring high availability, see [OpenNebula Front-end HA]({{% relref "product/control_plane_configuration/high_availability/frontend_ha.md#frontend-ha-setup" %}}).

The following example uses three Front-ends and two KVM Hosts. To list the Front-ends and Hosts in your deployment, run the following commands.

```shell
onezone show 0
```

```default
ZONE 0 INFORMATION
ID                : 0
NAME              : OpenNebula
STATE             : ENABLED

ZONE SERVERS
ID NAME            ENDPOINT
 0 Node-1          http://192.168.150.1:2633/RPC2
 1 Node-2          http://192.168.150.2:2633/RPC2
 2 Node-3          http://192.168.150.3:2633/RPC2

HA & FEDERATION SYNC STATUS
ID NAME            STATE      TERM       INDEX      COMMIT     VOTE  FED_INDEX
 0 Node-1          follower   26         13719      13719      2     -1
 1 Node-2          follower   26         13719      13719      -1    -1
 2 Node-3          leader     26         13719      13719      2     -1

ZONE TEMPLATE
ENDPOINT="http://localhost:2633/RPC2"
```

```shell
onehost list
```

```default
ID NAME                CLUSTER  TVM   ALLOCATED_CPU      ALLOCATED_MEM  STAT
1 kvm-ha-xqhnt-5.test  default    2  20 / 100 (20%)  192M / 1.4G (13%)  on
0 kvm-ha-xqhnt-4.test  default    1  10 / 100 (10%)   96M / 1.4G (6%)   on
```

In this example, running `/usr/share/one/prometheus/patch_datasources.rb` on the Front-end at 192.168.150.1 produces the following configuration.

```yaml
---
global:
  scrape_interval: 15s
  evaluation_interval: 15s

alerting:
  alertmanagers:
  - static_configs:
    - targets:
      - 192.168.150.2:9093
      - 192.168.150.3:9093
      - 192.168.150.1:9093

rule_files:
- rules.yml

scrape_configs:
- job_name: prometheus
  static_configs:
  - targets:
    - localhost:9090
- job_name: opennebula_exporter
  static_configs:
  - targets:
    - 192.168.150.1:9925
- job_name: node_exporter
  static_configs:
  - targets:
    - 192.168.150.2:9100
    - 192.168.150.3:9100
    - 192.168.150.1:9100
  - targets:
    - kvm-ha-xqhnt-5.test:9100
    labels:
      one_host_id: '1'
  - targets:
    - kvm-ha-xqhnt-4.test:9100
    labels:
      one_host_id: '0'
- job_name: libvirt_exporter
  static_configs:
  - targets:
    - kvm-ha-xqhnt-5.test:9926
    labels:
      one_host_id: '1'
  - targets:
    - kvm-ha-xqhnt-4.test:9926
    labels:
      one_host_id: '0'
```

The scrape jobs include all three Front-ends and both KVM Hosts. The alerting configuration sends alerts to all three Alertmanager instances.

```yaml
alerting:
  alertmanagers:
  - static_configs:
    - targets:
      - 192.168.150.2:9093
      - 192.168.150.3:9093
      - 192.168.150.1:9093
```

**Important.** On every Front-end, configure, enable, and start `opennebula-prometheus`, `opennebula-alertmanager`, `opennebula-node-exporter`, and `opennebula-exporter`.

To configure and verify the cluster that deduplicates notifications, see [Configure Alertmanager for High Availability](../alerts/#monitor-alert-alertmanager-ha).
