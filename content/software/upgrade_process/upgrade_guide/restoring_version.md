---
title: "Restoring Previous Version"
date: "2025-02-17"
description:
categories:
pageintoc: "262"
tags:
weight: "6"
---

<a id="restoring-version"></a>

<!--# Restoring Previous Version -->

Restoring the previous release requires the matching database, configuration and packages. Reinstalling older packages does not downgrade the database. Restoring a backup reverts database changes made after that backup was taken; account for any subsequent VM or storage operations before resuming management.

1. Stop OpenNebula and all related services used by the deployment. Keep them stopped while restoring the database, packages and configuration.
2. With OpenNebula {{< version >}} still installed, restore the **pre-upgrade** database backup using `onedb restore -f /path/to/database.backup`. Use the backup from before migration, not a backup created by a later consistency check.
3. Uninstall OpenNebula {{< version >}} and reinstall the previous versions of all installed OpenNebula components. Restore the corresponding node packages on the hypervisor Hosts before restarting Host monitoring.
4. Restore the complete pre-upgrade `/etc/one` and `/var/lib/one/remotes` trees, including custom probes, with their original ownership and permissions. Restore `/etc/onecfg.conf` from the same backup when it was present. The restored configuration and its version metadata must match the reinstalled release; do not retain configuration files introduced by the newer release.
5. Reload the systemd units and start the previous OpenNebula release. Keep Hosts disabled for scheduling while validating monitoring and synchronizing the restored drivers with `onehost sync --force` as `oneadmin` on the Front-end. Return Hosts to their recorded administrative states and restart the auxiliary services used by the deployment after validation.

For the backup contents and directory layout, see [Back up OpenNebula Configuration]({{% relref "upgrading_single#step-4-back-up-opennebula-configuration" %}}).
