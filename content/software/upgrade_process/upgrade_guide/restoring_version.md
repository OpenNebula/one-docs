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

If for any reason you need to restore your previous OpenNebula, follow these steps:

1. Stop OpenNebula and any other related services, as described in [Step 3 of Upgrading Single Front-end]({{% relref "upgrading_single#step-3-stop-opennebula" %}}).
2. With OpenNebula {{< version >}} still installed, restore the database backup taken before the upgrade with `onedb restore -f <backup_file>`. The `onedb` command can't downgrade a database that has already been upgraded.
3. Uninstall OpenNebula {{< version >}}, and install your previous version again.
4. Copy back the backups of `/etc/one` and `/var/lib/one/remotes/etc` you made before the upgrade to restore your configuration.
5. Start OpenNebula and the related services.
6. If you already upgraded the hypervisor Hosts, install the previous version of the `opennebula-node` packages on them and update the drivers with `onehost sync --force`.
