---
title: 'Updating Virtual Machine Configuration'
linkTitle: 'Updating VM Configuration'
---

<!--------------------------- README ----------------------------->
<!-- This document contains an automatically generated table    -->
<!-- Table source: assets/tables/vm_update_methods.csv          -->
<!-- Add rows to the source CSV to update the rendered table;   -->
<!-- rows with only the first cell filled become section groups.-->
<!---------------------------------------------------------------->

Use the following table to find the API, CLI, and Sunstone methods for updating an existing Virtual Machine. Availability depends on the VM state, virtualization driver, permissions, and configuration. Use the filter to find a method.

The state columns indicate whether a request can be accepted in the stable `RUNNING` or `POWEROFF` state. **YES** does not mean that the running guest changes immediately. **Partial** indicates support with the restrictions described in the notes; for GUI coverage, it indicates that Sunstone exposes only selected attributes. Other supported states and transient states, such as `BACKUP` and `BACKUP_POWEROFF` for backup cancellation, are listed in the notes.

For `one.vm.updateconf`, configuration can be stored while a VM is running. On KVM, virtual hardware changes take effect after poweroff and resume. Context changes can be applied live when supported by the guest's contextualization service, and backup configuration changes affect subsequent backup operations. `FEATURES/MIGRATE_AUTO_CONVERGE` and `FEATURES/MIGRATE_COMPRESSED` apply to subsequent live migrations. `BACKUP_CONFIG` is supplied in the update template and stored under `VM/BACKUPS/BACKUP_CONFIG` in VM information.

`onevm updateconf` replaces configuration by default. Use `--append` to preserve omitted settings and sections. Include the existing `GRAPHICS` section when replacing configuration on a running VM; removing it requires powering off or undeploying the VM first. See [Updating the Virtual Machine Configuration]({{% relref "product/virtual_machines_operation/virtual_machines/vm_resources.md#vm-updateconf" %}}) for the update modes and contextualization restrictions.

## VM Configuration Update Methods Reference

{{< vm-methods-table >}}
