---
title: "Alert Catalog"
description: "Look up OpenNebula monitoring alerts by name, check their firing conditions, and find the recommended operator action."
weight: "6"
---

The rules below are additional rules you can deploy for your cloud. Expand a rule to see its expression (`expr`), firing delay (`for`) and notification details. Open **Prometheus rule group (YAML)** to copy a single-rule group under the `groups:` key in a rule file. If the file already contains a group with that name, add the alert under that group’s `rules:` list. Placeholders such as `{{ $labels.instance }}` are filled in by Prometheus when the alert fires. See [Alertmanager]({{% relref "alerts.md#monitor-alert-rules" %}}) for instructions on loading rule files.

For the default alerts shipped with OpenNebula Prometheus, see [Packaged alerting rules](#packaged-alerting-rules).

## Exporter Availability

{{< alert-catalog-file "exporters.yml" >}}

## Front-end Services

{{< alert-catalog-file "one_services.yml" >}}

### Scheduler for OpenNebula 6.10

Use this rule on OpenNebula 6.10, where the Scheduler runs as a separate process.

{{< alert-catalog-file "scheduler_legacy.yml" >}}

## MySQL and MariaDB

These rules use database metrics collected by the MySQL exporter.

{{< alert-catalog-file "mysql.yml" >}}

## High Availability

{{< alert-catalog-file "ha.yml" >}}

## Hosts

{{< alert-catalog-file "host.yml" >}}

## Libvirt

{{< alert-catalog-file "libvirt.yml" >}}

## Networking

{{< alert-catalog-file "network.yml" >}}

## Storage

{{< alert-catalog-file "storage.yml" >}}

## Cloud Capacity

{{< alert-catalog-file "one_capacity.yml" >}}

## Virtual Machines

{{< alert-catalog-file "vm.yml" >}}

## Backups

{{< alert-catalog-file "backup.yml" >}}

### Backup and Restore Metric Hooks

The `OpenNebulaVMBackupFailed` and `OpenNebulaVMRestoreFailed` alerts require the backup and restore metric hooks. The hooks run `backup_restore_metrics.rb` to record operation results. The OpenNebula exporter uses those results to expose the status metrics that trigger these alerts.

OneDeploy creates `add_backup_metrics` and `add_restore_metrics` automatically for OpenNebula 7.2.1 or later when `features.prometheus: true`. For a manual installation, run `onehook list` as `oneadmin` on the Front-end (the active Front-end in HA) and create any missing hooks using the templates below.

Save the backup hook as `backup-metrics.tmpl`.

```text
NAME = "add_backup_metrics"
TYPE = "api"
CALL = "one.vm.backup"
ARGUMENTS = "$API backup"
ARGUMENTS_STDIN = "YES"
COMMAND = "/bin/env GEM_HOME=/usr/share/one/gems/ ruby -I/usr/lib/one/ruby/ /var/lib/one/remotes/hooks/metrics/backup_restore_metrics.rb"
REMOTE = "NO"
```

Save the restore hook as `restore-metrics.tmpl`.

```text
NAME = "add_restore_metrics"
TYPE = "api"
CALL = "one.vm.restore"
ARGUMENTS = "$API restore"
ARGUMENTS_STDIN = "YES"
COMMAND = "/bin/env GEM_HOME=/usr/share/one/gems/ ruby -I/usr/lib/one/ruby/ /var/lib/one/remotes/hooks/metrics/backup_restore_metrics.rb"
REMOTE = "NO"
```

Register the templates as `oneadmin`.

```shell
onehook create backup-metrics.tmpl
onehook create restore-metrics.tmpl
onehook list
```

After the corresponding operations run, check the exporter on the Front-end for status and timestamp samples.

```shell
curl -fsS http://localhost:9925/metrics | grep -E '^opennebula_vm_(backup|restore)_last_(status|timestamp)'
```

## Packaged Alerting Rules

The OpenNebula Prometheus package installs these default alerts in `/etc/one/prometheus/rules.yml`. Prometheus loads them at startup or after a configuration reload.

OneDeploy loads the packaged rules by default. To replace the packaged file, set the `rules.yml` entry under `oneprometheus_rules` in the inventory. Give additional rule files separate names to load them alongside the packaged rules.

Several rules in the catalog cover the same operational scenarios. Compare target filters, thresholds, and firing delays before enabling both sets for the same deployment.

| **Packaged rule** | **Related rules in this catalog** |
|---|---|
| `InstanceDown` | [Exporter availability](#exporter-availability) for specific OpenNebula exporter jobs |
| `DiskFree` | [`OpenNebulaHostRootFilesystemUsageHigh`](#opennebulahostrootfilesystemusagehigh) |
| `AvailableMemory10` | [`OpenNebulaHostMemoryUsageHigh`](#opennebulahostmemoryusagehigh) |
| `HostDown` | [`OpenNebulaHostDown`](#opennebulahostdown), [`OpenNebulaHostMonitoringError`](#opennebulahostmonitoringerror) |
| `LibvirtDown` | [`OpenNebulaLibvirtDaemonDown`](#opennebulalibvirtdaemondown) |
| `VMFailed`, `VMPending` | [`OpenNebulaVMFailureState`](#opennebulavmfailurestate), [`OpenNebulaVMPending`](#opennebulavmpending) |
| `OnedDown`, `HookManagerDown` | [`OpenNebulaOnedDown`](#opennebulaoneddown), [`OpenNebulaHookManagerDown`](#opennebulahookmanagerdown) |
| `SchedulerDown` | [`OpenNebulaSchedulerDown`](#opennebulaschedulerdown) for OpenNebula 6.10 |

{{< alert-catalog-file "packaged" >}}
