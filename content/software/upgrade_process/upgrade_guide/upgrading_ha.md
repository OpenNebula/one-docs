---
title: "Upgrading High Availability Clusters"
date: "2025-02-17"
description:
categories:
pageintoc: "260"
tags:
weight: "4"
---

<a id="upgrade-ha"></a>

<!--# Upgrading High Availability Clusters -->

## Step 1. Check Virtual Machine Status

Before proceeding, make sure you don’t have any VMs in a transient state (prolog, migrate, epilog, save). Wait until these VMs get to a final state (running, suspended, stopped, done). For more information on the life cycle of Virtual Machines, see [Virtual Machine Instances]({{% relref "../../../product/virtual_machines_operation/virtual_machines/vm_instances" %}}).

## Step 2. Set All Hosts to Disable Mode

Set enabled Hosts to disable mode to prevent scheduler placement. Monitoring and manual deployment remain enabled. Record the original administrative states and prevent manual deployments during the upgrade.

```default
$ onehost disable <host_id>
```

If you are upgrading from version 6.2+ use `onezone disable <zone_id>` to make sure that no operations changing OpenNebula's state are executed.

## Step 3. Stop the HA Cluster

You need to stop all the nodes in the cluster to upgrade them at the same time. Start with the followers and leave the leader until the end.

Stop OpenNebula and any other related services you may have running: OneFlow, OneGate & FireEdge. It’s preferable to use the system tools, like `systemctl` or `service` as `root` in order to stop the services.

{{< alert title="Important" type="info" >}}
If you are running FireEdge service behind Apache/Nginx, please also stop the Apache/Nginx service.{{< /alert >}} 

{{< alert title="Warning" type="warning" >}}
Make sure that every OpenNebula process is stopped. The output of `systemctl list-units | grep opennebula` should be empty.{{< /alert >}} 

## Step 4. Upgrade the Leader

Upgrade the leader Front-end as described in steps 4 to 9 of [Upgrading Single Front-end]({{% relref "upgrading_single" %}}).

Then, create a database backup to replicate the upgraded state to the followers:

```default
$ onedb backup
MySQL dump stored in /var/lib/one/mysql_localhost_opennebula_2019-9-27_11:52:47.sql
Use 'onedb restore' or restore the DB using the mysql command:
mysql -u user -h server -P port db_name < backup_file
```

## Step 5. Upgrade OpenNebula in the Followers

Upgrade the HA followers as described in steps 4 to 9 of [Upgrading Single Front-end]({{% relref "upgrading_single" %}}).

## Step 6. Replicate Database and Configuration

Copy the database backup of the leader to each follower and restore it:

```default
$ scp /var/lib/one/mysql_localhost_opennebula_2019-9-27_11:52:47.sql <follower_ip>:/tmp
$ onedb restore -f /tmp/mysql_localhost_opennebula_2019-9-27_11:52:47.sql
MySQL DB opennebula at localhost restored.
```

Synchronize the configuration files to the followers:

{{< alert title="Note" type="info" >}}
Before copying, gather the `SERVER_ID` from your `/etc/one/oned.conf files` on each follower, then replace those values afterwards.{{< /alert >}} 

```default
$ rsync -r /etc/one root@<follower_ip>:/etc
$ rsync -r /var/lib/one/remotes/etc root@<follower_ip>:/var/lib/one/remotes
```

On each of the followers, ensure these folders are owned by the `oneadmin` user:

```default
$ chown -R oneadmin:oneadmin /etc/one
$ chown -R oneadmin:oneadmin /var/lib/one/remotes/etc
```

## Step 7. Start OpenNebula in the Leader and Followers

Before starting any Front-end, upgrade the hypervisor packages and restore custom monitoring probes on each Front-end as described in Steps 10 and 11 of [Upgrading Single Front-end]({{% relref "upgrading_single#step-10-upgrade-hypervisor-packages" %}}). Starting monitoring can synchronize remotes automatically, so the node packages must already be upgraded.

Start OpenNebula in the leader and followers using the system service manager as `root`. Keep the GUI and auxiliary services stopped until Host validation in Step 9 is complete.

{{< alert title="Important" type="info" >}}
If you stopped Apache/Nginx for FireEdge, restart it with the auxiliary services after Host validation in Step 9.{{< /alert >}}

## Step 8. Check Cluster Health

At this point the `onezone show` command should display all the followers active and in sync with the leader.

## Step 9. Update the Hypervisors

The hypervisor packages must already have been upgraded before Step 7. Now [synchronize the drivers]({{% relref "upgrading_single#sync-hypervisor-drivers" %}}), validate Host monitoring, and [restore Host states and auxiliary services]({{% relref "upgrading_single#step-13-enable-hosts" %}}) as described in the single Front-end guide.
