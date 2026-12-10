---
title: "Upgrading Single Front-end"
date: "2025-02-17"
description:
categories:
pageintoc: "259"
tags:
weight: "3"
---

<a id="upgrade-single"></a>

<!--# Upgrading Single Front-end Deployments -->

This guide describes how to upgrade a single OpenNebula Front-end within or to the 7.4 release series while preserving existing users, Hosts, resources, and configurations.

Major releases (`X.Y.0`) are available in both OpenNebula Community Edition (CE) and Enterprise Edition (EE). In the 7.4 series, 7.4.1 is also available in both editions, while 7.4.2 is available only in EE. Choose a target version available for your edition and follow the procedure that matches your installed version:

| **Upgrade type** | **Installed version** | **Target version** | **Configuration upgrade** | **Database schema upgrade** |
| --- | --- | --- | --- | --- |
| [Maintenance upgrade](#maintenance-upgrade) | 7.4.0 | 7.4.1 (CE and EE) | Required: <br>`onecfg upgrade` | Not required; the schema remains at 7.4.0 |
| [Maintenance upgrade](#maintenance-upgrade) | 7.4.0 or 7.4.1 | 7.4.2 (EE only) | Required: <br>`onecfg upgrade` | Not required; the schema remains at 7.4.0 |
| [Major version upgrade](#major-version-upgrade) | 6.x, 7.0.x, or 7.2.x | 7.4.0, 7.4.1, or 7.4.2, depending on edition | Required: <br>`onecfg upgrade` | Required: <br>`onedb upgrade -v`, <br>followed by `onedb fsck` |

A maintenance upgrade stays within the same `X.Y` release series. A major version upgrade moves to a new `X.Y` release series, such as 7.2 to 7.4.

If you are upgrading from a version earlier than 6.0, see [Upgrading from Previous Versions]({{% relref "upgrade_from_previous_versions" %}}).

## Before You Begin

Read the [Compatibility Guide]({{% relref "software/release_information/release_notes/compatibility.md#compatibility" %}}) and the [Release Notes]({{% relref "release_notes" %}}) for the target release. For upgrades from older versions, also review the intermediate versions' Compatibility Guides.

{{< alert title="Important" type="info" >}}
Enable the [OpenNebula repositories for your edition and the required third-party repositories]({{% relref "frontend_install#setup-opennebula-repos" %}}) before starting the upgrade.{{< /alert >}}

Run the service, backup, package, and configuration management commands on the Front-end as `root`. Run the `onehost` commands as `oneadmin`. Run the hypervisor package updates as `root` on each hypervisor Host.

Before replacing any packages, check that configuration migrations for your currently installed version have been completed:

```shell
onecfg status
```

Resolve pending migrations using the [Configuration Management guide]({{% relref "../configuration_management_ee/usage#cfg-usage" %}}). After the package upgrade, you will run `onecfg upgrade` again to apply the target release's configuration changes.

{{< alert title="Note" type="info" >}}
If `onecfg status` reports an unknown configuration version, follow the [configuration initialization instructions]({{% relref "software/upgrade_process/configuration_management_ee/usage.md#cfg-init" %}}) for your installed version. If it reports outdated configuration metadata, a configuration upgrade was skipped during a previous OpenNebula upgrade. Reinitializing with `onecfg init --force` discards unprocessed configuration upgrades; reconcile those changes manually before reinitializing.{{< /alert >}}

<a id="upgrade-74"></a>
<a id="upgrading-from-74x"></a>

## Maintenance Upgrade

Use this procedure to upgrade from OpenNebula 7.4.0 to 7.4.1 in CE or EE, or from 7.4.0 or 7.4.1 to 7.4.2 in EE. You can upgrade directly from 7.4.0 to 7.4.2 without installing 7.4.1 first. The upgrade preserves existing users, Hosts, resources, and configurations. For both maintenance targets, the database schema remains at version 7.4.0, so no database schema upgrade is required.

{{< alert title="Important" type="info" >}}
OpenNebula 7.4.1 and 7.4.2 include configuration migrations. You must run `onecfg upgrade` after upgrading the packages, including when upgrading directly from 7.4.0 to 7.4.2.{{< /alert >}}

<a id="check-virtual-machines-and-disable-hosts"></a>

### Step 1. Check Virtual Machines and Disable Hosts

Wait until no VMs are in a transient state (prolog, migrate, epilog, save), as described in [Virtual Machine Instances]({{% relref "product/virtual_machines_operation/virtual_machines/vm_instances" %}}). Disable all Hosts to stop monitoring:

```bash
onehost disable <HOST_ID>
```

<a id="stop-services-and-back-up-opennebula"></a>

### Step 2. Stop Services and Back Up OpenNebula

Stop all installed OpenNebula services, including OneForm and OneKS when present. Adjust the example to include only the services installed on your Front-end:

```bash
systemctl stop opennebula opennebula-flow.service opennebula-gate.service opennebula-hem.service opennebula-fireedge.service opennebula-form.service opennebula-ks.service
```

Then make sure every OpenNebula process is stopped. For example:

```bash
systemctl is-active opennebula opennebula-flow.service opennebula-gate.service opennebula-hem.service opennebula-fireedge.service opennebula-form.service opennebula-ks.service
```

If FireEdge runs behind Apache/Nginx, also stop the Apache/Nginx service.

Back up the configuration files and database before replacing the packages:

```bash
cp -ra /etc/one /etc/one.$(date +'%Y-%m-%d')
cp -ra /var/lib/one/remotes/etc /var/lib/one/remotes/etc.$(date +'%Y-%m-%d')
onedb backup
```

<a id="maintenance-package-configuration"></a>
<a id="upgrade-packages-and-configuration"></a>

### Step 3. Upgrade Packages and Configuration

Before replacing packages, complete the configuration state check in [Before You Begin](#before-you-begin).

Update the [OpenNebula package repository]({{% relref "opennebula_repository_configuration#repositories" %}}) for your edition and target release. The following commands upgrade to the versions available from the configured repository. Upgrade all installed OpenNebula components. Omit packages that are not installed and add any other OpenNebula component packages installed on your Front-end.

{{< alert title="Important" type="info" >}}
When prompted by the package manager, keep your current modified configuration files. The `onecfg upgrade` command will update them after package installation.{{< /alert >}}

{{< tabpane text=true right=false >}}
{{% tab header="**OS**:" disabled=true /%}}

{{% tab header="**Ubuntu / Debian**" %}}

```bash
apt-get update
apt-get install --only-upgrade opennebula opennebula-gate opennebula-flow opennebula-fireedge opennebula-form opennebula-ks opennebula-migration python3-pyone
```

{{% /tab %}}
{{% tab header="**RHEL**" %}}

```bash
yum upgrade opennebula opennebula-gate opennebula-flow opennebula-fireedge opennebula-form opennebula-ks opennebula-guacd opennebula-migration python3-pyone
```

{{% /tab %}}
{{% tab header="**SLES / openSUSE**" %}}

```bash
zypper refresh
zypper update opennebula opennebula-gate opennebula-flow opennebula-fireedge opennebula-form opennebula-ks opennebula-guacd opennebula-migration python313-pyone
```
{{< alert title="Note" type="info" >}}
On SLES/openSUSE, the Python bindings package is named after the distribution's Python version, `python313-pyone`.
{{< /alert >}}

{{% /tab %}}
{{< /tabpane >}}

Run the configuration migration:

```bash
onecfg upgrade
```

Resolve any conflicts using the [configuration upgrade instructions]({{% relref "../configuration_management_ee/usage#cfg-upgrade" %}}). Then run `onecfg status` and confirm that the configuration is up to date, with no errors or available updates.

<a id="start-services-and-complete-feature-updates"></a>

### Step 4. Start Services and Complete Feature Updates

Reload the systemd unit files, then start the services that were running before the upgrade. Adjust the service list to match your Front-end:

```bash
systemctl daemon-reload
systemctl start opennebula opennebula-flow.service opennebula-gate.service opennebula-hem.service opennebula-fireedge.service opennebula-form.service opennebula-ks.service
```

If you stopped Apache/Nginx, start it again. Complete the [feature configuration updates for your target version](#feature-updates-by-target-version) for the features you use.

<a id="update-hypervisors-and-enable-hosts"></a>

### Step 5. Update Hypervisors and Enable Hosts

Check that each hypervisor Host meets the [KVM]({{% relref "../../release_information/release_notes/platform_notes.md#kvm-nodes" %}}) or [LXC]({{% relref "../../release_information/release_notes/platform_notes#lxc-nodes" %}}) platform requirements. Unsupported platforms, such as CentOS 7, may lack the dependencies required by the drivers.

Log in to each hypervisor Host, update its [OpenNebula package repository]({{% relref "opennebula_repository_configuration#repositories" %}}) if needed, and upgrade the node packages. Replace `<hypervisor>` with `kvm` or `lxc`.

{{< tabpane text=true right=false >}}
{{% tab header="**OS**:" disabled=true /%}}

{{% tab header="**Ubuntu / Debian**" %}}

```bash
apt-get update
apt-get install --only-upgrade opennebula-node-<hypervisor>
```

{{% /tab %}}
{{% tab header="**RHEL**" %}}

```bash
yum upgrade opennebula-node-<hypervisor>
```

{{% /tab %}}
{{% tab header="**SLES / openSUSE**" %}}

```bash
zypper refresh
zypper update opennebula-node-<hypervisor>
```

{{% /tab %}}
{{< /tabpane >}}

For KVM, restart libvirt with `systemctl restart virtqemud` on AlmaLinux/RHEL and SLES/openSUSE, or `systemctl restart libvirtd` on Debian/Ubuntu.

On the Front-end, synchronize the virtualization, storage, and networking drivers as `oneadmin`, then enable each Host disabled in Step 1:

```bash
onehost sync
onehost enable <HOST_ID>
```

Continue with [Testing](#testing).

<a id="upgrade-from-older-releases"></a>
<a id="upgrading-from-6x-and-higher"></a>

## Major Version Upgrade

Follow this procedure when upgrading from OpenNebula 6.x, 7.0.x, or 7.2.x to a release in the 7.4 series. Choose 7.4.0 or 7.4.1 for CE, or 7.4.0, 7.4.1, or 7.4.2 for EE. This procedure includes database migration and consistency checks in addition to the package and configuration updates.

The command output examples below illustrate an upgrade from 6.10 to 7.4.0. The configuration versions, backup paths, and migrators shown depend on your source and target releases. Complete all available configuration migrations for your target release; the database schema version remains 7.4.0 for all three targets.

### Step 1. Check Virtual Machine Status

Before proceeding, make sure you don’t have any VMs in a transient state (prolog, migrate, epilog, save). Wait until these VMs get to a final state (running, suspended, stopped, done). (For more information on the life cycle of Virtual Machines, please see [Virtual Machine Instances]({{% relref "product/virtual_machines_operation/virtual_machines/vm_instances" %}}).)

### Step 2. Set All Hosts to Disable Mode

Set all Hosts to disable mode to stop all monitoring processes.

```bash
onehost disable <HOST_ID>
```

### Step 3. Stop OpenNebula

Stop all installed OpenNebula services, including OneFlow, OneGate, FireEdge, OneForm, and OneKS when present. Use the system tools, such as `systemctl` or `service`, as `root`. Adjust the following example to include only the services installed on your Front-end. For releases earlier than 7.0, also include `opennebula-scheduler.service` if installed:

```bash
systemctl stop opennebula opennebula-flow.service opennebula-gate.service opennebula-hem.service opennebula-fireedge.service opennebula-form.service opennebula-ks.service
```

Then make sure every OpenNebula process is stopped. For example:

```bash
systemctl is-active opennebula opennebula-flow.service opennebula-gate.service opennebula-hem.service opennebula-fireedge.service opennebula-form.service opennebula-ks.service
```

{{< alert title="Important" type="info" >}}
If you are running FireEdge service behind Apache/Nginx, please also stop the Apache/Nginx service.{{< /alert >}}

### Step 4. Back Up OpenNebula Configuration

Before replacing packages, complete the configuration state check in [Before You Begin](#before-you-begin).

Back up the configuration files located in `/etc/one` and `/var/lib/one/remotes/etc`, then use `onedb backup` to back up the database. The later `onedb upgrade` command also creates a database backup automatically.

```bash
cp -ra /etc/one /etc/one.$(date +'%Y-%m-%d')
```
```bash
cp -ra /var/lib/one/remotes/etc /var/lib/one/remotes/etc.$(date +'%Y-%m-%d')
```
```bash
onedb backup
```

### Step 5. Upgrade OpenNebula Packages Repository

Update the [OpenNebula package repository]({{% relref "opennebula_repository_configuration#repositories" %}}) for your edition and target release. The package upgrade commands in the next step install the versions available from the configured repository.

### Step 6. Upgrade to the New Version

{{< alert title="Important" type="info" >}}
When prompted by the package manager, select the option to keep your current modified configuration files. The upgrade of these files will be handled in the next step.{{< /alert >}}

Upgrade all installed OpenNebula components. The examples below include OneForm (`opennebula-form`) and OneKS (`opennebula-ks`); omit packages that are not installed and add any other OpenNebula component packages installed on your Front-end.

{{< tabpane text=true right=false >}}
{{% tab header="**OS**:" disabled=true /%}}

{{% tab header="**Ubuntu / Debian**" %}}

```bash
apt-get update
apt-get install --only-upgrade opennebula opennebula-gate opennebula-flow opennebula-fireedge opennebula-form opennebula-ks opennebula-migration python3-pyone
```

{{% /tab %}}
{{% tab header="**RHEL**" %}}

```bash
yum upgrade opennebula opennebula-gate opennebula-flow opennebula-fireedge opennebula-form opennebula-ks opennebula-guacd opennebula-migration python3-pyone
```

{{% /tab %}}
{{% tab header="**SLES / openSUSE**" %}}

```bash
zypper refresh
zypper update opennebula opennebula-gate opennebula-flow opennebula-fireedge opennebula-form opennebula-ks opennebula-guacd opennebula-migration python313-pyone
```

{{< alert title="Note" type="info" >}}
On SLES/openSUSE the Python bindings package is named after the Python version of the distribution, `python313-pyone`. {{< /alert >}}

{{% /tab %}}
{{< /tabpane >}}

### Step 7. Update Configuration Files

In High Availability (HA) setups, you must replace the default value `auto` of the `MONITOR_ADDRESS` parameter in `/etc/one/monitord.conf` with the virtual IP address used in the `RAFT_LEADER_HOOK` and `RAFT_FOLLOWER_HOOK` settings in `/etc/one/oned.conf`.

{{< alert title="Important" type="danger" >}}
The following label migration instructions apply only when upgrading from a version earlier than 7.0 with custom default label groups defined in `/etc/one/sunstone-views.yaml`.

Before running `onecfg upgrade`, back up `/etc/one/sunstone-views.yaml`. After the configuration upgrade, restore the file to its original location before running `onedb upgrade` in Step 8. Keep it until the database migration is complete and you have confirmed that the custom labels have migrated.{{< /alert >}}

After upgrading the packages, check the configuration migrations available for the new version:

```shell
onecfg status
```

For example, the following output shows pending migrations from a 6.10.0 configuration to 7.4.0:

```default
--- Versions ------------------------------
OpenNebula:  7.4.0
Config:      6.10.0

--- Backup to Process ---------------------
Snapshot:    /var/lib/one/backups/config/2025-06-27_11:05:47-v6.10.0
(will be used as one-shot source for next update)

--- Available Configuration Updates -------
New config:  7.4.0
- from 6.10.0 to 6.10.2 (YAML, Ruby)
- from 6.10.2 to 7.4.0 (YAML, Ruby)
```

Apply the configuration updates using OpenNebula's internal version tracking:

```shell
onecfg upgrade
```

Example output for the 6.10.0 to 7.4.0 configuration upgrade:

```default
ANY   : Found backed up configuration to process!
ANY   : Snapshot to update from '/var/lib/one/backups/config/2025-06-27_11:05:47-v6.10.0'
ANY   : Backup stored in '/var/lib/one/backups/config/2025-06-27_11:39:36_30392'
ANY   : Configuration updated to 7.4.0
```

If you get conflicts when running the `onecfg` upgrade, refer to the [onecfg upgrade basic usage documentation]({{% relref "../configuration_management_ee/usage#cfg-usage" %}}) on how to upgrade and troubleshoot the configurations, in particular the [onecfg upgrade doc]({{% relref "../configuration_management_ee/usage#cfg-upgrade" %}}) and the [Troubleshooting section]({{% relref "../configuration_management_ee/conflicts#cfg-conflicts" %}}).

Finally, check the configuration state via `onecfg status`. There should be no errors and no new updates available. Your configuration should be up to date for the installed OpenNebula version. For example, after completing the configuration upgrade to 7.4.0:

```default
--- Versions ------------------------------
OpenNebula:  7.4.0
Config:      7.4.0

--- Available Configuration Updates -------
No updates available.
```

### Step 8. Upgrade the Database Version

{{< alert title="Important" type="danger" >}}
When upgrading from a version earlier than 7.0, restore the `/etc/one/sunstone-views.yaml` file backed up in Step 7 to `/etc/one` before running the database migration.{{< /alert >}}

Run `onedb upgrade -v`. The connection parameters are automatically retrieved from `/etc/one/oned.conf`:

```shell
onedb upgrade -v
```

Example output:

```default
Version read:
Shared tables 6.10.0 : OpenNebula 6.10.0 (5d6b8571) daemon bootstrap
Local tables  6.10.0 : OpenNebula 6.10.0 (5d6b8571) daemon bootstrap

Sqlite database backup stored in /var/lib/one/one.db_2025-6-27_11:45:51.bck
Use 'onedb restore' to restore the DB.

>>> Running migrators for shared tables
  > Running migrator /usr/lib/one/ruby/onedb/shared/6.10.0_to_7.4.0.rb
  > Done in 0.00s

Database migrated from 6.10.0 to 7.4.0 (OpenNebula 7.4.0) by onedb command.

>>> Running migrators for local tables
  > Running migrator /usr/lib/one/ruby/onedb/local/6.10.0_to_7.4.0.rb
  > Done in 0.08s

Database migrated from 6.10.0 to 7.4.0 (OpenNebula 7.4.0) by onedb command.

Total time: 0.12s
```

### Step 9. Check DB Consistency

Move the database backup created by the upgrade command to a safe place. If you encounter issues, `onedb` can restore this backup, but it cannot downgrade a database to a previous version. Then check database consistency:

```shell
onedb fsck
```

Example output:

```default
MySQL dump stored in /var/lib/one/mysql_localhost_opennebula.sql
Use 'onedb restore' or restore the DB using the mysql command:
mysql -u user -h server -P port db_name < backup_file

Total errors found: 0
```

### Step 10. Start OpenNebula

{{< alert title="Important" type="danger" >}}
When upgrading from a version earlier than 7.0, you can delete `/etc/one/sunstone-views.yaml` after confirming that the custom labels have migrated.{{< /alert >}}

Start the OpenNebula services that were running before the upgrade, including OneFlow, OneGate, FireEdge, OneForm, and OneKS when present. First reload the new systemd unit files:

```bash
systemctl daemon-reload
```

Then start the services, adjusting the list to match those that were running before the upgrade:

```bash
systemctl start opennebula opennebula-flow.service opennebula-gate.service opennebula-hem.service opennebula-fireedge.service opennebula-form.service opennebula-ks.service
```

{{< alert title="Important" type="info" >}}
If you are running FireEdge service behind Apache/Nginx, please start also the Apache/Nginx service.{{< /alert >}}

Complete the [feature configuration updates for your target version](#feature-updates-by-target-version) for the features you use.

### Step 11. Restore Custom Probes

If you have any custom monitoring probes, follow the [monitoring driver development instructions]({{% relref "../../../product/integration_references/infrastructure_drivers_development/devel-im#devel-im" %}}) to update them to the new monitoring system.

### Step 12. Update the Hypervisors

{{< alert title="Warning" type="warning" >}}
The hypervisor node operating system must meet the minimum version required according to the [KVM]({{% relref "../../release_information/release_notes/platform_notes.md#kvm-nodes" %}}) or [LXC]({{% relref "../../release_information/release_notes/platform_notes#lxc-nodes" %}}) platform notes. Running a Front-end node with a newer OpenNebula version controlling hypervisor nodes running in old unsupported platforms, like CentOS 7, can result in a myriad of dependency problems. A very common issue is the old ruby version shipped in CentOS 7 not being able to run the newer driver code.{{< /alert >}}

Log in to your hypervisor Hosts and update the `opennebula-node` packages. **NOTE**: you may need to upgrade the software repository as described [above](#step-5-upgrade-opennebula-packages-repository).

{{< tabpane text=true right=false >}}
{{% tab header="**OS**:" disabled=true /%}}

{{% tab header="**Ubuntu / Debian**" %}}

```bash
apt-get update
apt-get install --only-upgrade opennebula-node-<hypervisor>
```

{{% /tab %}}
{{% tab header="**RHEL**" %}}

```bash
yum upgrade opennebula-node-<hypervisor>
```

{{% /tab %}}
{{% tab header="**SLES / openSUSE**" %}}

```bash
zypper refresh
zypper update opennebula-node-<hypervisor>
```

{{% /tab %}}
{{< /tabpane >}}

{{< alert title="Note" type="info" >}}
Note that the `<hypervisor>` tag should be replaced by the name of the corresponding hypervisor (i.e., `kvm` or `lxc`).{{< /alert >}}

{{< alert title="Important" type="info" >}}
For KVM hypervisor it’s also necessary to restart the libvirt service: `systemctl restart virtqemud` on AlmaLinux/RHEL and SLES/openSUSE, or `systemctl restart libvirtd` on Debian/Ubuntu. On AlmaLinux/RHEL, upgrading from 7.2.x switches the node from the monolithic `libvirtd` to the modular libvirt daemons; see the [Compatibility Guide]({{% relref "compatibility#modular-libvirt" %}}).{{< /alert >}}

Then update the virtualization, storage, and networking drivers. As the `oneadmin` user, execute:

```bash
onehost sync
```

### Step 13. Enable Hosts

Enable all Hosts disabled in Step 2:

```bash
onehost enable <HOST_ID>
```

Continue with [Testing](#testing).

## Feature Updates by Target Version

If your target is 7.4.1 or 7.4.2, complete the corresponding feature updates after the package and configuration upgrades. This applies to both upgrade procedures.

### Upgrading to 7.4.1 (CE and EE)

Complete the [Sunstone configuration updates for 7.4.1]({{% relref "software/release_information/release_notes/resolved_issues_741/#updating-sunstone-configuration-files" %}}) for the features you use.

<a id="feature-updates-742"></a>
<a id="feature-updates-for-742"></a>

### Upgrading to 7.4.2 (EE Only)

Complete the [Sunstone configuration updates for 7.4.2]({{% relref "software/release_information/release_notes/resolved_issues_742/#updating-sunstone-configuration-files" %}}) for the features you use. If you are upgrading from 7.4.0 or an earlier release, also review the [Sunstone configuration updates for 7.4.1]({{% relref "software/release_information/release_notes/resolved_issues_741/#updating-sunstone-configuration-files" %}}).

If you use OneKS, [update the OneKS appliance and enable monitoring]({{% relref "software/release_information/release_notes/resolved_issues_742/#updating-oneks-appliance-and-monitoring" %}}) to use the new monitoring and application management features.

## Testing

OpenNebula will continue the monitoring and management of your previous Hosts and VMs.

As a measure of caution, look for any error messages in `oned.log`, and check that all drivers are loaded successfully. You may also try some **show** subcommand for some resources to check everything is working (e.g., `onehost show` or `onevm show`).

## Restoring the Previous Version

If you need to restore your previous OpenNebula version, uninstall the upgraded OpenNebula packages and reinstall your previous version. After that, update the drivers if needed, using the hypervisor update step for your upgrade procedure.
