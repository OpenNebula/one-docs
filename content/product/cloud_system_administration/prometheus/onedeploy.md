---
title: "Observability with OneDeploy"
description: "Deploy and configure the OpenNebula observability stack from a OneDeploy inventory."
weight: "7"
---

OneDeploy can deploy Prometheus, exporters, Alertmanager, and Grafana alongside OpenNebula. Enable monitoring in the inventory when you deploy a new cloud, and use the same inventory to define how the stack runs.

For an existing cloud originally deployed with OneDeploy, you can enable monitoring in the inventory and rerun the deployment playbook if the infrastructure and configuration still match the original deployment. For an existing production cloud, we recommend configuring the stack manually or through your existing automation. See the [OneDeploy Wiki](https://github.com/OpenNebula/one-deploy/wiki) and the [manual installation guide](../install/#monitor-alert-installation).

## Configure the Stack

- **Exporters.** Choose which exporters to deploy, which hosts run them, and which labels Prometheus attaches to their scrape targets.
- **Prometheus.** Use the configuration generated from the inventory or supply a complete configuration as a [YAML file](https://github.com/OpenNebula/one-deploy/blob/master/inventory/prometheus/prometheus.yml) or a [Jinja template](https://github.com/OpenNebula/one-deploy/blob/master/inventory/prometheus/prometheus.yml.j2).
- **Rules.** Customize the alerting rules and add your own recording rules. You can keep separate files for each subsystem. See the [Alert Catalog](../alert-catalog/) and the [example rule files](https://github.com/OpenNebula/one-deploy/tree/master/inventory/prometheus/rules).
- **Grafana.** Choose which hosts run Grafana and let OneDeploy provision its Prometheus data source. You can place Grafana on the Front-ends or on a dedicated host. See [Grafana](../grafana/#monitor-alert-grafana).
- **Alertmanager.** Configure routing and send notifications to an external receiver, such as a webhook. You can also point Prometheus to an existing Alertmanager instance in your Prometheus configuration. See [Alertmanager](../alerts/#monitor-alert-alertmanager).

## Adapt the Example Inventory

Use the [HA observability inventory](https://github.com/OpenNebula/one-deploy/blob/master/inventory/observability.yml) as a starting point. Select the exporters for your Hosts and choose where Grafana runs. For example, enable the OVS exporter on KVM Hosts that use Open vSwitch and the SMART exporter on Hosts with physical disks.

The example loads the packaged Prometheus rules alongside additional rule files grouped by subsystem. Keep the files that apply to your deployment and update the Prometheus configuration to match. To receive notifications, add an integration to the Alertmanager receiver for the route you want to use.
