---
title: "Overview"

description:
categories:
pageintoc: ""
tags:
weight: "1"
---

<a id="monitor-alert-prom-overview"></a>

<!--# Observability with Prometheus and Grafana -->

[Prometheus](https://prometheus.io/) collects metrics from exporters and evaluates alerting rules. Alertmanager groups alerts and routes notifications to receivers. [Grafana](https://grafana.com/) queries Prometheus to display metrics for the OpenNebula cloud, its Hosts, and its VMs.

The opennebula-prometheus package includes Prometheus, Alertmanager, default alerting rules, and Grafana dashboards. Install Grafana separately or use OneDeploy to install and configure it on the servers you select in the inventory.

The opennebula-prometheus-kvm package provides three exporters:

- The **OpenNebula exporter** reports cloud metrics from the Front-end.
- The **libvirt exporter** reports metrics for VMs running on each KVM Host.
- **Node Exporter** reports operating system and hardware metrics from Front-ends and Hosts.

Additionally, four **optional** exporter sub-packages are shipped to cover deployment-specific telemetry:

> - **OVS Exporter** for Open vSwitch metrics on Hosts using OVS networking.
> - **MySQL Exporter** for MariaDB/MySQL server metrics on Front-ends using the MySQL backend.
> - **SMART Exporter** for S.M.A.R.T. disk health on Hosts (or any machine with physical disks).
> - **LVM Exporter** for LVM physical-volume / volume-group / logical-volume metrics on Hosts using LVM-backed datastores.

## Installation Options

Choose an installation method based on how you deploy your OpenNebula cloud.

**Manual installation.** Start with a running OpenNebula cloud with a Front-end and at least one KVM Host. Install the Prometheus integration packages on those machines and select the optional exporters you need. You can run the `patch_datasources.rb` script to detect running optional exporters and add their scrape configurations. See [Installation and Configuration]({{% relref "product/cloud_system_administration/prometheus/install.md#monitor-alert-installation" %}}).

If you are preparing a new cloud for manual installation, first follow [Front-end Installation]({{% relref "software/installation_process/frontend_installation/frontend_install.md" %}}).

Then add a host using [KVM Node Installation]({{% relref "software/installation_process/cluster_installation/kvm_node_installation.md" %}}).

**OneDeploy installation.** For a new cloud, start with clean Front-end and KVM Hosts. Enable monitoring in the inventory before you deploy the cloud. The inventory also controls exporter placement, rule files, and Alertmanager routing. See [Observability with OneDeploy]({{% relref "product/cloud_system_administration/prometheus/onedeploy.md" %}}).

## How Should I Read This Chapter

To visualize OpenNebula metrics, see [Grafana]({{% relref "product/cloud_system_administration/prometheus/grafana.md#monitor-alert-grafana" %}}).

To route alerts and verify delivery, see [Configure Alertmanager]({{% relref "product/cloud_system_administration/prometheus/alerts.md#monitor-alert-alertmanager" %}}).

To look up alert conditions and recommended actions, see the [Alert Catalog]({{% relref "product/cloud_system_administration/prometheus/alert-catalog.md" %}}).

To look up metric names and labels, see [Exporter Metrics]({{% relref "product/cloud_system_administration/prometheus/metrics.md#monitor-alert-metrics" %}}).

## Hypervisor Compatibility

These guides are compatible with the KVM hypervisor.
