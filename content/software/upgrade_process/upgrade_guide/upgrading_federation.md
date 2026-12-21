---
title: "Upgrading Federated Instances"
date: "2025-02-17"
description:
categories:
pageintoc: "261"
tags:
weight: "5"
---

<a id="upgrade-federation"></a>

<!--# Upgrading a Federation -->

<!-- RELEASE CHECK, repeat for every new OpenNebula version:
Look at src/onedb/shared/<previous>_to_<new>.rb in the OpenNebula source.
- If `up` only returns true, the federated tables are unchanged: keep TYPE A active.
- If it changes anything: comment out TYPE A, uncomment TYPE B below and name
  the version that introduced the change.
The federated tables last changed in 6.2. -->

<!-- TYPE A. NO CHANGES IN FEDERATION TABLES -->

OpenNebula {{< version >}} does not modify the federation data model, so there are no federated tables to transfer between Zones. You can upgrade each Zone asynchronously, following the guide that matches its Front-end deployment:

- [Upgrading a Single Front-end Deployment]({{% relref "upgrading_single#upgrade-single" %}})
- [Upgrading an HA Cluster]({{% relref "upgrading_ha#upgrade-ha" %}})

Check that the federation is in sync, with all Zones at the same `FED_INDEX`, before and after the upgrade:

```default
$ onezone list
C   ID NAME                                         ENDPOINT                                      FED_INDEX
   101 S-US-CA                                      http://192.168.150.3:2633/RPC2                715438
   100 S-EU-GE                                      http://192.168.150.2:2633/RPC2                715438
*    0 M-EU-FR                                      http://192.168.150.1:2633/RPC2                715438
```

{{< alert title="Note" type="info" >}}
If you are upgrading a federation from a version earlier than 6.2, please contact your account manager at OpenNebula Systems, or alternatively open a ticket in the OpenNebula Systems [Support Portal](https://opennebula.zendesk.com).{{< /alert >}}

<!-- TYPE B. CHANGES IN FEDERATION TABLES

This version of OpenNebula introduces some changes in the federation data model. You need to coordinate the upgrade across zones and upgrade them at the same time.

## Step 1. Check Federation Status

Check that federation is in sync and all zones are at the same index (FED_INDEX):

```default
$ onezone list
C   ID NAME                                         ENDPOINT                                      FED_INDEX
   101 S-US-CA                                      http://192.168.150.3:2633/RPC2                715438
   100 S-EU-GE                                      http://192.168.150.2:2633/RPC2                715438
*    0 M-EU-FR                                      http://192.168.150.1:2633/RPC2                715438
```

It is a good idea to prevent any API access to the master zone during this step (e.g., by filtering out access to API).

Note: If you are upgrading from version 6.2+ you can use `onezone disable <zone_id>`.
## Step 2. Stop All Zones

Stop OpenNebula and any other related services you may have running, as described in Step 3 of Upgrading Single Front-end.

Important: If you are running FireEdge service behind Apache/Nginx, please also stop the Apache/Nginx service.
Warning: Make sure that every OpenNebula process is stopped. The output of `systemctl list-units | grep opennebula` should be empty.
## Step 3. Upgrade Master Zone

You can now upgrade the master zone:

> * [Follow the upgrading guide for single Front-end deployments]({{% relref "upgrading_single" %}})
> * [Follow the upgrading guide for High Availability clusters]({{% relref "upgrading_ha" %}})

## Step 4. Back up Federated Tables

Once the master zone has been updated, you need to export federated tables:

```default
$ onedb backup -v --federated
```

Important: If you are running MySQL you will need to supply connection parameters such as `--user` and `--password`, and `--host` if the database is not on localhost. Please refer to [the CLI Reference]({{% relref "../../../product/operation_references/command_line_interface/cli#cli" %}}) for further information.
## Step 5. Restore Federated Backup in Slave Zones

The backup that has been generated needs to be restored in all slave zones:

```default
$ scp <backup_file> <slave_ip>:/tmp
$ onedb restore <backup_file> -v --federated
```

## Step 6. Upgrade Slave Zones

You can now upgrade the slave zones:

> * [Follow the upgrading guide for single Front-end deployments]({{% relref "upgrading_single" %}})
> * [Follow the upgrading guide for High Availability clusters]({{% relref "upgrading_ha" %}})

You will restart OpenNebula in each zone as part of the upgrade. Once you finish upgrading your master, remove any access restriction to the API imposed in Step 1.

Note: If you are upgrading from version 6.2+ you can use `onezone enable <zone_id>`.
-->
