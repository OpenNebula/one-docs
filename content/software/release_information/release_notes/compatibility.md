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

This guide is aimed at OpenNebula 7.4.x users and administrators who want to upgrade to OpenNebula 7.6. The following sections summarize the new features and usage changes that should be taken into account or could perhaps cause confusion. You can check the upgrade process in the [corresponding section]({{% relref "software/upgrade_process/" %}}). If upgrading from previous versions, please make sure you read all the intermediate versions’ Compatibility Guides for possible pitfalls.

## Remote Script Directory Changes

The remote scripts directory on Hosts is now fixed to `/var/lib/one-remotes`. The `SCRIPTS_REMOTE_DIR` option has been removed from `oned.conf`; custom values no longer apply. Review custom scripts and absolute hook paths that reference `/var/tmp/one`. The default directory for remote hooks is now `/var/lib/one-remotes/hooks`.

Upgrade the `opennebula-node` packages on each Host before running `onehost sync`. The new Node packages create `/var/lib/one-remotes` and install the helper commands under `/usr/libexec/one`. See [Update the Hypervisors]({{% relref "upgrading_single#step-12-update-the-hypervisors" %}}) for the upgrade order.

The monitoring metrics database is migrated automatically from `/var/tmp/one_db` to `/var/lib/one-remotes-db` when Host monitoring starts. The legacy `/var/tmp/one` directory is left behind. Remove it only after all VMs using virtioFS filesystems have been powered off and on, or migrated, so their domains reference the new location.

## Authentication Driver and Password Changes

Password changes for LDAP and SAML users through the API are no longer allowed. The `oneuser create` and `onegroup create` commands also reject supplied passwords for these drivers. When changing a user's authentication driver to LDAP or SAML, do not supply a password.

For other destination drivers, a new password is required when `PASSWORD_REQUIRED` is enabled. If the setting is absent, it defaults to enabled. Review scripts and integrations that change authentication drivers or passwords.

## Whole-Vector Attribute Restrictions

[Restricted-attribute entries]({{% relref "oned#oned-conf-restricted-attributes-configuration" %}}) that name a complete vector, such as `DISK`, `NIC`, or `PCI`, now restrict that entire vector. These entries previously had no effect on vector attributes. Review existing restrictions, as users outside the `oneadmin` group can no longer add, remove, or change the restricted vectors. Use `VECTOR/ATTRIBUTE` entries when only individual attributes within a vector should be restricted.

Configuration migration removes `VM_RESTRICTED_ATTR = "PCI"` from `oned.conf`. Restore it only if restricting the complete PCI vector is intended.

## QEMU Guest Agent Monitoring Commands

The KVM monitoring probes no longer run `virsh` to query the guest agent; the commands defined in `/var/lib/one/remotes/etc/im/kvm-probes.d/guestagent.conf` are now sent through the libvirt Ruby bindings. The syntax of the file is preserved, but [custom commands]({{% relref "kvm_driver#custom-qemu-guest-agent-commands" %}}) are only accepted in the following form:

```default
<domain> '<json>' [--timeout <seconds>] [| <shell command>]
```

The JSON must be enclosed in single quotes. Other `virsh qemu-agent-command` options or shell constructs are not supported. If you have defined custom commands, review them after the upgrade.

## Sunstone Tab Configuration

Sunstone now loads navigation definitions from YAML files under `/etc/one/fireedge/sunstone/tabs/`. The former `/etc/one/fireedge/sunstone/tab-manifest.yaml` is no longer read. Review custom navigation definitions and move them into YAML files in the new directory.

## Default CLI Columns

The default `onevm list` output now includes `IP` and `VCPU` columns. Update scripts that parse table output by column position, or configure an explicit column layout. The default layout is defined in `/etc/one/cli/onevm.yaml`; see [CLI Views]({{% relref "cli_configuration#cli-views" %}}).

## OneDRS Python Dependencies

The OneDRS optimizer now requires PuLP 3.3.2 or PuLP 4.x. Earlier versions are rejected. If you maintain a custom Python environment for OneDRS, update this dependency before using the new optimizer.

With PuLP 4, the `COINMP` solver is no longer available. Review the `SOLVER` setting in `/etc/one/schedulers/one_drs.conf` and select an available solver, such as `CBC` or `GLPK`. See [Solver Configuration]({{% relref "drs#solver-configuration" %}}).

## OneSwap TLS Verification

OneSwap now verifies certificates and hostnames during automatic VDDK thumbprint discovery and datastore downloads, including hybrid striped downloads. Environments using private or self-signed certificates must configure the appropriate CA trust. Ruby/OpenSSL and curl may use different CA trust configurations.

The existing `--accept-cert` option explicitly disables verification for these connections. It does not disable VDDK thumbprint validation or control NetApp Shift TLS verification. See [TLS Certificate Verification]({{% relref "software/migration_from_vmware/oneswap#tls-certificate-verification" %}}).

## oVirt Datacenter Mapping

The oVirt API now represents the connected OpenNebula Zone as one datacenter, rather than representing each Cluster as a datacenter. Datacenter IDs and URLs are derived from the Zone ID. Review integrations that retain datacenter IDs or construct datacenter URLs from Cluster IDs, and refresh those references after the upgrade.

## Ruby 3.3 on AlmaLinux 9 and RHEL 9

The OpenNebula packages for AlmaLinux 9 and RHEL 9 are now built for Ruby 3.3 instead of the distribution default Ruby 3.0. Ruby 3.3 comes from the `ruby:3.3` module stream of the AppStream repository. The OpenNebula repository enables the stream automatically during the installation or upgrade of the Front-end and the hypervisor Nodes, no manual step is needed.

Take into account the following:

* The module stream replaces the system Ruby, i.e., `/usr/bin/ruby` is Ruby 3.3 after the upgrade. Review any other Ruby software running on the Front-end and the hypervisor Nodes.
* If a different `ruby` module stream was enabled manually, switch it with `dnf module switch-to ruby:3.3` first, otherwise the installation or upgrade fails on unresolved dependencies.
* Custom drivers, hooks and other integrations running on the Front-end need to be compatible with Ruby 3.3.
* The hypervisor Nodes need Ruby 3.3 as well, the Node packages depend on the bundled Ruby gems built for it.

<a id="sles15-ruby34"></a>
<a id="sles16"></a>

## SUSE Linux Enterprise Server 16

OpenNebula 7.6 supports SUSE Linux Enterprise Server 16, which replaces SUSE Linux Enterprise Server 15 as a supported platform. If upgrading a SLES 15 deployment, plan the transition to a supported operating system before upgrading OpenNebula. Review the [Platform Notes]({{% relref "platform_notes" %}}), including the operating system requirements for Front-ends and hypervisor Nodes.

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
