---
title: "Migrating VMs with OneSwap"
date: "2026-06-12"
description: "The OneSwap command-line tool allows a convenient migration of Virtual Machines and appliances from VMware."
categories:
pageintoc: "268"
tags:
weight: "1"
---

<a id="oneswap"></a>

<!--# OneSwap -->

OpenNebula provides [OneSwap](https://github.com/OpenNebula/one-swap), a command-line tool designed to simplify migrating Virtual Machines from vCenter to OpenNebula. OneSwap has been used in the field with a 96% success rate in converting VMs automatically, greatly simplifying and speeding up the migration process.

OneSwap supports importing Open Virtual Appliances (OVAs) previously exported from vCenter/ESXi environments. The [Managing OVAs and VMDKs]({{% relref "import_ova" %}}) guide provides instructions, with complete examples.

{{< alert type="info" >}}
OneSwap is part of a set of tools and services designed to guide you in achieving a smooth transition from VMware. These include the [VMware Migration Service](https://support.opennebula.pro/hc/en-us/articles/18919424033053-VMware-Migration-Service), a complete guidance and support framework to help organizations define and execute their migration plan with minimal disruption to business operations. Further information is available in [Migrating from VMware to OpenNebula](https://support.opennebula.pro/hc/en-us/articles/17225311830429-White-Paper-Migrating-from-VMware-to-OpenNebula).
{{< /alert >}}

## Architecture and Requirements

OneSwap can be run directly on the OpenNebula frontend or on a **dedicated server**. Running it on a separate server is recommended for production environments as it isolates the migration workload and avoids impacting the OpenNebula frontend during large or concurrent migrations.

The OneSwap server must have network access to:

- **OpenNebula Front-end**: to execute CLI commands (`onevm`, `onedatastore`, etc.) and transfer converted images to the datastores.
- **vCenter/ESXi endpoint**: to connect to the vCenter API and export virtual machine disks.

Run `oneswap` on a dedicated server with sufficient disk space to buffer VM images during conversion. This server should have high-bandwidth connectivity to both the vCenter environment and the OpenNebula image datastores to minimize migration time.

{{< image path="/images/oneswap/oneswap_architecture.svg" alt="Architecture of the OneSwap Migration Tool" align="center" width="90%" mb="20px" border="false" >}}

## vCenter Permissions Requirements

OneSwap requires specific vCenter permissions depending on the conversion mode used. Below are the required privileges for vCenter 8.

### Minimum Permissions (All Conversion Modes)

**Datastore**:
- **Browse datastore** - Required to discover VMDK files and VM storage configuration
- Used by: All conversion modes (standard virt-v2v, custom, hybrid, clone)

**Network**:
- **Assign network** - Required to read VM NIC configuration and network mappings
- Used by: All conversion modes

**Resource**:
- **Assign virtual machine to resource pool** - Required to read VM placement and resource allocation
- Used by: All conversion modes

**Virtual machine > Change Configuration**:
- **Change Settings** - Required to read VM hardware configuration (CPU, RAM, disks)
- **Query unowned files** - Required to access VM configuration files
- Used by: All conversion modes

**Virtual machine > Edit Inventory**:
- **Create from existing** - Required to read VM metadata and state
- Used by: All conversion modes

**Virtual machine > Guest operations**:
- **Guest operation queries** - Required to read guest OS information, IP addresses, and installed tools
- Used by: All conversion modes

<a id="clone-mode-permissions"></a>

### Additional Permissions for Clone Mode (`--clone`)

**Datastore**:
- **Allocate space** - Required to provision storage for the cloned VM (thin provisioning)
- Used by: `--clone` mode only

**Folder**:
- **Create folder** - **CRITICAL** - Required to create the cloned VM in the same folder as the original
  - Without this permission, clone operations will fail with `FileLocked: Unable to access file since it is locked`
- Used by: `--clone` mode only

**Virtual machine > Edit Inventory**:
- **Create new** - Required to create the cloned VM
- **Remove** - Required to delete the clone after successful conversion
- Used by: `--clone` mode only

**Virtual machine > Provisioning**:
- **Clone virtual machine** - Required to execute the CloneVM_Task operation
- **Customize guest** - Required for VM customization during cloning
- Used by: `--clone` mode only

### Additional Permissions for Custom/Fallback/Hybrid Modes

**Datastore**:
- **Low level file operations** - Required to download VMDK files directly from datastores
- Used by: `--custom`, `--fallback`, `--hybrid` modes

### Permission Setup Example

Create a custom role in vCenter 8:

```
Role Name: OneSwap-Standard
Description: Minimum permissions for standard virt-v2v conversions

Permissions:
  - Datastore > Browse datastore
  - Network > Assign network
  - Resource > Assign virtual machine to resource pool
  - Virtual machine > Change Configuration > Change Settings
  - Virtual machine > Change Configuration > Query unowned files
  - Virtual machine > Edit Inventory > Create from existing
  - Virtual machine > Guest operations > Guest operation queries
```

For clone mode support, create an extended role:

```
Role Name: OneSwap-Clone
Description: Permissions for clone-based conversions (zero production impact)

Includes all permissions from OneSwap-Standard, plus:
  - Datastore > Allocate space
  - Folder > Create folder
  - Virtual machine > Edit Inventory > Create new
  - Virtual machine > Edit Inventory > Remove
  - Virtual machine > Provisioning > Clone virtual machine
  - Virtual machine > Provisioning > Customize guest
```

For download-based conversions (custom/fallback/hybrid):

```
Role Name: OneSwap-Download
Description: Permissions for custom conversion modes

Includes all permissions from OneSwap-Standard, plus:
  - Datastore > Low level file operations
```

**Important Notes**:
- Assign roles at vCenter root level with **"Propagate to children"** enabled
- For `--clone` mode, the VM **must NOT have any snapshots** (remove all snapshots before cloning)
- For `--delta` and `--esxi` modes, vCenter permissions are minimal as operations run via direct ESXi SSH

## Installation

The package `opennebula-swap`, provided on the official [OpenNebula Repositories]({{% relref "software/installation_process/frontend_installation/opennebula_repository_configuration.md" %}}), provides the command `oneswap`.

It can be installed in Ubuntu and Debian with

```
apt install opennebula-swap
```

And in Alma Linux and RHEL with

```
dnf install opennebula-swap
```

### System Requirements

The following packages must be installed on the conversion host:

| Package | Required for |
|---------|-------------|
| `virt-v2v` | All standard conversion modes |
| `guestfs-tools` | Context injection, `--virtio`, `--win-qemu-ga` (requires ≥ 1.49.9 for those options) |
| `qemu-img` | All conversion modes |
| `ovmf` | Migrating UEFI guests (provides OVMF firmware for x86-64); without it `virt-v2v` will fail with *"cannot find firmware for UEFI guests"* |
| `guestfish` / `virt-inspector` | Windows context injection and disk inspection |
| `nbdkit` (with VDDK plugin) | `--vddk` transfers; Debian/Ubuntu packages do not ship the VDDK plugin — see [VDDK Transfer Support](#vddk-transfer-support) |

When installing OneSwap via the provided packages all dependencies are installed automatically. If deploying from source, the dependencies listed in the table above must be installed manually using the system package manager.

### Requirements and recommended settings

OneSwap requirements for virtual conversion from VMware to OpenNebula are the following:
- OneSwap is only supported on Ubuntu 24.04 LTS, Debian 12 and Alma Linux/RHEL 9 servers. On previous versions of Ubuntu and Alma/RHEL some dependencies are outdated.
- A working OpenNebula environment with capacity enough to store imported images and VMs and a user with permissions on the destination datastores. Alternatively, conversion can be done with user `oneadmin` and set the right permissions in a posterior step. The destination user and group for the migrated objects can also be set with the `--one-user` and `--one-group` options.
- A vCenter endpoint with valid credentials to export the VMs.
  - The parameters `vcenter`, `vuser`, `vpass` and `port` must be specified.
  - If the vCenter endpoint uses a self-signed or untrusted SSL certificate, add the `--accept-cert` option (or set `:accept_cert: true` in the configuration file).
  - If Delta conversion mode is being used, the user running the `oneswap` command must have ssh passwordless access to the ESXi host where the VMs to convert are running.
- If oneswap is run on a different machine than the OpenNebula frontend, then the following components must also be configured:
  - Set up the transfer method options (oneswap parameters `http_transfer`, `http_host` and `http_port`).

{{< alert color="success" title="OneSwap configuration" >}}
Most OneSwap parameters can be configured on the file `/etc/one/oneswap.yaml` but **the user running `oneswap` must be able to run CLI commands on the destination OpenNebula frontend** (i.e. being able to run `onevm list`). If `oneswap` is ran from the frontend as `oneadmin` user this works directly.
{{< /alert >}}

{{< alert color="warning" title="OpenNebula CLI" >}}
If `oneswap` runs from a server different than OpenNebula frontend, [check the documentation]({{% relref "command_line_interface#cli-configuration" %}}) about installing the CLI commands and export the variables `ONE_XMLRPC` and `ONE_AUTH` accordingly.<br/>
Normally that means populating the file `$HOME/.one/one_auth` with `username:password` and adding `export ONE_XMLRPC=http://opennebula_frontend:2633/RPC2` on the user profile, but it is recommended to check the documentation.
{{< /alert >}}

### Optional requirements and required tools

- A VDDK library (VMware VDDK or OpenVDDK) is recommended to improve disk transfer speeds. VMware VDDK can be downloaded from [Broadcom developer portal](https://developer.broadcom.com/sdks/vmware-virtual-disk-development-kit-vddk/latest/); its version **MUST** match the vCenter version. See [VDDK Transfer Support](#vddk-transfer-support) for OpenVDDK.
- It is recommended to increase the vCenter API timeout to avoid request timeouts while converting big VMs. By default this value is 120 minutes and can be changed in vCenter at "Administration -> Deployment -> Client Configuration", allowing values up to 1440 minutes (24 hours).
- The following libraries/programs must be installed
  - `libguestfs` library, version must be >= 1.50
  - `libvirt` library, version should be >= 8.7.0
  - `virt-v2v`, stable version
- For [Migrating with NetApp Shift](#migrating-with-netapp-shift), `virt-v2v-in-place` must be available on `PATH`, and the source NFS datastore must be mounted on the OneSwap server. No VDDK library is needed, since the disks are converted on the storage side and are never transferred through the conversion host.

Ubuntu 24.04 and AlmaLinux/RHEL 9 provide up to date versions of the packages.

<a id="vddk-transfer-support"></a>

### VDDK Transfer Support

OneSwap supports two VDDK implementations:

- **VMware VDDK:** VMware's proprietary Virtual Disk Development Kit.
- **OpenVDDK:** An open-source alternative compatible with the nbdkit VDDK plugin. See the [upstream project](https://github.com/openvddk/openvddk) for installation instructions.

`--vddk` transfers require the nbdkit VDDK plugin, which Debian/Ubuntu packages do not ship (on RHEL install the `nbdkit-vddk-plugin` package). To build and install it, run once on each migration host (as root):

```
/usr/lib/one/oneswap/scripts/setup_nbdkit_vddk.sh
```

The script builds the nbdkit version matching the installed distro package and copies only the VDDK plugin into nbdkit's plugin directory. It requires internet access, or an internal mirror via the `NBDKIT_REPO_URL` environment variable.

VDDK mode is also required for VMware vSAN-backed VMDKs. vSAN disks are object-backed and are not available through the classic vCenter datastore `*-flat.vmdk` download path used by the non-VDDK and hybrid transfer modes.

VDDK can also be used with `--delta` for the initial/base disk transfer on non-vSAN VMware datastores.

To convert VMs stored on a vSAN datastore, configure VDDK in `/etc/one/oneswap.yaml`:

```yaml
:vddk_path: '/opt/vmware-vix-disklib-distrib/'
```

or pass it on the command line:

```bash
oneswap convert VM_NAME --vddk /opt/vmware-vix-disklib-distrib/
```

Delta and hybrid modes are currently not supported for vSAN-backed disks. Use full conversion with VDDK for vSAN-backed VMs.

#### Optional VDDK configuration

Use `--vddk-config /path/to/vddk.conf` to pass an optional configuration file to either VMware VDDK or OpenVDDK. This requires VDDK transfer mode (`--vddk` or `:vddk_path:`), and the file must exist and be readable by the user running OneSwap. Without this option, existing behavior remains unchanged.

Alternatively, configure it in `/etc/one/oneswap.yaml`:

```yaml
:vddk_path: '/opt/openvddk/lib64'
:vddk_config: '/path/to/vddk.conf'
```

For a standard VDDK transfer:

```bash
oneswap convert VM_NAME --vddk /opt/openvddk/lib64 \
--vddk-config /path/to/vddk.conf
```

The configuration file also applies to Delta initial/base transfers on supported non-vSAN datastores. For Delta prepare:

```bash
oneswap convert VM_NAME --delta --delta-prepare \
--vddk /opt/openvddk/lib64 --vddk-config /path/to/vddk.conf
```

Delta commit and cleanup do not use the VDDK configuration file.

Example configuration for VMware VDDK:

```text
vixDiskLib.nfcAio.Session.BufSizeIn64KB = "32"
```

Example configuration for OpenVDDK:

```text
OpenVDDK.nbd.sessions = "4"
vixDiskLib.nfcAio.Session.BufSizeIn64KB = "32"
```

The buffer value `32` corresponds to a 2 MiB NFC buffer. `OpenVDDK.nbd.sessions` controls the number of NFC sessions used for reading a disk. These are examples, not universal recommended values: more sessions and larger buffers can improve throughput but consume additional resources. Faster VMDK reads do not necessarily result in proportional improvements in total migration time. See the [OpenVDDK tuning guide](https://github.com/openvddk/openvddk/blob/main/docs/TUNING.md) for additional parameters.

### Non-root libguestfs appliance

When OneSwap is executed as a non-root user, for example `oneadmin`, libguestfs may invoke `supermin` to build an appliance from the host kernel. If the active kernel image under `/boot/vmlinuz-*` is readable only by root, `supermin` can fail with:

```text
cp: cannot open '/boot/vmlinuz-...-generic' for reading: Permission denied
libguestfs: error: /usr/bin/supermin exited with error status 1
```

To avoid relying on local kernel image permissions, configure OneSwap to use a prebuilt libguestfs appliance:

```bash
cd /var/lib/one
wget https://download.libguestfs.org/binaries/appliance/appliance-1.56.0.tar.xz
tar -xJf appliance-1.56.0.tar.xz
mv appliance libguestfs-appliance
chown -R oneadmin:oneadmin libguestfs-appliance
```

The appliance version can be adjusted to a newer available version from the [libguestfs appliance directory](https://download.libguestfs.org/binaries/appliance/).

Configure the appliance path in `/etc/one/oneswap.yaml`:

```yaml
:libguestfs_path: /var/lib/one/libguestfs-appliance
```

Alternatively, pass the path on the command line:

```bash
oneswap convert VM_NAME --libguestfs-path /var/lib/one/libguestfs-appliance
```

Validate that libguestfs can start with the prebuilt appliance as the OneSwap user:

```bash
sudo -u oneadmin -H bash -lc 'LIBGUESTFS_PATH=/var/lib/one/libguestfs-appliance libguestfs-test-tool'
```

The expected result is:

```text
===== TEST FINISHED OK =====
```

If `/dev/kvm` exists, add the OneSwap user to the `kvm` group to allow libguestfs to use hardware virtualization:

```bash
usermod -aG kvm oneadmin
```

If `/dev/kvm` is not present, hardware virtualization or nested virtualization must be enabled. Otherwise libguestfs may fall back to TCG and run much slower.

### Required software for migrating Windows Virtual Machines

There are two requirements to convert Windows Virtual Machines:
- [VirtIO ISO drivers](https://fedorapeople.org/groups/virt/virtio-win/direct-downloads/stable-virtio/virtio-win.iso) are required when the converted Windows VM uses VirtIO block devices (`vd`). Store the ISO on the host where OneSwap runs and configure its path with `:virtio_path` in `/etc/one/oneswap.yaml` or pass `--virtio /path/to/virtio-win.iso`.
- [RHsrvany, an Open Source srvany implementation](https://github.com/rwmjones/rhsrvany) to create the needed Windows services during the migration.
  - In Alma Linux and RHEL this package is a dependency of OneSwap and will be installed automatically
  - In Ubuntu [the package can be downloaded from fedoraproject.org](https://kojipkgs.fedoraproject.org/packages/mingw-srvany/1.1/11.eln153/noarch/mingw-srvany-redistributable-1.1-11.eln153.noarch.rpm). <br/>

For example:

```yaml
:virtio_path: /usr/local/share/virtio-win/virtio-win.iso
```

When a Windows guest is going to use the `vd` device prefix and no VirtIO ISO is configured, OneSwap displays a warning before starting the conversion. The warning does not stop the conversion, but the resulting VM may fail to boot if the required storage drivers are not already installed in the guest.

For compatibility with older versions of virt-v2v the following symlinks are needed

```
ln -s /usr/share/virt-tools /usr/local/share/virt-tools
ln -s /usr/share/virtio-win /usr/local/share/virtio-win
```

{{< alert color="success" title="Installing RHsrvany on Ubuntu" >}}
Github page for the project provides instructions about how to decompress the package for Ubuntu. At the moment of writing the procedure is

```
apt install -y rpm2cpio

wget -nd -O srvany.rpm https://kojipkgs.fedoraproject.org/packages/mingw-srvany/1.1/11.eln153/noarch/mingw-srvany-redistributable-1.1-11.eln153.noarch.rpm

rpm2cpio srvany.rpm | cpio -idmv \
  && mkdir /usr/share/virt-tools \
  && mv ./usr/i686-w64-mingw32/sys-root/mingw/bin/*exe /usr/share/virt-tools/
```
{{< /alert >}}

### Windows CompactOS Support

Windows guests that use NTFS system compression (CompactOS / WOF) fail conversion with `inspection could not detect the source guest` / `No root device found`, because the ntfs-3g inside the libguestfs appliance cannot read WOF-compressed system files. You can check a guest from an elevated prompt with:

```
compact /compactos:query
```

To enable CompactOS support, run once on each migration host (as root):

```
/usr/lib/one/oneswap/scripts/setup_ntfs_wof.sh
```

The script reuses an already installed `ntfs-plugin-80000017.so`, or you can provide one explicitly:

```
/usr/lib/one/oneswap/scripts/setup_ntfs_wof.sh --plugin /path/to/ntfs-plugin-80000017.so
```

On AlmaLinux/RHEL 9, install the packaged plugin first:

```
dnf install ntfs-3g-system-compression
```

If no plugin is available, Debian/Ubuntu hosts build the [ntfs-3g-system-compression](https://github.com/ebiggers/ntfs-3g-system-compression) plugin from source. In all cases, the plugin is added to a `supermin.d` overlay so it is included in the libguestfs appliance automatically.

The Debian/Ubuntu source-build fallback requires internet access, or an internal mirror configured through the `NTFS_WOF_REPO_URL` environment variable.

## Migrating Virtual Machines

OneSwap supports three different modes for the migration of Virtual Machines:
- **Regular mode** (non-delta)
  - **Requires VMs to be powered-off** (neither suspended or hibernating)
  - **VMs to convert must not have any snapshot**
- **Clone mode** (`--clone`) avoids powering off the original VM
  - OneSwap performs a **full clone** of the VM in vCenter (named `<vm_name>-clone`, created powered off) and converts the clone, so the **original VM keeps running untouched**.
  - The original VM **must not have any snapshots** before cloning.
  - The clone is automatically deleted after a successful conversion. If the cleanup fails, a warning is shown and the clone must be removed manually.
  - Requires the additional vCenter permissions described in [Additional Permissions for Clone Mode](#clone-mode-permissions).
- **Delta mode** (`--delta`) is intended for low-downtime migrations (slower)
  - **VMs must be powered on**
  - Requires passwordless root SSH access to the ESXi host where the VM runs.
  - OneSwap creates a snapshot of the running VM, transfers and converts the base disks while the VM keeps running, and shuts down the source VM only for the final delta synchronization. The total downtime is reported at the end of the migration.
  - When VMware Tools are available and running, OneSwap requests a graceful guest shutdown and waits until the VM is confirmed to be powered off before copying the final delta. If VMware Tools are unavailable, OneSwap falls back to a hard power-off.

### On Linux VMs
- The virtual machine must have the kernel headers installed. The name of the package may differ on each distribution, for instance, in Ubuntu the package to install is `linux-headers` and in Alma Linux is `kernel-headers`.
- The guest kernel version must support virtio drivers (kernel 2.6.30 or greater, which was issued on 2009-07-09).
- virt-v2v tool does not support updating GRUB2, if the following message is shown during the conversion process:

```
WARNING: could not determine a way to update the configuration of Grub2
```

booting the VM from a rescue CD and fixing grub may be necessary.

### On Windows VMs
- Fast startup must be disabled (Control Panel -> Power Options -> Advanced power settings)
- Installing [VirtIO Storage and Network drivers (available at their github)](https://github.com/virtio-win/virtio-win-pkg-scripts/blob/master/README.md) before the conversion will improve conversion times. If not, they will be injected later.
- Officially, Windows 2016 and onwards **require** UEFI boot.
- Windows VMs can only be converted with virt-v2v style transfer (`--custom` will fail with `Windows is not supported in OpenNebula's Custom Conversion process`, and `--fallback` will fail if the custom conversion is triggered).
- If the guest uses NTFS system compression, see [Windows CompactOS Support](#windows-compactos-support).
- When the converted guest is detected as Windows, OneSwap automatically tunes the resulting OpenNebula VM Template following KVM best practices for Windows:
  - Enables Hyper-V enlightenments (`HYPERV=YES` plus the corresponding Hyper-V clock and feature flags in `RAW`), along with ACPI, APIC, PAE and LOCALTIME features.
  - Sets the CPU model to `host-passthrough` unless a CPU model was specified, the machine type to `q35` unless a machine type was specified, and the architecture to `x86_64`.
  - Configures a `virtio` video device, a USB tablet input device for proper mouse handling, SCSI disk bus and automatic virtio multi-queue.
  - Adds `REPORT_READY` and `TOKEN` to the context section, and sets `GUEST_AGENT=YES` if `--win-qemu-ga` was used.

### Virtual machines with UEFI BIOS
OneSwap normally detects if the VM boots in UEFI mode and sets up the OpenNebula template accordingly (including Secure Boot detection), but in some strange cases autodetection may fail. The firmware paths configured in the template can be customized with the `--uefi-path` and `--uefi-sec-path` options (by default OneSwap uses the OVMF firmware files shipped by the distribution, e.g. `/usr/share/OVMF/OVMF_CODE_4M.fd` on Ubuntu). If autodetection fails, modify the following options on the OpenNebula template:
- CPU architecture: `x86_64`
- Machine type: `q35`
- UEFI firmware: UEFI (for secure firmware the box must be checked)
  - In step 2 of the wizard **Advanced options** choose the **OS & CPU** tab:

  {{< image
    pathDark="/images/sunstone/misc/dark/os_cpu.png"
    path="/images/sunstone/misc/light/os_cpu.png"
    alt="Setting up UEFI boot after oneswap migration" align="center" width="90%" mb="20px"
  >}}
  - Scroll down to the **Boot** section and adjust the settings:

  {{< image
    pathDark="/images/sunstone/misc/dark/machine_settings.png"
    path="/images/sunstone/misc/light/machine_settings.png"
    alt="Setting up UEFI boot after oneswap migration" align="center" width="90%" mb="20px"
  >}}

## `oneswap` usage

The `oneswap` tool provides three commands:

| Command | Description |
| --- | --- |
| `oneswap list <object>` | List vCenter objects (`vms`, `datacenters`, `clusters`), or NetApp Shift `blueprints` |
| `oneswap convert <vm_name>` | Convert one (or a batch of) vCenter Virtual Machines |
| `oneswap import` | Import an OVA as a VM or a VMDK as an Image (see [Managing OVAs and VMDKs]({{% relref "import_ova" %}})) |

For convenience, it is a good practice to populate the `/etc/one/oneswap.yaml` file with the values that will apply for most migrated VMs (vCenter credentials, datastore, network, transfer options, etc.). If the user running oneswap has no permissions to edit the file, it can be copied, modified and `oneswap` executed with the parameter `--config-file NEW_CONFIG_FILE.yaml`. Options given on the command line are merged with the ones in the configuration file.

OneSwap logs all the operations to `/var/log/one/oneswap.log`. To increase the log verbosity, set the environment variable `ONE_SWAP_DEBUG` before running the command.

### Listing vCenter resources

Before migrations, `oneswap` can query vCenter VMs, Data Centers and Clusters (vCenter 7, 8 and 9 are supported):

| Command | Output |
| --- | --- |
| `oneswap list datacenters` | Lists Data Centers |
| `oneswap list clusters [--datacenter DCName]` | List Clusters (can filter by Data Center) |
| `oneswap list vms [--datacenter DCName [--cluster ClusterName]]` | List VMs on vCenter. Cluster needs the Data Center name. |

The VM listing shows for each VM its vCenter reference, name, power state, ESXi host, CPU, memory and the capacity of each of its disks. The list can be filtered with the following options:

- `--name text`: filter by VM name containing `text`.
- `--datacenter text` / `--cluster text`: filter by Data Center / Cluster name.
- `--state vm_state`: filter VMs by their power state: `poweroff`, `running` or `suspended`.

When NetApp Shift is configured, `oneswap list vms` only shows the VMs Shift can convert and adds the Shift resource group each one is in, and `oneswap list blueprints` becomes available. See [Migrating with NetApp Shift](#migrating-with-netapp-shift).

### Transfer methods

There are four methods to transfer the images from vCenter/ESXi to the conversion host:

- **vCenter API** (default)
  - The disks are downloaded by `virt-v2v` through the vCenter API (`vpx://`). No extra options are needed, but it is usually the slowest option.
- **VDDK Library** (`--vddk /path/to/lib`)
  - Use VMware VDDK or OpenVDDK for potentially faster disk transfers.
  - Requires the nbdkit VDDK plugin, see [VDDK Transfer Support](#vddk-transfer-support).
  - Can be combined with `--delta` for the initial/base disk transfer on non-vSAN VMware datastores.
- **ESXi Direct SSH transfer** (`--esxi`, `--esxi-user`, `--esxi-pass`)
  - Copy the disk via SSH from the ESXi host, which may be useful if the vCenter download is slow. Incompatible with VDDK.
  - The vCenter credentials are still required to gather the VM information.
- **Hybrid** (`--hybrid`)
  - Use the [RbVmomi2](https://github.com/ManageIQ/rbvmomi2) library to download the image locally, then convert it with a local `virt-v2v` run.
  - Fast, but requires extra disk space as it copies the image. Incompatible with `--custom`, `--esxi` and `--vddk`.

Hybrid datastore downloads can optionally use multiple HTTP Range requests in parallel with `--download-stripes N` or `:download_stripes: N` in `oneswap.yaml`. The default value is `1`, which keeps the existing single-stream behavior. Values greater than `1` apply only to hybrid datastore transfers and require `--hybrid`. If HTTP Range support is not available, OneSwap falls back to the standard single-stream download.

For example:

```bash
oneswap convert VM_NAME --hybrid --download-stripes 4
```

All four methods move the disk data through the OneSwap server. For VMs stored on NetApp ONTAP, [Migrating with NetApp Shift](#migrating-with-netapp-shift) converts the disks on the storage side instead, removing the transfer phase altogether. It cannot be combined with any of the transfer options above.

A custom conversion option (`--custom`) is also provided, which is only recommended as a fallback, that does not use virt-v2v. It relies on RbVmomi2, using `qemu-img` and `virt-customize`/`guestfish` to prepare the image for OpenNebula. It can be useful for guest distributions which are not supported by virt-v2v or which fail to convert, but it does not support Windows guests. With `--fallback`, OneSwap first attempts the virt-v2v conversion and automatically retries with the custom conversion process if it fails. `--fallback` and `--custom` cannot be combined.

### TLS Certificate Verification

OneSwap uses different TLS verification mechanisms depending on the connection type:

| Component | Certificate verification |
|-----------|--------------------------|
| vCenter API (SOAP/REST) | Certificates and hostnames are verified by default using Ruby/OpenSSL. |
| virt-v2v (`vpx://`) | Certificate verification is handled by libvirt and can be disabled with `--accept-cert`. |
| VDDK thumbprint discovery | The vCenter certificate and hostname are verified before retrieving the thumbprint, unless `--accept-cert` is used. |
| VMware VDDK / OpenVDDK | The selected VDDK library validates connections using the supplied certificate thumbprint. |
| Single-stream datastore downloads | curl verifies certificates by default; `--accept-cert` disables verification. |
| Hybrid striped downloads | HTTP Range probes and parallel workers use the same curl TLS verification policy. |

For production, use certificates issued by a trusted CA and ensure the vCenter hostname or IP address matches the certificate. Ruby/OpenSSL, curl, and libvirt may use different CA trust configurations.

{{< alert color="warning" title="Certificate verification" >}}
`--accept-cert` (or `:accept_cert: true` in `oneswap.yaml`) disables TLS certificate verification for supported VMware connections. This is insecure and should only be used when certificate verification cannot be configured. It does not disable VDDK thumbprint validation or control NetApp Shift TLS verification.
{{< /alert >}}

### Converting Virtual Machines

The basic conversion of a single VM only requires the VM name and the vCenter credentials (which can also be stored in `/etc/one/oneswap.yaml`):

```
VOPTS='--vcenter 12.34.56.78 --vuser Administrator@vsphere.local --vpass changeme123'

# Convert a virtual machine
oneswap convert vm-1234 $VOPTS [--fallback|--custom] [--network ID] [--datastore ID]

# Convert a virtual machine transferring directly from ESXi
oneswap convert vm-1234 $VOPTS --esxi 12.34.56.79 --esxi-pass changeme123 [--esxi-user root]

# Convert a vCenter virtual machine using VMware VDDK or OpenVDDK
oneswap convert vm-1234 $VOPTS --vddk /path/to/vddk-lib

# Convert without powering off the original VM (clone mode)
oneswap convert vm-1234 $VOPTS --clone

# Convert a running VM with low downtime (delta mode, requires passwordless SSH to the ESXi host)
oneswap convert vm-1234 $VOPTS --delta

# Convert a running VM with low downtime using VDDK for the initial/base disk transfer
oneswap convert vm-1234 $VOPTS --delta --vddk /path/to/vddk-lib

# Convert using OpenNebula Custom Conversion (no virt-v2v)
oneswap convert vm-1234 $VOPTS --custom

# Convert through NetApp Shift (disks converted on the ONTAP side)
oneswap convert vm-1234 $VOPTS --shift https://12.34.56.80 --shift-user admin \
  --shift-pass changeme123 --shift-mount /mnt/shift
```

The conversion creates one OpenNebula Image per VM disk (named `<vm_name>_<index>`, in the Image Datastore selected with `--datastore`, default ID `1`) and a VM Template with the equivalent capacity (CPU, vCPU, memory), NICs, firmware and graphics configuration. Disk conversion takes place in the working directory (`--work-dir`, default `/var/tmp`), where a subdirectory is created for each VM; with `--delete-after` the leftover conversion directory is removed once the images are transferred. The disk format can be selected with `--format` (`qcow2`, the default, or `raw`), and a custom `virt-v2v` executable can be set with `--v2v-path`.

#### Batch conversion

Multiple VMs can be converted sequentially in a single run, either from a file or inline:

```
# One VM name per line; empty lines and lines starting with # are ignored
oneswap convert --vm-list /path/to/vms.txt $VOPTS [--fallback|--custom|--hybrid]

# Comma-separated list of VM names
oneswap convert --vms vm-web-01,vm-db-01,vm-app-01 $VOPTS [--fallback|--custom|--hybrid]
```

The VMs are converted one at a time; if a conversion fails, the batch continues with the remaining VMs. At the end, a summary is printed with the total number of VMs requested, the successful conversions and the list of failed VMs. The command exits with code `0` if all the VMs were converted successfully and `1` otherwise. The positional VM name, `--vms` and `--vm-list` are mutually exclusive.

#### Estimating Migration Time with Dry Run

OneSwap can estimate the expected duration of a migration without converting the VM:

```bash
oneswap convert VM_NAME --dry-run
```

The dry-run estimate reports the expected time for the main phases:

* source export
* disk conversion
* OpenNebula image import
* total estimated duration

By default, OneSwap uses configured fallback transfer rates. The estimate becomes more accurate when benchmark data or previous conversion metrics are available.

To measure the OpenNebula image import speed, run:

```bash
oneswap convert VM_NAME --dry-run --benchmark-import
```

This creates a temporary raw file and imports it as a temporary OpenNebula Image to measure the real import speed. The temporary image and local benchmark file are removed automatically after the benchmark finishes.

To measure the source export speed from the VMware datastore, run:

```bash
oneswap convert VM_NAME --dry-run --benchmark-export
```

This creates a temporary benchmark file on the VMware datastore, downloads it through the same source transfer path, records the measured speed, and removes the temporary file afterward.

The benchmark results are stored in the OneSwap work directory and reused by later dry-run estimates. For HTTP transfers, OneSwap uses import benchmark metrics or configured fallback values for future estimates; real HTTP import timings from full conversions are not reused as trusted metrics.

With `--shift`, the dry run does not estimate durations, since OneSwap performs neither the source export nor the disk conversion. It checks everything the Shift conversion needs instead, see [Checking a batch with dry run](#checking-a-batch-with-dry-run).

#### Staged Delta Migration

Delta mode can be executed as a single command:

```bash
oneswap convert VM_NAME --delta
```

For planned maintenance windows, the same workflow can also be split into explicit stages.

First, prepare the base disk while the source VM keeps running:

```bash
oneswap convert VM_NAME --delta --delta-prepare
```

This creates a VMware snapshot, clones and transfers the base disk, converts it locally, and writes the prepared delta state. The source VM keeps running, but the VMware snapshot remains active until the migration is committed or cleaned up.

After the prepare phase, estimate the final downtime/import-ready time:

```bash
oneswap convert VM_NAME --dry-run --delta
```

This refreshes the current delta size from the active VMware snapshot and estimates the final phase, including:

* copying the remaining delta
* applying the delta to the prepared disk
* guest OS morph/customization
* OpenNebula image import
* template creation

For a more accurate OpenNebula import estimate, the import benchmark can also be used with the delta dry-run:

```bash
oneswap convert VM_NAME --dry-run --delta --benchmark-import
```

When ready for the maintenance window, commit the prepared migration:

```bash
oneswap convert VM_NAME --delta --delta-commit
```

During the commit, OneSwap shuts down the source VM and waits until it is confirmed to be powered off before copying the final delta. When VMware Tools are available and running, a graceful guest shutdown is requested; otherwise, OneSwap falls back to a hard power-off. If the shutdown fails or the VM does not reach the powered-off state within the allowed timeout, the migration fails instead of continuing with the final delta copy.
Once the source VM is powered off, OneSwap copies and applies the final delta to the prepared disk, performs the remaining guest customization, imports the image into OpenNebula, creates the VM Template, and removes the OneSwap VMware snapshot.

If the prepared migration should be cancelled, clean it up with:

```bash
oneswap convert VM_NAME --delta --delta-cleanup
```

This removes the OneSwap-created VMware snapshot, the temporary ESXi clone directory, and the local prepared delta state. Do not leave the prepared snapshot active indefinitely, because the delta can continue growing while the source VM is running.

{{< alert color="warning" title="Delta prepare snapshot" >}}
After `--delta --delta-prepare`, the source VM keeps running with an active VMware snapshot. Always finish with either `--delta --delta-commit` or `--delta --delta-cleanup`.
{{< /alert >}}

#### Prechecks

Before starting a conversion, OneSwap runs a set of prechecks against the destination OpenNebula cloud and the conversion host, and aborts early when:

- The target Image Datastore does not have enough free space for the VM disks.
- An Image named `<vm_name>_<n>` or a VM Template named after the VM already exists in OpenNebula.
- The OpenNebula Virtual Network passed with `--network` does not exist.
- `--vddk` is used but the nbdkit VDDK plugin is not installed (see [VDDK Transfer Support](#vddk-transfer-support)).

For Windows guests, OneSwap also warns when:

- the conversion host lacks CompactOS/WOF support (see [Windows CompactOS Support](#windows-compactos-support));
- the effective disk device prefix is `vd` and no VirtIO driver ISO is configured through `virtio_path` or `--virtio`.

The missing VirtIO ISO warning is informational and does not stop the conversion. Continuing without the drivers may result in a Windows VM that cannot boot from its VirtIO disk.

The prechecks can be skipped with `--skip-prechecks`.

OneSwap also requires the source VM to be powered off and free of VMware snapshots, since `virt-v2v` reads the live VMDKs. Those two preconditions do not apply in [Shift mode](#migrating-with-netapp-shift), where the disks have already been converted on the storage side and OneSwap only reads qcow2 files from the mount.

If OpenNebula fails to allocate an Image or VM Template during the import phase, OneSwap reports the full error returned by the OpenNebula API and stops the current conversion. It does not continue with an invalid object ID or wait for an Image that was not created. Converted local disks are preserved according to the existing failed-conversion cleanup behavior.

#### Network mapping

For each NIC of the source VM, OneSwap looks for an OpenNebula Virtual Network whose `VCENTER_NETWORK_MATCH` attribute matches the name of the vCenter network the NIC is attached to. If no network matches, the OpenNebula Virtual Network ID passed with `--network` is used as a fallback (a comma-separated list of IDs, one per NIC, can also be passed). The NIC addresses copied from vCenter can be controlled with:

- `--skip-ip`: do not pull the IP addresses from vCenter to be created in OpenNebula.
- `--skip-mac`: do not pull the MAC addresses from vCenter to be created in OpenNebula.

#### Contextualization and guest packages

OneSwap injects the [OpenNebula context packages]({{% relref "kvm_contextualization#kvm-contextualization" %}}) into the guest, automatically detecting the operating system. The packages are searched by default in `/usr/share/one/context`, and a different directory can be set with `--context-package`. The injection behavior can be tuned with the following options:

- `--inject-dns host|ip`: pass `host` to copy the conversion host's `/etc/resolv.conf` into the guest, or pass one or more comma-separated DNS server IPs (e.g. `8.8.8.8` or `8.8.8.8,1.1.1.1`) to generate a custom `resolv.conf`. Useful when the guest needs working DNS resolution on first boot.
- `--context-min-free MB`: minimum free space (in MB) required on the guest root filesystem before context injection. If free space is below this threshold OneSwap warns and skips the injection. Set to `0` to disable the check. Default: `1024`.
- `--context-fail-on-low-space`: fail the disk conversion instead of warning and skipping when the guest root filesystem free space is below `--context-min-free`.
- `--context-timeout SECONDS`: maximum time allowed for each context injection command before it is aborted. Set to `0` to disable. Default: `600`.
- `--disable-contextualization`: remove the default contextualization options in the OpenNebula template (by default Network and SSH contextualization are enabled).

For Enterprise Linux 8, 9 and 10 guests, OneSwap installs the local context RPM directly with `dnf` and does not bootstrap EPEL. Repository access may still be used by `dnf` to resolve package dependencies, but unavailable repositories are skipped with short timeouts to avoid unnecessarily delaying context injection.

The `qemu-guest-agent` package is not required by `one-context` itself. It is used by OpenNebula for guest-agent-based functionality such as filesystem freeze, VM execution and guest monitoring. During `one-context` installation, OneSwap suppresses recommended/weak dependencies so that `qemu-guest-agent` is not installed as a side effect of contextualization. Use `--qemu-ga` to explicitly request installation of the QEMU Guest Agent in a migrated Linux guest.

Additional guest software can be injected during the conversion:

- `--virtio /path/to/iso`: full path of the VirtIO driver ISO used to inject storage and network drivers into Windows guests. Configure this option when Windows disks use the `vd` device prefix; otherwise the converted VM may fail to boot if the drivers are not already installed.
- `--virt-tools /path/to/virt-tools`: path to the directory containing `rhsrvany.exe`, defaults to `/usr/local/share/virt-tools` (see [Required software for migrating Windows Virtual Machines](#required-software-for-migrating-windows-virtual-machines)).
- `--win-qemu-ga /path/to/iso`: install the QEMU Guest Agent into a Windows guest.
- `--qemu-ga`: explicitly install the `qemu-guest-agent` package into a Linux guest.
- `--remove-vmtools`: inject a firstboot script that removes VMware Tools from the guest on its first boot in OpenNebula (supported for both Linux and Windows guests, including Windows Server 2025).

{{< alert type="info" >}}
With `--custom` conversions, injecting VirtIO drivers or the Windows QEMU Guest Agent requires `virt-customize` >= 1.49.9.
{{< /alert >}}

#### Ownership and placement in OpenNebula

By default the migrated objects belong to the user running the OpenNebula CLI commands. The following options control the ownership and scheduling of the created Images and VM Template:

- `--one-user user` / `--one-group group`: assign the migrated objects (Images, VM Template) to this OpenNebula user/group (name or numeric ID).
- `--one-cluster id`: ID of the OpenNebula Cluster the VM Template should be scheduled to.
- `--one-host id`: ID of the OpenNebula Host the VM Template should be scheduled to.
- `--one-sys-ds id`: ID of the System Datastore in OpenNebula the VM should be scheduled to.
- `--one-ds-cluster id`: ID of the Cluster in OpenNebula the System Datastore should be scheduled to.

#### Customizing the created VM Template

The capacity and devices of the created VM Template default to the values read from vCenter, and can be overridden with:

- `--cpu cpus` / `--vcpu vcpus`: physical CPU / vCPU values to set in OpenNebula. Default is to match the CPU cores in vCenter.
- `--memory-max memorymb` / `--vcpu-max vcpumax`: maximum memory (MB) and vCPU values for hot resize. Memory/CPU Hot Add must be enabled in VMware (when enabled in vCenter, hot resize is configured automatically in the template).
- `--cpu-model model_type`: set a specific CPU model in OpenNebula. Default is none (for Windows guests, `host-passthrough` is set automatically).
- `--cpu-features features`: comma-separated list of CPU model features to set in `CPU_MODEL/FEATURES`. Requires a nonempty CPU model configured with `--cpu-model` or `:cpu_model` in the configuration file, including for Windows guests.
- `--machine machine_type`: set the KVM machine type in `OS/MACHINE`, for example `q35`.
- `--dev-prefix prefix`: the dev prefix to use on the disks in OpenNebula (e.g. `sd`, `hd`, `vd`, `xvd`). Default is none (Windows disks default to `vd`).
- `--persistent-img`: make the created images persistent in OpenNebula.
- `--img-wait sec`: the amount of time to wait for each image to be created in OpenNebula. Default is 120 seconds.
- `--graphics-type type`: graphics type to enable in OpenNebula (`vnc`, `sdl`, `spice`), with the related `--graphics-listen`, `--graphics-port`, `--graphics-keymap`, `--graphics-password` and `--graphics-command` options.
- `--uefi-path /path/to/uefi` / `--uefi-sec-path /path/to/uefi.secboot`: paths to the UEFI (Secure Boot) firmware files to be configured in the VM template for UEFI guests.
- `--root option`: choose the root filesystem to be converted when the guest has several (`ask`, `single`, `first` or `/dev/sdX`). Default: `first`.

An explicit machine type takes precedence over the automatic `q35` selection for UEFI and Windows guests. Without an explicit value, OneSwap sets `OS/MACHINE` to `q35` for UEFI or Windows guests and leaves it unset for BIOS Linux guests.

You can also configure these options in `/etc/one/oneswap.yaml`. Command-line values override the corresponding YAML settings. For example, to define a target hardware profile:

```yaml
:cpu_model: 'Skylake-Server-noTSX-IBRS'
:cpu_features:
  - arch-capabilities
  - ssbd
  - stibp
  - md-clear
:machine: 'q35'
```

`:cpu_features` accepts a YAML array, as shown above, or a comma-separated string. The equivalent command-line options are:

```shell
oneswap convert <vm_name> --machine q35 \
    --cpu-model Skylake-Server-noTSX-IBRS \
    --cpu-features arch-capabilities,ssbd,stibp,md-clear
```

### Migrating with NetApp Shift

When the source VMs are stored on NetApp ONTAP, the disk conversion can be delegated to a [NetApp Shift Toolkit](https://docs.netapp.com/us-en/netapp-solutions/shift-toolkit/shift-overview.html) appliance instead of being performed by `virt-v2v` on the conversion host. Shift converts the VMDKs into qcow2 on the storage side using FlexClone, so **the disk data never travels through the OneSwap server**. This removes the transfer phase entirely, which is normally the longest part of a migration.

OneSwap drives the whole process through the Shift API, so once the appliance is installed there is no need to log in to the Shift UI. It creates the Shift sites if they are missing, creates a resource group and a blueprint for each batch of VMs, runs the conversion, and then does the rest of the migration as in the other modes: it reads the VM properties from vCenter, prepares the guest (OS morph, contextualization, VirtIO, QEMU Guest Agent), creates the OpenNebula Images and builds the VM Template.

{{< alert color="warning" title="Shift is a separate product" >}}
The NetApp Shift Toolkit is licensed and operated by NetApp, and is not part of OpenNebula. OneSwap only drives an appliance that is already deployed.
{{< /alert >}}

#### Prerequisites

On the Shift side:

- A deployed Shift Toolkit appliance, reachable from the OneSwap server, and its admin credentials.
- The VMs on an **NFS datastore** backed by an ONTAP volume that is in use by vCenter. Only VMs with every disk on NFS can be converted, and the VMs of one batch must all be on the same datastore.

Optionally:
- Two **sites**: a source site for the vCenter (plus the ONTAP behind it) and a destination site with hypervisor KVM on the same ONTAP. OneSwap uses them if they already exist, matching the source site by the vCenter name or address. Otherwise it creates whichever is missing, when given the ONTAP cluster management address and credentials (`--shift-ontap`, `--shift-ontap-user`, `--shift-ontap-pass`); the source site gets the `--vcenter` credentials. They can also be created in the Shift UI.


On the OneSwap server:

- The **source NFS datastore mounted locally**, with the mount point passed with `--shift-mount`. Shift writes the converted disks at the root of the ONTAP volume behind it: `<vm_name>.qcow2` for the first disk and `<vm_name>_1.qcow2`, `<vm_name>_2.qcow2`, … for the rest. Mount it with `lookupcache=positive`, so that the NFS client does not remember that a file was missing; without it, disks Shift has just written can take up to a minute to appear on the mount:

  ```bash
  mount -o lookupcache=positive <ontap-lif>:/<volume> /mnt/shift
  ```

- OneSwap takes the ONTAP volume name from the end of the datastore's NFS path. If the volume is mounted somewhere other than its default junction path, pass its name with `--shift-volume`.
- `virt-v2v-in-place` must be installed. On some distributions it lives in `/usr/libexec` and that directory must be added to `PATH`.
- **vCenter credentials are still required.** The CPU, memory, firmware, NICs and tags used to build the VM Template come from vCenter even though the disks do not. The vCenter Site can also be created this way.
- The mount point and the working directory (`--work-dir`) must not overlap, since the cleanup routines delete inside the working directory.

#### Configuration

All the Shift options can be set in `/etc/one/oneswap.yaml`, so that the commands only need the VM names. For example:

```yaml
:shift: 'https://12.34.56.80'
:shift_user: 'admin'
:shift_pass: 'changeme123'
:shift_mount: '/mnt/shift'
:shift_ontap: '12.34.56.81'
:shift_ontap_user: 'admin'
:shift_ontap_pass: 'changeme123'
:shift_ignore_running_vms: true
:shift_cleanup: true
```

{{< alert type="info" >}}
An uncommented `:shift:` in `oneswap.yaml` puts **every** `oneswap convert` run into Shift mode, and makes `oneswap list vms` show the Shift details described below.
{{< /alert >}}

The full list of options is in [Shift options](#shift-options). The examples below pass them on the command line instead:

```bash
VOPTS='--vcenter 12.34.56.78 --vuser Administrator@vsphere.local --vpass changeme123'
SOPTS='--shift https://12.34.56.80 --shift-user admin --shift-pass changeme123 --shift-mount /mnt/shift'
SOPTS="$SOPTS --shift-ontap 12.34.56.81 --shift-ontap-user admin --shift-ontap-pass changeme123"
```

#### Listing the VMs

With Shift configured, `oneswap list vms` still lists the VMs from vCenter, but only those Shift can convert (every disk on NFS), with their datastore and the Shift resource group each one is already in:

```bash
oneswap list vms $VOPTS $SOPTS
```

A VM can only be in one resource group, so a VM already in one cannot be put in a new batch until that group is deleted (see [Converting a VM again](#converting-a-vm-again)). VMs created since Shift last discovered the vCenter show as `(not discovered)`; listing or converting them makes OneSwap rediscover the source site once, which takes a few seconds. Before the vCenter has a Shift source site, the listing says so and leaves out the resource group column.

#### Checking a batch with dry run

With `--shift`, `--dry-run` does not estimate durations. Instead it runs every check a conversion would make and prints what it would do, without creating anything on Shift, converting or importing:

```bash
oneswap convert --vms vm-web-01,vm-db-01 $VOPTS $SOPTS --dry-run
```

It checks:

- OpenNebula, and that the Image Datastores can take the disks.
- That the VMs exist in vCenter.
- The Shift sites, or that they would be created.
- That Shift has discovered the VMs, and that none of them is already in a resource group.
- The datastore, ONTAP volume and export Shift writes to, and that `--shift-mount` is that export.
- Which VMs are running.

It then shows the resource group and blueprint it would create, and whether the disks would be moved into the Image Datastore or copied (see [Importing the converted disks](#importing-the-converted-disks)). Every problem is listed, not just the first one, and the command exits with code `1` if there is any.

#### Converting

```bash
# Convert one VM
oneswap convert vm-web-01 $VOPTS $SOPTS

# Convert a batch in one Shift execution, then import the VMs one by one
oneswap convert --vms vm-web-01,vm-db-01 $VOPTS $SOPTS
oneswap convert --vm-list wave1.txt $VOPTS $SOPTS
```

Each run:

1. Checks OpenNebula, then the Shift sites, creating them if needed.
2. Creates a resource group and a blueprint holding exactly the requested VMs, named `oneswap-<date>-<time>-rg` and `oneswap-<date>-<time>-bp`. A single VM gets a blueprint of its own; how many VMs go in a batch is up to you, OneSwap sets no limit. If Shift refuses the blueprint, the resource group is deleted again, so the same command can simply be re-run.
3. Runs the Shift compliance check (see [Power state](#power-state)). A new blueprint is given 20 seconds to settle first, and OneSwap waits up to 5 minutes for the result.
4. Triggers the blueprint execution in `convert` mode, which converts all the VMs in parallel, and waits for it to finish. OneSwap prints each step as Shift starts it, one line per VM for the steps that run in parallel, and every five minutes the step a long one is still on. The wait is unbounded by default; interrupt it with Ctrl+C, or set a ceiling in seconds with `:shift_wait_timeout:` in `oneswap.yaml`.
5. Waits up to 5 minutes for the converted disks to show up on the mount.
6. For each VM: runs `virt-v2v-in-place` on its disks, then contextualizes, creates the Images and builds the VM Template exactly as the other modes do. If an import fails, the batch continues with the remaining VMs, as in [Batch conversion](#batch-conversion).
7. With `--shift-cleanup`, once every VM is imported, deletes what the run left on Shift and on the mount (see [Converting a VM again](#converting-a-vm-again)).

OneSwap logs in to Shift once per run, reuses that session for every call and logs out when it exits. If Shift ends the session during a long wait, OneSwap logs in again and carries on.

{{< alert color="warning" title="The OS morph modifies the converted disks" >}}
`virt-v2v-in-place` and the contextualization run **directly against the qcow2 files on the mount**, with no local copy, so that terabyte-sized disks do not need to fit on the conversion host. This modifies Shift's output. Importing the same disks twice would morph an already-morphed guest; to start again from the source VM, convert it again with a new blueprint.
{{< /alert >}}

If virt-v2v fails to morph a guest, OneSwap prints a warning with the command that failed and its error, and imports the disks without the morph so the guest can be fixed by hand. `--shift-strict-morph` fails the VM instead.

#### Power state

The two Shift operations disagree about whether the source VMs should be running:

- The **compliance check** expects the VMs to be powered **on**, and reports powered-off ones as failed. The conversion then succeeds anyway, so OneSwap only prints that check as a warning. Any other failed check stops the run, naming the check and the VMs. `--shift-skip-compliance` skips the check altogether.
- The **convert execution** expects them to be powered **off**, and is rejected otherwise with `ERSCSTEX022`, listing the VMs that are still running. It checks every VM in the blueprint, not only the ones being imported.

So powered-off VMs need nothing extra, and running ones need the override:

```bash
# Any mix of running and powered-off VMs; the running ones are converted from a snapshot
oneswap convert --vms vm-web-01,vm-db-01 $VOPTS $SOPTS --shift-ignore-running-vms
```

`--shift-ignore-running-vms` is the same override as the **Continue** button in the Shift UI prompt. Shift then converts from a point-in-time snapshot, so the resulting disks are crash-consistent rather than quiesced. That is acceptable for most guests but not for databases or other write-heavy workloads; powering the VM down first remains the safer option. When the execution is rejected for this reason, OneSwap names the flag in the error so the run can be retried directly.

Importing is unaffected by power state: once the disks exist, OneSwap only reads qcow2 files from the mount.

#### Importing the converted disks

Shift's qcow2 files are presented non-sparse even though they are in the ONTAP volume: a 25 GiB disk holding 8 GiB of data is a 25 GiB file with holes. OpenNebula imports a disk by reading the whole file, and over NFS the holes are read as zeros, so it reads all 25 GiB.

When OneSwap runs on the OpenNebula front-end and the Image Datastore uses `DS_MAD=fs`, OneSwap puts the disks into their Images itself instead. It creates an empty qcow2 Image of each disk's size, then:

- **moves** the disk over it, when the datastore's directory is on the Shift mount (see below). A rename takes no time at any size. The Image is made persistent, since it is the only copy of the disk.
- otherwise **copies** it in with `qemu-img convert`, which reads only the data the disk holds (8 GiB of the 25 above) and writes a sparse copy.

Neither goes through OpenNebula's copy, so the datastore's `SAFE_DIRS` does not need to include the Shift mount. With `--http-transfer` or another kind of datastore, OpenNebula imports the disks as usual, and `SAFE_DIRS` must include the mount; OneSwap checks that before converting.

A rename only works within one mount (and ONTAP refuses it across qtrees), so for the move the datastore directory has to be a plain directory on the Shift mount, linked into place, not a second mount:

```bash
mount -o lookupcache=positive <ontap-lif>:/<volume> /mnt/shift   # the one mount, volume root
mkdir -p /mnt/shift/one/100                                       # plain directory, not a qtree
ln -s /mnt/shift/one/100 /var/lib/one/datastores/100
```

Only the front-end needs the mount; the KVM hosts get the Images through the datastore's transfer driver, as usual. OneSwap checks all of this before each VM by renaming a probe file, and copies otherwise, printing why. If an import fails after a disk was moved, the disk is moved back before the Images are deleted.

#### Converting a VM again

By default OneSwap deletes nothing on Shift: the resource group, the blueprint and any converted disks left on the mount stay until removed. Since a VM can only be in one resource group, converting it again first needs the group holding it deleted.

With `--shift-cleanup` (or `:shift_cleanup: true`), once every VM of the run has been imported, OneSwap clears the blueprint's executions, deletes the blueprint and its resource groups, and deletes the converted disks still on the mount (moved disks are already gone). A blueprint whose resource groups also hold VMs the run did not import is kept. A later run for the same VMs then creates a new blueprint, and Shift converts them again from their current disks.

A blueprint only converts its VMs once: Shift rejects a second execution of it (`ERSCSTEX009`, `ERSCSTEX019`). OneSwap therefore checks the blueprint state first. If it has already converted, the existing disks on the mount are reused; if an execution is still running, OneSwap attaches to it and waits instead of starting another. If Shift says the VMs are converted but their disks are no longer on the mount, OneSwap fails and points to `--shift-cleanup`.

To clean up everything on the appliance at once, see [Shift scripts](#shift-scripts).

#### Using a blueprint from the Shift UI

A blueprint built in the Shift UI can be executed instead of having OneSwap create one, with `--shift-blueprint`. One execution converts **every** VM in its resource groups, regardless of which ones are then imported, so check what the blueprint covers first:

| Command | Output |
| --- | --- |
| `oneswap list blueprints` | Blueprints on the appliance, their resource groups and VM count |
| `oneswap list vms --shift-blueprint NAME` | The VMs that blueprint would convert |

```bash
oneswap list blueprints $SOPTS
oneswap list vms $SOPTS --shift-blueprint bp1

SOPTS="$SOPTS --shift-blueprint bp1"

# Convert and import every VM in the blueprint
oneswap convert $VOPTS $SOPTS

# Import only some of them, in the given order (the blueprint still runs once)
oneswap convert --vms vm-web-01,vm-db-01 $VOPTS $SOPTS

# Import more VMs later; the blueprint is not executed again
oneswap convert vm-app-01 $VOPTS $SOPTS

# Import without contacting Shift at all (disks known to be on the mount)
oneswap convert vm-web-01 $VOPTS $SOPTS --shift-skip-conversion
```

With `--shift-blueprint`, the VM name is **optional**: with no VM name, `--vms` or `--vm-list`, OneSwap imports every VM in the blueprint. Requested names are checked against the blueprint before anything else happens, so a typo fails immediately instead of after the conversion. `--shift-cleanup` deletes a blueprint from the Shift UI too, once all of its VMs are imported.

#### Guests that `virt-v2v` cannot convert

`virt-v2v-in-place` only recognizes the guest operating systems it supports, and rejects the rest with `virt-v2v is unable to convert this guest type`. Alpine Linux is one example. OneSwap then warns and imports the disks unmorphed (unless `--shift-strict-morph` is set). Such guests frequently boot under KVM unmodified because VirtIO is already built into the kernel, so the OS morph can be skipped up front:

```bash
oneswap convert alpine-vm $VOPTS $SOPTS --shift-skip-morph
```

The disks are then imported exactly as Shift produced them. Contextualization and Image creation still run.

#### Shift scripts

Two scripts for the Shift appliance itself are installed in `/usr/lib/one/oneswap/scripts`. Both read `:shift:`, `:shift_user:`, `:shift_pass:` and `:shift_verify_cert:` from `/etc/one/oneswap.yaml`, or from the file named in the `CONFIG` environment variable.

```bash
# List every blueprint, resource group and site on the appliance; deletes nothing
/usr/lib/one/oneswap/scripts/shift_reset.rb

# Delete them all, after typing the appliance address to confirm
/usr/lib/one/oneswap/scripts/shift_reset.rb --delete

# Same, without asking
/usr/lib/one/oneswap/scripts/shift_reset.rb --delete --yes

# Download the appliance's logs of the last 24 hours (or the last 6) as a zip
/usr/lib/one/oneswap/scripts/shift_logs.rb
/usr/lib/one/oneswap/scripts/shift_logs.rb 6

# Use another configuration file
CONFIG=/root/shift.yaml /usr/lib/one/oneswap/scripts/shift_reset.rb
```

`shift_reset.rb` starts Shift over empty. It deletes every blueprint with its executions, every resource group and every site, including those created in the Shift UI or by other tools. Converted disks, OpenNebula Images and the VMs in vCenter are left alone, and the next `oneswap convert` creates the sites again (given the ONTAP options). It is a separate script so that wiping the appliance is always a deliberate step; `--shift-cleanup` only deletes the blueprint its own run used.

{{< alert color="warning" title="shift_reset.rb deletes everything on the appliance" >}}
Do not run `shift_reset.rb --delete` on an appliance that is also used for other migrations, outside OneSwap.
{{< /alert >}}

When Shift refuses or fails a request, its own logs usually explain why more precisely than its API error. `shift_logs.rb` saves them as a zip in the current directory; the conversion steps are in `recovery-combined-<date>.log`. The zip is also what NetApp support asks for.

#### Shift options

| Option | Description |
| --- | --- |
| `--shift server` | Appliance URL, scheme and host only (the service ports are added per request) |
| `--shift-user`, `--shift-pass` | Shift credentials |
| `--shift-mount path` | Local mount point of the source NFS datastore, where Shift writes the converted disks |
| `--shift-volume name` | ONTAP volume behind the datastore, when its NFS path does not end in the volume name |
| `--shift-ontap host` | ONTAP cluster management address; with the two options below, missing Shift sites are created |
| `--shift-ontap-user`, `--shift-ontap-pass` | ONTAP credentials, for creating the Shift sites |
| `--shift-blueprint name` | Execute this blueprint from the Shift UI instead of creating one |
| `--shift-verify-cert` | Verify the appliance's TLS certificate, see below |
| `--shift-ignore-running-vms` | Convert even if VMs in the blueprint are powered on |
| `--shift-skip-compliance` | Skip the compliance check, still trigger the blueprint |
| `--shift-skip-conversion` | Do not contact Shift at all; import disks already present on the mount |
| `--shift-skip-morph` | Import the converted disks without running `virt-v2v-in-place` |
| `--shift-strict-morph` | Fail a VM whose OS morph fails, instead of importing it unmorphed with a warning |
| `--shift-cleanup` | After every VM is imported, delete the blueprint, its resource groups and the leftover disks |

All of them can also be set in `oneswap.yaml` as `:shift:`, `:shift_user:`, `:shift_cleanup:` and so on, along with `:shift_wait_timeout:`.

Shift appliances ship self-signed certificates, so OneSwap accepts them by default. `--shift-verify-cert` verifies the appliance's certificate against the system trust store instead (add a private CA with `update-ca-trust` or `update-ca-certificates`, or point `SSL_CERT_FILE` at a bundle). It also makes the sites OneSwap creates have Shift verify the vCenter and ONTAP certificates, against Shift's own trust store.

#### Compatibility with other OneSwap features

Shift replaces the transfer and disk-conversion phases, so it cannot be combined with the options that implement those phases. OneSwap rejects the following combinations before doing any work:

| Incompatible with `--shift` | Reason |
| --- | --- |
| `--vddk`, `--esxi`, `--hybrid`, `--download-stripes` | [Transfer methods](#transfer-methods) move the disks to the conversion host; Shift converts them on the storage side, so no transfer takes place |
| `--custom`, `--fallback` | Alternative `virt-v2v` conversion paths, replaced by Shift |
| `--delta`, `--delta-prepare`, `--delta-commit`, `--delta-cleanup` | [Staged Delta Migration](#staged-delta-migration) is a different low-downtime strategy, based on VMware snapshots and ESXi SSH access |
| `--clone` | Clone mode exists to convert a running VM; Shift addresses that with `--shift-ignore-running-vms` |

Everything else behaves as usual, with a few differences worth noting:

- **Prechecks.** The OpenNebula-side [prechecks](#prechecks) (datastore space, name collisions, network) run normally. The powered-off and no-snapshot preconditions are **not** applied, because OneSwap never reads the VMware disks in this mode, and Shift's own clone leaves a snapshot behind.
- **Batch conversion.** `--vms` and `--vm-list` work as described in [Batch conversion](#batch-conversion), except that the whole batch is converted by one Shift execution, before the VMs are imported one by one.
- **Dry run.** `--dry-run` checks the batch instead of estimating durations, see [Checking a batch with dry run](#checking-a-batch-with-dry-run).

### Running OneSwap on a dedicated server

When `oneswap` runs on a server different from the OpenNebula frontend, the converted images cannot be registered from a local path. In this case OneSwap can serve the converted disks to the frontend over HTTP:

- `--http-transfer`: transfer images over HTTP. OneSwap starts a temporary HTTP server during the image registration.
- `--http-host host`: IP of the OneSwap machine the frontend will download the images from. Autodetected if not specified.
- `--http-port port`: port of the temporary HTTP server. Default: `29869`.

Using an alternative OpenNebula endpoint (`--endpoint`) requires HTTP transfer to be enabled. Make sure the OpenNebula frontend can reach the OneSwap server on the configured port.

For dry-run import benchmarks and real image imports from a dedicated OneSwap server, the OpenNebula frontend must be able to reach the OneSwap server on `--http-host` and `--http-port`.

Local path image registration is only safe when OneSwap runs on the OpenNebula frontend or when the work directory is shared with the frontend. Use HTTP transfer for dedicated OneSwap servers.