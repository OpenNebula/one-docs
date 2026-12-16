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

## Prerequisites

Before changing repositories or packages, verify that the Front-end and all hypervisor Nodes meet the OpenNebula 7.6 [Platform Notes]({{% relref "platform_notes" %}}). Read the [Compatibility Guide]({{% relref "compatibility#compatibility" %}}), including the guides for any intermediate releases, and the [Known Issues]({{% relref "known_issues#known-issues" %}}). Deployments on SLES 15 or another unsupported operating system need a platform transition before this package upgrade.

Record the installed OpenNebula packages and the services currently running in your deployment, including optional components such as OneForm, OneKS and oVirtAPI. Upgrade all installed components and use this record when stopping and restarting services. Run package, service, backup, `onecfg` and `onedb` commands as `root`. Run OpenNebula API commands, such as `onehost`, as `oneadmin` on the Front-end.

If `onecfg` is available in the currently installed release, check its state before upgrading packages:

```shell
onecfg status
```

Complete any pending configuration migrations for the installed release, including processing any outstanding configuration snapshot. There should be no errors, pending updates or backup requests before replacing the packages.

{{< alert title="Configuration Metadata" type="warning" >}}
If `onecfg status` reports an unknown configuration version or outdated metadata, stop and establish which version the configuration files actually match. `onecfg init --force` resets version metadata; it does not migrate files. Reinitialize metadata only after the files match the verified configuration version, as described in [Configuration Initialization]({{% relref "../configuration_management_ee/usage#cfg-init" %}}). Preserve the files and backups while resolving the state.
{{< /alert >}}

{{< alert title="Important" type="info" >}}
If you haven’t done so, please enable the [OpenNebula and needed 3rd party repositories]({{% relref "frontend_install#setup-opennebula-repos" %}}) before attempting the upgrade process.{{< /alert >}}

## Upgrading from 6.x and higher

If upgrading from a version earlier than 6.0, see [Upgrading from Previous Versions]({{% relref "upgrade_from_previous_versions" %}}).

### Step 1. Check Virtual Machine Status

Prevent new administrative and automated operations during the upgrade. Stop the GUI and automation services used by your deployment, including FireEdge, OneFlow, OneForm, OneKS and oVirtAPI when applicable, before checking for active operations. Keep them stopped until Host validation is complete in Step 13.

Before proceeding, make sure you don’t have any VMs in a transient state (prolog, migrate, epilog, save). Wait until these VMs get to a final state (running, suspended, stopped, done). (For more information on the life cycle of Virtual Machines, please see [Virtual Machine Instances]({{% relref "product/virtual_machines_operation/virtual_machines/vm_instances" %}}).)

### Step 2. Set All Hosts to Disable Mode

Record the current administrative state of each Host. Disable the Hosts that are currently enabled to prevent scheduler placement:

```bash
onehost disable <host_id>
```

Disabling a Host leaves monitoring and manual deployment enabled. Keep existing disabled or offline Hosts in their original state, and prevent manual deployments throughout the upgrade. Running VMs continue to run.

### Step 3. Stop OpenNebula

Stop OpenNebula and the Hook Execution Service:

```bash
systemctl stop opennebula opennebula-hem
```

Also stop each related service recorded for your deployment, including `opennebula-flow`, `opennebula-gate`, `opennebula-fireedge`, `opennebula-form`, `opennebula-ks`, `opennebula-ovirtapi` and `opennebula-guacd` when installed. If upgrading from a release before 7.0, stop the legacy `opennebula-scheduler` service as well; this separate service is not used in 7.0 or newer.

Verify that all recorded services have stopped. For example, the following should report `inactive` for both services:

```bash
systemctl is-active opennebula opennebula-hem
```

{{< alert title="Important" type="info" >}}
If you are running FireEdge service behind Apache/Nginx, please also stop the Apache/Nginx service.{{< /alert >}}

### Step 4. Back up OpenNebula Configuration

Back up `/etc/one`, `/etc/onecfg.conf` when present, and the complete `/var/lib/one/remotes` tree, including custom monitoring probes. Create a database backup in the same backup directory:

```bash
upgrade_backup_dir="/var/lib/one/backups/pre-upgrade-$(date +'%Y-%m-%d_%H-%M-%S')"
mkdir -m 0700 -p "$upgrade_backup_dir"
cp -a /etc/one "$upgrade_backup_dir/one"
cp -a /var/lib/one/remotes "$upgrade_backup_dir/remotes"
if [ -f /etc/onecfg.conf ]; then
    cp -a /etc/onecfg.conf "$upgrade_backup_dir/onecfg.conf"
fi
onedb backup "$upgrade_backup_dir/database.backup"
```

Record the backup directory and retain a copy in a safe location. The `onedb upgrade` command also creates a backup automatically when a database migration is required. Keep the pre-upgrade backup distinct from backups created after migration or during consistency checks.

For installations before 7.0 with custom default label groups, ensure that the backup includes `/etc/one/sunstone-views.yaml`. You will need this file for the database migration in Step 8.

### Step 5. Upgrade OpenNebula Packages Repository

In order to be able to retrieve the packages for the latest version, you need to update the OpenNebula packages repository. The instructions for doing this are detailed [here]({{% relref "opennebula_repository_configuration#repositories" %}}).

### Step 6. Upgrade to the New Version

The commands below are examples for commonly installed packages. Adjust each list to include all OpenNebula packages already installed in your deployment, including optional components such as `opennebula-form`, `opennebula-ks`, `opennebula-ovirtapi` and `opennebula-prometheus`. Omit packages that are not installed.

{{< alert title="Optional Packages" type="warning" >}}
Complete `onecfg upgrade` in Step 7 before installing additional optional OpenNebula packages. Installing an optional package between the package upgrade and configuration migration can cause its configuration files to be deleted. See [issue #8262](https://github.com/OpenNebula/one/issues/8262).
{{< /alert >}}

{{< alert title="Important" type="info" >}}
When prompted by the package manager, select the option to keep your current (modified) configuration files. The upgrade of these files will be handled in the next step.{{< /alert >}}

Upgrade all installed OpenNebula components. Include the oVirtAPI package for Veeam (`opennebula-ovirtapi`) if it is installed on your Front-end. Adjust the command for your distribution to match the packages you have installed.

Ubuntu/Debian

```bash
apt-get update
apt-get install --only-upgrade opennebula opennebula-gate opennebula-flow opennebula-fireedge opennebula-form opennebula-guacd opennebula-ovirtapi opennebula-migration python3-pyone
```

RHEL

<a id="ruby-stream-el9"></a>

On AlmaLinux 9 and RHEL 9 the OpenNebula packages require Ruby 3.3, which replaces the default Ruby 3.0 of the distribution. If no other Ruby module stream is enabled, enable `ruby:3.3` before upgrading the OpenNebula packages:

```bash
dnf -y module enable ruby:3.3
```

If another Ruby module stream is already enabled, switch to `ruby:3.3`:

```bash
dnf -y module switch-to ruby:3.3
```

These instructions apply to both the Front-end and hypervisor Nodes on AlmaLinux 9 and RHEL 9. See the [DNF module stream instructions](https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/9/htmlsingle/managing_software_with_the_dnf_tool/index) in the Red Hat documentation.

{{< alert title="Important" type="warning" >}}
Without the `ruby:3.3` module stream enabled, the upgrade fails on unresolved dependencies with a message similar to `package ruby-libs-3.3... is filtered out by modular filtering`. No package is changed in that case: enable the stream and run the upgrade again. Do not use the `--nobest` or `--skip-broken` options suggested by the package manager, the OpenNebula packages would only be skipped and left in the old version.{{< /alert >}}
{{< alert title="Note" type="info" >}}
On AlmaLinux 9 and RHEL 9 the upgrade also replaces the distribution default Ruby 3.0 with Ruby 3.3. The OpenNebula repository enables the `ruby:3.3` module stream automatically, no manual step is needed.{{< /alert >}}

```bash
yum upgrade opennebula opennebula-gate opennebula-flow opennebula-fireedge opennebula-form opennebula-ovirtapi opennebula-guacd opennebula-migration python3-pyone
```

SLES/openSUSE

```bash
zypper refresh
zypper update opennebula opennebula-gate opennebula-flow opennebula-fireedge opennebula-form opennebula-ovirtapi opennebula-guacd opennebula-migration python313-pyone
```

{{< alert title="Note" type="info" >}}
On SLES/openSUSE the Python bindings package is named after the Python version of the distribution, `python313-pyone`. {{< /alert >}}

If oVirtAPI runs on a separate server, update the [OpenNebula Enterprise Edition package repository]({{% relref "software/installation_process/frontend_installation/opennebula_repository_configuration_ee.md" %}}) on that server and upgrade `opennebula-ovirtapi` there.

When upgrading oVirtAPI from 7.4.1 or earlier, follow the [oVirtAPI service migration instructions]({{% relref "product/cluster_configuration/backup_system/veeam.md#upgrading-ovirtapi" %}}) after the OpenNebula services are running.

### Step 7. Update Configuration Files

{{< alert title="Important" type="danger" >}}
For installations before 7.0 with custom default label groups, keep the backup of `/etc/one/sunstone-views.yaml` from Step 4. After the configuration migration, restore this file before running the database migration in Step 8. Remove it only after the upgrade is complete and you have verified that the labels were migrated.
{{< /alert >}}

Inspect the configuration state after upgrading the packages:

```shell
onecfg status
```

At this point, a pending snapshot and available configuration updates are expected. The displayed versions and migration sequence depend on the source release and the installed packages. If metadata are unknown or outdated, resolve the state as described in [Prerequisites](#prerequisites) before continuing.

Apply the configuration updates using the recorded source version and the migrators included in the installed packages:

```shell
onecfg upgrade
```

If you get conflicts when running the `onecfg` upgrade, refer to the [onecfg upgrade basic usage documentation]({{% relref "../configuration_management_ee/usage#cfg-usage" %}}) on how to upgrade and troubleshoot the configurations, in particular the [onecfg upgrade doc]({{% relref "../configuration_management_ee/usage#cfg-upgrade" %}}) and the [Troubleshooting section]({{% relref "../configuration_management_ee/conflicts#cfg-conflicts" %}}).

Finally, check the state again:

```shell
onecfg status
```

There should be no errors, pending updates or backup requests. The configuration version must be the latest supported by the installed packages; it is tracked independently of the OpenNebula version.

Apply any manual configuration changes after `onecfg upgrade` has completed. In High Availability (HA) setups, replace the default value `auto` of `MONITOR_ADDRESS` in `/etc/one/monitord.conf` with the virtual IP address used in the `RAFT_LEADER_HOOK` and `RAFT_FOLLOWER_HOOK` settings in `/etc/one/oned.conf`.

### Step 8. Upgrade the Database Version

{{< alert title="Important" type="danger" >}}
If you have backed up `/etc/one/sunstone-views.yaml` restore the file to `/etc/one` now before executing the following command.{{< /alert >}}

Run the following command. The connection parameters are automatically retrieved from `/etc/one/oned.conf`:

```shell
onedb upgrade -v
```

For example, an upgrade from a 7.4 database uses `/usr/lib/one/ruby/onedb/shared/7.4.0_to_7.6.0.rb` and `/usr/lib/one/ruby/onedb/local/7.4.0_to_7.6.0.rb`. Older releases run the applicable intermediate migrators first. Successful completion brings both the shared and local database versions to `7.6.0`.

### Step 9. Check DB Consistency

Keep the pre-upgrade database backup and the backup created by `onedb upgrade` in a safe place. These preserve the old database state for [rollback]({{% relref "restoring_version#restoring-version" %}}); the migration tool does not downgrade an upgraded database. Then, execute the `onedb fsck` command:

```default
$ onedb fsck
MySQL dump stored in /var/lib/one/mysql_localhost_opennebula.sql
Use 'onedb restore' or restore the DB using the mysql command:
mysql -u user -h server -P port db_name < backup_file

Total errors found: 0
```

<a id="step-12-update-the-hypervisors"></a>

### Step 10. Upgrade Hypervisor Packages

Keep the Front-end stopped while upgrading the node packages on all affected Hosts. Starting Host monitoring can synchronize remotes automatically, so delaying only a manual `onehost sync` is insufficient.

{{< alert title="Warning" type="warning" >}}
The hypervisor node operating system must meet the minimum version required according to the [KVM]({{% relref "../../release_information/release_notes/platform_notes.md#kvm-nodes" %}}) or [LXC]({{% relref "../../release_information/release_notes/platform_notes#lxc-nodes" %}}) platform notes. Running a Front-end node with a newer OpenNebula version controlling hypervisor nodes running in old unsupported platforms, like CentOS 7, can result in a myriad of dependency problems. A very common issue is the old ruby version shipped in CentOS 7 not being able to run the newer driver code.{{< /alert >}}

Log in to your hypervisor Hosts and update the `opennebula-node` packages. **NOTE**: you may need to upgrade the software repository as described [above](#step-5-upgrade-opennebula-packages-repository).

Ubuntu/Debian

```bash
apt-get update
apt-get install --only-upgrade opennebula-node-<hypervisor>
```

RHEL

On AlmaLinux 9 and RHEL 9, enable or switch to the `ruby:3.3` module stream using the [same instructions as on the Front-end](#ruby-stream-el9) before upgrading the node packages:

```bash
yum upgrade opennebula-node-<hypervisor>
```

SLES/openSUSE

```bash
zypper refresh
zypper update opennebula-node-<hypervisor>
```

{{< alert title="Note" type="info" >}}
Note that the `<hypervisor>` tag should be replaced by the name of the corresponding hypervisor (i.e., `kvm` or `lxc`).{{< /alert >}}

{{< alert title="Important" type="info" >}}
For KVM hypervisor it’s also necessary to restart the libvirt service: `systemctl restart virtqemud` on AlmaLinux/RHEL and SLES/openSUSE, or `systemctl restart libvirtd` on Debian/Ubuntu.{{< /alert >}}

{{< alert title="Important" type="warning" >}}
Do not start the upgraded Front-end or synchronize drivers before the `opennebula-node` packages are upgraded on the affected Hosts. The drivers are copied to `/var/lib/one-remotes` and execute helper commands from `/usr/libexec/one`; both locations are created by the new node packages.{{< /alert >}}

{{< alert title="Note" type="info" >}}
The remote scripts directory is now fixed to `/var/lib/one-remotes` and the `SCRIPTS_REMOTE_DIR` option is gone from oned.conf; a custom value is ignored after the upgrade. The monitoring metrics database is migrated automatically from `/var/tmp/one_db` to `/var/lib/one-remotes-db` when Host monitoring starts. The legacy `/var/tmp/one` directory on the Hosts is left behind: remove it once all Virtual Machines using virtioFS filesystems have been powered off/on or migrated, so their domains reference the new location.{{< /alert >}}

### Step 11. Restore Custom Probes

Restore custom monitoring probes from the backup of `/var/lib/one/remotes` taken in Step 4, adapting them to the [current monitoring system]({{% relref "../../../product/integration_references/infrastructure_drivers_development/devel-im#devel-im" %}}). Restore only your custom probes and settings, preserving the upgraded stock files. Complete this before starting OpenNebula or synchronizing remotes.

<a id="step-10-start-opennebula"></a>

### Step 12. Start OpenNebula and Synchronize Drivers

Reload the systemd unit files and start the main service. The Hook Execution Service starts as a dependency:

```bash
systemctl daemon-reload
systemctl start opennebula
```

Keep the GUI and auxiliary services stopped until Host validation is complete in Step 13.

<a id="sync-hypervisor-drivers"></a>

Synchronize the virtualization, storage and networking drivers. As the `oneadmin` user on the Front-end, execute:

```bash
onehost sync
```

`onehost sync` skips offline Hosts. If you placed a Host offline specifically for this upgrade, change it to disabled mode with `onehost disable <host_id>` after upgrading its node packages and before synchronization. Leave Hosts that were already offline before the upgrade in that state.

### Step 13. Enable Hosts

Check that monitoring has refreshed successfully and that there are no driver errors for the Hosts being returned to service. Enable only the Hosts that were enabled before the upgrade:

```bash
onehost enable <host_id>
```

Keep previously disabled or offline Hosts in their original administrative state.

Restart the auxiliary services that were running before the upgrade, using the record from [Prerequisites](#prerequisites). For example, if OneFlow, OneGate and FireEdge were in use:

```bash
systemctl start opennebula-flow opennebula-gate opennebula-fireedge
```

Also restart `opennebula-form`, `opennebula-ks`, `opennebula-ovirtapi`, `opennebula-guacd` and other installed services when required by your deployment. Do not start the legacy `opennebula-scheduler` service in OpenNebula 7.6.

{{< alert title="Important" type="info" >}}
If FireEdge runs behind Apache/Nginx and you stopped that service for the upgrade, start it now.
{{< /alert >}}

For upgrades from before 7.0, remove the restored `/etc/one/sunstone-views.yaml` only after confirming that the custom default label groups were migrated successfully.

### Testing

OpenNebula will continue the monitoring and management of your previous Hosts and VMs.

As a measure of caution, look for any error messages in `oned.log`, and check that all drivers are loaded successfully. You may also try some **show** subcommand for some resources to check everything is working (e.g., `onehost show` or `onevm show`).

### Restoring the Previous Version

Stop OpenNebula and related services, then follow [Restoring Previous Version]({{% relref "restoring_version#restoring-version" %}}). Restore the pre-upgrade database using the currently installed `onedb` tool before replacing the packages, and restore matching configuration, configuration metadata and remotes. Reinstalling older packages does not downgrade the database.
