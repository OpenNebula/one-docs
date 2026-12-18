---
title: "Grafana Visualization"
linkTitle: "Grafana"
description:
categories:
pageintoc: ""
tags:
weight: "4"
---

<a id="monitor-alert-grafana"></a>

<!--# Grafana Visualization -->

## Requirements

Start with a running Grafana service and a Prometheus instance that is collecting OpenNebula metrics. See the [Grafana installation guide](https://grafana.com/docs/grafana/latest/setup-grafana/installation/) and the [OpenNebula Prometheus installation guide]({{% relref "install.md#monitor-alert-installation" %}}).

Grafana queries Prometheus from the Grafana server. On a standalone Front-end with both services installed, use `http://localhost:9090` as the data source URL. If Prometheus runs on a separate server, use its hostname or IP address.

## Grafana with Highly Available OpenNebula Front-ends

When each Front-end runs Prometheus and the OpenNebula virtual IP (VIP) follows the leader, choose the configuration that matches where Grafana runs.

| **Grafana deployment** | **Address users open** | **Prometheus data source URL in Grafana** |
|-------------------|--------------------|---------------------------------------|
| One Grafana instance on every Front-end | `http://<VIP>:3000` | `http://localhost:9090` on each Front-end |
| One Grafana instance on a separate server | The Grafana server's own URL | `http://<VIP>:9090` |

**Grafana on every Front-end.** Provision the same data source and dashboards on each instance and make Grafana reachable through the VIP. After failover, users open the same URL and reach Grafana on the new leader. That instance queries its local Prometheus. Each Grafana instance has its own local state in this setup.

**Single Grafana server.** Users continue to access the same Grafana instance. When the VIP moves, its data source queries Prometheus on the new leader. The availability of the Grafana server itself is independent of OpenNebula failover.

These deployments use OpenNebula Front-end failover. For application-level HA with a shared Grafana database, see the [Grafana high availability guide](https://grafana.com/docs/grafana/latest/setup-grafana/set-up-for-high-availability/).

<a id="grafana-dashboards"></a>

## Import the Dashboards

The OpenNebula Prometheus package provides three dashboards under `/usr/share/one/grafana/dashboards/`:

| **Dashboard** | **File** | **What it shows** |
|-----------|------|---------------|
| OpenNebula | `opennebula.json` | Overall cloud status |
| Hosts | `hosts.json` | Metrics for the selected OpenNebula Host |
| Virtual Machine | `vms.json` | Metrics for the selected VM |

To import dashboards in the Grafana UI, [add a Prometheus data source](https://grafana.com/docs/grafana/latest/datasources/prometheus/configure/) using the URL for your deployment. The examples on this page use a data source named `prometheus`.

In **Dashboards -> New -> Import dashboard**, upload a JSON file from the table or paste its contents. Repeat for the other dashboards. For file-based setup, see [Provision the Data Source and Dashboards](#provision-the-data-source-and-dashboards).

The Hosts and Virtual Machine dashboards select resources by ID using `one_host_id` and `one_vm_id`. To customize the selectors in an imported dashboard, open **Dashboard settings -> Variables**.

![grafana-dashboard](/images/grafana-dashboard.png)

<a id="grafana-provisioning"></a>

## Provision the Data Source and Dashboards

Apply the following provisioning files as root on each server that runs Grafana. The example uses a local Prometheus instance. For a single Grafana server monitoring an HA deployment, replace `http://localhost:9090` with the Prometheus VIP URL.

```shell
mkdir -p /etc/grafana/provisioning/datasources/
cat >/etc/grafana/provisioning/datasources/prometheus.yml <<'EOF'
apiVersion: 1
datasources:
- name: prometheus
  type: prometheus
  access: proxy
  url: http://localhost:9090
  isDefault: true
  editable: false
EOF
```

If Grafana runs on a separate server, copy the three dashboard JSON files from `/usr/share/one/grafana/dashboards/` on the Front-end to the same directory on the Grafana server. Create the following provider on the Grafana server to load the dashboards into the **ONE** folder.

```shell
mkdir -p /etc/grafana/provisioning/dashboards/
cat >/etc/grafana/provisioning/dashboards/opennebula.yml <<'EOF'
apiVersion: 1
providers:
- name: opennebula
  type: file
  folder: ONE
  options: { path: /usr/share/one/grafana/dashboards/ }
EOF
```

To apply the provisioning configuration, restart Grafana.

```shell
systemctl restart grafana-server.service
```

## Verify the Dashboards

1. In Grafana, open **Explore**, select your Prometheus data source and switch the query editor to **Code**.
2. Run `opennebula_host_total`. The value gives the number of Hosts registered in OpenNebula. If the data source reports a connection error, check its URL from the Grafana server. If the query succeeds but returns no data, open Prometheus **Targets** and check the `opennebula_exporter` job.
3. Open the **OpenNebula** dashboard. For file-based provisioning, look under **Dashboards -> ONE**.
4. Open **Hosts**, select a Host ID, and verify that the panels show metrics for that Host.
5. Open **Virtual Machine**, select the ID of a monitored VM, and verify that the panels show metrics for that VM.

For more provisioning options, see the [Grafana provisioning reference](https://grafana.com/docs/grafana/latest/administration/provisioning/).
