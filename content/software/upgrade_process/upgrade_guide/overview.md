---
title: "Overview"
date: "2025-02-17"
description:
categories:
pageintoc: "257"
tags:
weight: "1"
---

<a id="upgrade-overview"></a>

<!--# Overview -->

Keeping your OpenNebula up-to-date is very important, as you will receive the latest functionality and, more importantly, the latest security patches. It is possible to upgrade to the latest OpenNebula release from earlier versions.

## Hypervisor Compatibility

The upgrade procedure can be followed regardless of the hypervisor.

## How Should I Read This Chapter

You only need to read this chapter if you are upgrading OpenNebula to a newer release. Make sure you have read the [Release Notes]({{% relref "../../release_information/release_notes" %}}) and particularly the [Compatibility]({{% relref "../../release_information/release_notes/compatibility#compatibility" %}}) section first.

The first stop is the [Start Here]({{% relref "start_here#start-here" %}}) section that lays out the workflow needed to upgrade. The system will upgrade from the currently installed release to the latest release. If you need to upgrade from a version older than 6.0, please read [Upgrade from Previous Versions]({{% relref "upgrade_from_previous_versions#upgrade-from-previous" %}}). In case something goes awry you can always [restore OpenNebula]({{% relref "restoring_version#restoring-version" %}}) to the state previous to the update.

After the upgrade procedure you can continue using your upgraded OpenNebula Cloud.

{{< alert title="Important" type="info" >}}
You can upgrade to OpenNebula {{< version >}} from any previous installation of OpenNebula EE or CE.

OpenNebula version {{< version >}} includes migrators for the database ([`onedb`]({{% relref "upgrading_single/#step-8-upgrade-the-database-version" %}})) and for configuration files (`onecfg`, described in [Configuration Management]({{% relref "configuration_management_ee" %}})). The database migrators are shipped in the `opennebula-migration` package, and the `onecfg` tool with its configuration migrators in the main `opennebula` server package, which installs `opennebula-migration` as a dependency. They are available in both the Enterprise and Community Edition, and support migrating from all previous OpenNebula EE or CE versions.
{{< /alert >}}
