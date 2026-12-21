---
title: "Compatibility Guide"
date: "2026-07-24"
description:
categories:
pageintoc: "247"
tags:
weight: "5"
---

<a id="compatibility"></a>

<!--# Compatibility Guide -->

This guide is aimed at OpenNebula 7.4.x users and administrators who want to upgrade to the latest version. The following sections summarize the new features and usage changes that should be taken into account or could perhaps cause confusion. You can check the upgrade process in the [corresponding section]({{% relref "software/upgrade_process/" %}}). If upgrading from previous versions, please make sure you read all the intermediate versions’ Compatibility Guides for possible pitfalls. If you are upgrading from 7.4.0 or 7.4.1, also read the [7.4 Compatibility Guide](https://docs.opennebula.io/7.4/software/release_information/release_notes/compatibility/), which covers the changes introduced in the 7.4 maintenance releases.

## Authentication Driver and Password Changes

Password changes for LDAP and SAML users through the API are no longer allowed. The `oneuser create` and `onegroup create` commands also reject supplied passwords for these drivers. When changing a user's authentication driver to LDAP or SAML, do not supply a password.

For other destination drivers, a new password is required when `PASSWORD_REQUIRED` is enabled. If the setting is absent, it defaults to enabled. Review scripts and integrations that change authentication drivers or passwords.

## TLS Certificates for Veeam

OpenNebula 7.6 uses the [Zone CA]({{% relref "product/operation_references/opennebula_services_configuration/service_certificates.md" %}}) by default for oVirtAPI and OneBEX, and OneBEX serves TLS on the Hosts itself. The NGINX proxy and `generate_certificate.sh` are no longer needed. The API now uses `pki.ca` for an external CA instead of `app.cert_path`.

Existing Veeam deployments need manual steps before the first backup after upgrading. Follow [Upgrade the TLS Setup from OpenNebula 7.4]({{% relref "product/cluster_configuration/backup_system/veeam.md#upgrade-the-tls-setup-from-opennebula-74" %}}).

- The NGINX site from 7.4 holds port `13015` on every Host. Remove it, or interactive backups fail.
- If oVirtAPI used the self-signed certificate created by the package, the upgrade switches to the Zone CA. Veeam must trust the new certificate.
- If you used your own certificates, the upgrade keeps them. Move the Host certificates to `/var/lib/one/pki/` or keep your proxy and disable `:port_ssl:` in `onebex-server.conf`.
- A separate oVirtAPI server now needs `oneadmin` credentials and an endpoint to reach `oned`.

## QEMU Guest Agent Monitoring Commands

The KVM monitoring probes no longer run `virsh` to query the guest agent; the commands defined in `/var/lib/one/remotes/etc/im/kvm-probes.d/guestagent.conf` are now sent through the libvirt Ruby bindings. The syntax of the file is preserved, but [custom commands]({{% relref "kvm_driver#custom-qemu-guest-agent-commands" %}}) are only accepted in the following form:

```default
<domain> '<json>' [--timeout <seconds>] [| <shell command>]
```

The JSON must be enclosed in single quotes. Other `virsh qemu-agent-command` options or shell constructs are not supported. If you have defined custom commands, review them after the upgrade.

## Remote Scripts Directory on the Hosts

The drivers and probes are now copied to the fixed directory `/var/lib/one-remotes` on the Hosts, instead of `/var/tmp/one`, and execute helper commands from `/usr/libexec/one`. Both locations are created by the `opennebula-node` packages. Take into account the following:

* The `SCRIPTS_REMOTE_DIR` option is gone from `/etc/one/oned.conf`, and a custom value is ignored after the upgrade.
* Upgrade the `opennebula-node` packages on the Hosts before running `onehost sync`, as described in the [upgrade guide]({{% relref "upgrading_single#step-12-update-the-hypervisors" %}}).
* The monitoring metrics database is migrated automatically from `/var/tmp/one_db` to `/var/lib/one-remotes-db` when Host monitoring starts.
* The legacy `/var/tmp/one` directory is left behind on the Hosts. Remove it once all Virtual Machines using virtioFS filesystems have been powered off/on or migrated, so their domains reference the new location.
* Remote hooks now run from the new directory. The upgrade removes the default `:remote_hook_base_path: /var/tmp/one/hooks` from `/etc/one/onehem-server.conf`, a custom path is kept.
* Review custom probes, hooks, and scripts that reference `/var/tmp/one`.

## Ruby 3.3 on AlmaLinux 9 and RHEL 9

The OpenNebula packages for AlmaLinux 9 and RHEL 9 are now built for Ruby 3.3 instead of the distribution default Ruby 3.0. Ruby 3.3 comes from the `ruby:3.3` module stream of the AppStream repository. The OpenNebula repository enables the stream automatically during the installation or upgrade of the Front-end and the hypervisor Nodes, no manual step is needed.

Take into account the following:

* The module stream replaces the system Ruby, i.e., `/usr/bin/ruby` is Ruby 3.3 after the upgrade. Review any other Ruby software running on the Front-end and the hypervisor Nodes.
* If a different `ruby` module stream was enabled manually, switch it with `dnf module switch-to ruby:3.3` first, otherwise the installation or upgrade fails on unresolved dependencies.
* Custom drivers, hooks and other integrations running on the Front-end need to be compatible with Ruby 3.3.
* The hypervisor Nodes need Ruby 3.3 as well, the Node packages depend on the bundled Ruby gems built for it.

<a id="sles15-ruby34"></a>

## Ruby 3.4 on SUSE Linux Enterprise Server 15

OpenNebula packages for SUSE Linux Enterprise Server 15 now run on Ruby 3.4 (`ruby3.4` package from the Basesystem module, available since SP7) instead of the distribution default Ruby 2.5. The new Ruby is installed automatically as a package dependency and all OpenNebula services, commands, and drivers use it, so no action is required.

The system default `/usr/bin/ruby` remains Ruby 2.5. Custom Ruby scripts, hooks, or drivers that load the OpenNebula Ruby libraries must be run with `/usr/bin/ruby.ruby3.4`.

## Virtual Routers With Floating IPv6 Addresses

OpenNebula 7.6 stores a Virtual Router’s static floating IPv6 address in `VROUTER_IP6`, leaving `IP6` for the VM’s own address. The upgrade migrates the floating address automatically, but running VMs need a new context disk to receive it as `ETHx_VROUTER_IP6`.

Use a Service Virtual Router appliance that supports IPv6 VRRP. For HA Virtual Routers, follow the procedure below on the standby VM first. Wait for it to rejoin the VRRP group before proceeding with the active VM.

After the upgrade, run `onevm show -x <VM_ID>` to check the VM’s NICs. If a NIC with `FLOATING_ONLY="NO"` still lists the floating address in `IP6`, [replace the VM]({{% relref "vrouter.md#managing-virtual-routers" %}}) using the existing Virtual Router.

Otherwise, refresh the VM’s context disk in three steps.

1. Run `onevm poweroff <VM_ID>`.
2. Wait for the VM to reach the `POWEROFF` state.
3. Run `onevm resume <VM_ID>`. OpenNebula rebuilds the context disk when the VM resumes.

Verify that the active VM has the floating IPv6 address and the expected routes.

## Other Changes

The configuration and data changes below are applied automatically by the upgrade:

* **LVM datastore migration**: `DS_MIGRATE` is set to `NO` for the `lvm` transfer driver in `/etc/one/oned.conf`, migrating VMs between LVM System Datastores is not supported.
* **Restricted attributes**: a restricted attribute without a subattribute, such as `VM_RESTRICTED_ATTR = "PCI"`, now protects the [complete vector attribute]({{% relref "oned#oned-conf-restricted-attributes-configuration" %}}). The upgrade removes the default `PCI` entry from `/etc/one/oned.conf`. Review any similar entries you have added, as they are now enforced.
* **`onevm list` output**: the IP and VCPU columns are now listed by default. Review scripts that parse the output.
* **OneForm**: `host` and `port` in `/etc/one/oneform-server.conf` are moved to `bind` and `port` under `server`, and the state of the existing Provisions is converted to the new format.
* **Sunstone configuration**: the tab manifest is split into one file per tab in `/etc/one/fireedge/sunstone/tabs/`, and the snapshot actions in the views are moved to the Snapshot tab. Review your customized views after the upgrade.
