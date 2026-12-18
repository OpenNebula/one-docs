---
title: "Veeam Backup (EE)"
linkTitle: "Veeam (EE)"
weight: "4"
---

<a id="vm-backups-veeam"></a>


The OpenNebula-Veeam&reg; Backup Integration exposes an **oVirt-compatible REST API** through the oVirtAPI server component, allowing Veeam to connect to OpenNebula as if it were an oVirt/RHV hypervisor. Veeam discovers OpenNebula resources through oVirtAPI and pulls backup data from hypervisors through the OpenNebula Backup Exporter (OneBEX). This integration enables image-level backups — incremental backups based on Changed Block Tracking (CBT) — and granular restores such as full VM and file-level restores from the Veeam console. This integration is exclusive to the OpenNebula Enterprise Edition (EE).

## Features

| Area               | Benefit                        | Description                                                                                                           |
|--------------------|--------------------------------|-----------------------------------------------------------------------------------------------------------------------|
| Data Protection    | Agentless, Image-Level Backups | Protect entire VMs without installing or managing agents inside the guest OS.                                         |
| Efficiency         | Incremental Backups (CBT)      | Leverages Change Block Tracking (CBT) via the API to back up only the data that has changed, reducing backup windows. |
| Native Integration | Uses Standard Veeam Workflow   | Connect OpenNebula as a standard "oVirt" hypervisor in Veeam. No additional custom Veeam plug-ins are required.       |
| Recovery           | Flexible Restore Options       | Enables Full VM restores, instant VM recovery, and file-level restores directly from the Veeam B&amp;R console.       |
| Automation         | Full Discovery                 | Veeam automatically discovers and displays the OpenNebula Cluster hierarchy (Clusters, Hosts, VMs, and storage).      |
| Portability        | VMWare import                  | Enables restoring Virtual Machines backed up in Veeam from VMWare into OpenNebula.                                    |

## Compatibility

The oVirtAPI module is compatible with the Veeam Backup & Replication version specified in the [Platform Notes]({{% relref "../../../software/release_information/release_notes/platform_notes/#monitoring-and-backups" %}}).

The following table summarizes the supported backup modes for each storage system:

| Storage      | Full | Incremental |
|--------------|------|-------------|
| File (qcow2) | Yes  | Yes         |
| File (raw)   | No†  | No†         |
| Ceph (RBD)   | Yes  | Yes         |
| LVM          | Yes  | Yes         |
| NetApp       | No†  | No†         |
| PureFA       | No†  | No†         |

<sup>†</sup> File (raw) and NetApp backup modes were supported in previous OpenNebula versions, such as 7.0 and 7.2. In OpenNebula version 7.4, they are not supported by the current OneBEX-based integration, but are planned to be supported in future maintenance releases.

### Volatile Disk Backups

Volatile disks cannot be backed up by default. To back up volatile disks, enable this functionality in the OpenNebula Virtual Machine configuration by setting the `BACKUP_VOLATILE` parameter to `YES`. Otherwise, the disk is not listed in Veeam. For more information about volatile disk backups in OpenNebula, see the [backup documentation page]({{% relref "product/virtual_machines_operation/virtual_machine_backups/operations.md" %}}).

## Limitations

The following is a list of the limitations affecting the Veeam integration with OpenNebula:

- The KVM appliance deployed by Veeam does not include context packages. To configure the appliance network, either manually choose any available free IP in the management network or set up a DHCP service.
- Alpine Virtual Machines cannot be backed up.
- During upload image transfers, you may see a warning message stating `Unable to use transfer URL for image transfer: Switched to proxy URL. Backup performance may be affected`. This is expected and shouldn't affect performance.
- Spaces are not allowed in Virtual Machine names in the integration. Avoid using them, even if they are allowed in OpenNebula itself, to prevent issues when performing in-place restores.

If you encounter other issues or bugs, check the [Known Issues page]({{% relref "software/release_information/release_notes/known_issues/" %}}) for Veeam-related issues.

## Architecture

To ensure a compatible integration between OpenNebula and Veeam Backup, the following components and network configuration are required:

- **Veeam Workers**: Deployed from the Veeam server to process backups and restores.
- **oVirtAPI Server**: Exposes the oVirt-compatible API on TCP ports **80 (HTTP)** and **443 (HTTPS)**. These ports are required for the Veeam integration; using other ports breaks the integration. The server can run on the OpenNebula Front-end or in a separate environment, such as a VM, if these ports are unavailable on the Front-end. A separate deployment may degrade performance.
- **OpenNebula Backup Exporter (OneBEX)**: Runs on demand on the OpenNebula hypervisors and exposes VM backup data to Veeam. See [Interactive Backup Integrations]({{% relref "product/integration_references/infrastructure_drivers_development/interactive_backup.md#interactive-backup-integration" %}}) for implementation details.
- **Veeam (interactive) Backup Datastore**: An OpenNebula `BACKUP_DS` using `DS_MAD="interactive"` and `VEEAM_DS="YES"`. This datastore coordinates Veeam backup operations and tracks backup metadata. The backup itself is stored in the Veeam repository.
- **Management Network**: Provides connectivity between all of the following components:
     - OpenNebula Front-end
     - oVirtAPI Server, if deployed separately
     - OpenNebula OneBEX endpoint on each hypervisor
     - All OpenNebula Hosts running VMs to be backed up
     - Veeam Server
     - Veeam Workers
<br>
<br>

{{< image path="/images/veeam/interactive_backup_veeam_architecture.svg" alt="Architecture of the OpenNebula-Veeam Backup Integration" align="center" width="90%" mb="20px" border="false" >}}

### Firewall Configuration

| Source        | Destination          | Port          | Service / Purpose                                  |
|---------------|----------------------|---------------|----------------------------------------------------|
| Veeam Server  | OpenNebula Front-end | TCP/443       | oVirtAPI (HTTPS)                                   |
| Veeam Workers | OpenNebula Front-end | TCP/443       | oVirtAPI (HTTPS)                                   |
| Veeam Server  | OpenNebula Hosts     | TCP/13014     | OneBEX image transfers                             |
| Veeam Workers | OpenNebula Hosts     | TCP/13014     | OneBEX backup and restore transfers                |
| Veeam Server  | OpenNebula Hosts     | TCP/13015     | OneBEX SSL image transfers (optional)              |
| Veeam Workers | OpenNebula Hosts     | TCP/13015     | OneBEX SSL backup and restore transfers (optional) |

The required connections are initiated by the Veeam components. Therefore, the firewall must allow traffic from the Veeam Server and Veeam Workers to the corresponding destination ports on the OpenNebula Front-end and Hosts.

## Installation and Configuration

### 1. Configure OneBEX

**OneBEX works with the default configuration.** OpenNebula starts OneBEX on demand on the hypervisor during a backup. OneBEX exposes the prepared VM disks directly to Veeam and stops when no transfers remain.


By default, OneBEX listens on all network interfaces (`0.0.0.0`) on HTTP port `13014`. The Veeam Server and Workers must be able to reach this port on every hypervisor that can run VMs backed up by Veeam.

{{< alert title="Network Security Risk" type="warning" >}}
OneBEX uses unauthenticated HTTP by default, exposing VM disk data to interception. We recommend [enabling TLS on the Hosts]({{% relref "product/cluster_configuration/backup_system/veeam/#41-configuring-ssl-in-the-hosts" %}}) and restricting OneBEX ports to the Front-end and Veeam Server and Workers. Restore transfers also require restricted network access, see [Restoring Interactive Backups]({{% relref "product/integration_references/infrastructure_drivers_development/interactive_backup.md#restoring-interactive-backups" %}}).
{{< /alert >}}

To increase OneBEX performance during parallel Veeam backups, configure these settings in `onebex-server.conf`:

- `:max_readers:`: Keep the default of `5` parallel reads per disk as a starting point.
- `:puma: :max_threads:`: Set the maximum number of HTTP requests OneBEX can handle simultaneously using the formula below.

Multiply the number of parallel backup tasks configured on your Veeam worker by `max_readers`:
```text
max_threads = Veeam worker tasks × max_readers
```

For example, if your Veeam worker is configured for six parallel backup tasks, use `max_readers: 5` and `max_threads: 30`.

If `Veeam worker tasks × max_readers` is greater than `max_threads`, backups still work, but parallelism can be reduced because excess requests are queued. See [Read Concurrency]({{% relref "product/integration_references/infrastructure_drivers_development/interactive_backup.md#read-concurrency" %}}) for details.

{{< alert title="Configure OneBEX" type="info" >}}
To apply these settings or change the address, port, or logging, follow [Configuring OneBEX]({{% relref "product/integration_references/infrastructure_drivers_development/interactive_backup.md#configuring-onebex" %}}). If you change the address or port, update the [firewall rules](#firewall-configuration) accordingly.
{{< /alert >}}

### 2. Enable VM Guest Agent Monitoring

For Veeam to discover guest IP addresses on the correct NIC, enable the QEMU Guest Agent communication channel in each VM template with `FEATURES = [ GUEST_AGENT = "YES" ]`, and install and start the QEMU Guest Agent inside the guest. See [Enabling QEMU Guest Agent]({{% relref "product/operation_references/hypervisor_configuration/kvm_driver#enabling-qemu-guest-agent" %}}) for details.

On the Front-end, edit:

```default
/var/lib/one/remotes/etc/im/kvm-probes.d/guestagent.conf
```

Set `:enabled` to `true`:

```yaml
:enabled: true
```

The monitoring probe collects the guest operating system and interface information. The oVirt API uses the interface MAC addresses to associate guest IP addresses with the corresponding VM NICs. See [QEMU Guest Agent Monitoring]({{% relref "product/operation_references/hypervisor_configuration/kvm_driver#qemu-guest-agent-monitoring" %}}) for the reported attributes.

Then synchronize the configuration to the KVM hosts from the Front-end:

```shell
onehost sync --force
```

After the next VM monitoring cycle, check `onevm show <vm-id> --json` for `MONITORING/GUEST_INTERFACES` on a running VM with a working guest agent.

{{< alert title="High Availability" type="info" >}}
If using High Availability, make the same change to `/var/lib/one/remotes/etc/im/kvm-probes.d/guestagent.conf` on all Front-ends.
{{< /alert >}}

### 3. Create the Veeam Backup Datastore

Create and configure the Veeam backup datastore in OpenNebula. This datastore uses the interactive datastore driver to start OneBEX, coordinate backup sessions initiated from Veeam, and store the corresponding OpenNebula backup metadata. **The backup itself is stored in the Veeam repository**.

The datastore template must include `VEEAM_DS="YES"` so the oVirtAPI Server can identify the datastore used by the Veeam integration, and also `DS_MAD="interactive"` so OpenNebula can handle the OneBEX workflow.

The following example template creates a Veeam backup datastore:

```shell
cat << EOF > /tmp/interactive-datastore.txt
NAME="VeeamDS"
DS_MAD="interactive"
TM_MAD="-"
TYPE="BACKUP_DS"
VEEAM_DS="YES"
RESTRICTED_DIRS="/"
SAFE_DIRS="/var/tmp"
EOF

onedatastore create /tmp/interactive-datastore.txt
```

Add the datastore to each Cluster containing VMs that will be backed up by Veeam:

```shell
onecluster adddatastore <cluster-name> <datastore-name>
```

For more information about the `interactive` driver internals, see [Interactive Backup Integrations]({{% relref "product/integration_references/infrastructure_drivers_development/interactive_backup.md#interactive-backup-integration" %}}).

### 4. Install and Configure the oVirtAPI Module

{{< alert title="Required ports" type="warning" >}}
Before starting oVirtAPI, ensure that TCP ports **80 and 443** are available on the server where it will run. oVirtAPI runs as its own service, `opennebula-ovirtapi`, and listens on both ports. If another service, such as NGINX or Apache serving the OpenNebula web UI, already occupies these ports, the `opennebula-ovirtapi` service fails to start and the API is unavailable.

oVirtAPI must use ports **80 and 443**; changing its ports breaks the Veeam integration. If these ports are unavailable on the Front-end, install oVirtAPI in a separate environment, such as a VM, where both ports are available. This deployment may degrade performance.
{{< /alert >}}

To install the oVirtAPI module, configure the OpenNebula repository on the server selected to run oVirtAPI by following the [OpenNebula Enterprise Edition Repository Setup Guide]({{% relref "software/installation_process/frontend_installation/opennebula_repository_configuration_ee.md" %}}). Then install the `opennebula-ovirtapi` package with the relevant package manager for your OS.

The configuration file can be found at `/etc/one/ovirtapi-server.yml`. Change the following variables before starting the service:

* `public_ip`: (Required) Address oVirtAPI advertises to Veeam Workers in HTTPS restore upload URLs. Use an address of the OpenNebula Front-end or the separate oVirtAPI server that Workers can reach on TCP port 443. If restore uploads use a dedicated backup network, set `public_ip` to the oVirtAPI address on that network. The service requires this setting at startup. To route backup downloads over a dedicated network, see [Route Backup Downloads over a Dedicated Network](#42-route-backup-downloads-over-a-dedicated-network).
* `endpoint_port`: Port used by the OpenNebula RPC endpoint (defaults to 2633).
* `backup_freeze`: (Optional) Controls which filesystem freeze mode OpenNebula requests when performing backups initiated via the oVirtAPI/Veeam integration. Valid values are `NONE`, `AGENT`, and `SUSPEND`. For details on each mode see the Backup Modes section in the backup guide: [Backup Modes]({{% relref "product/virtual_machines_operation/virtual_machine_backups/operations/#backup-modes" %}}).
* `active_transfers_path` (Optional) specifies the absolute path to the database file that tracks image transfers, under the `app` section. If omitted or set to `null`, oVirtAPI uses `active_transfers.pstore` inside `tmp_images_path` (by default, `/var/tmp/one_ovirt_wrapper/active_transfers.pstore`). The parent directory of a configured path must already exist and be writable by `oneadmin`. If the file exists, it must be a regular file.

The contents of `tmp_images_path` are cleared when the service starts. To retain image transfer records across service restarts, configure `active_transfers_path` outside that directory.

In the same configuration file, configure the OneBEX port and the port range reserved for interactive restores:

* `onebex_port`: Port where OneBEX listens on the hypervisors. It must match the port configured in `onebex-server.conf`.
* `onebex_port_ssl`: Alternative port used for SSL. Optional, but recommended for secure Image Transfers. If used, it is mandatory to follow section 4.1 to enable this feature in the hosts. The recommended port is 13015.
* `port_min` and `port_max`: Range of available ports reserved for interactive restores.
* `ports_path`: File where the oVirtAPI Server tracks ports used for interactive restores.
* `max_writers`: Number of parallel write tasks used to restore the image. This value should match `ONE_BEX_WRITER_MAX_THREADS` on the Front-end. See [Parallel Restore Writes]({{% relref "product/integration_references/infrastructure_drivers_development/interactive_backup#parallel-restore-writes" %}}).

To override backup and restore defaults, see [Tune oVirtAPI Timeouts and Retries (Optional)](#tune-ovirtapi-timeouts-and-retries-optional).

During installation a self-signed certificate is generated at `/etc/one/ovirtapi-ssl.crt` for encryption. You can replace this certificate with your own and change the `cert_path` configuration variable.

The listening addresses, the certificate files, and the number of request threads are set in `/etc/one/ovirtapi-puma.rb`. The default values are suitable for most deployments.

Finally, enable and start the service:

```shell
systemctl enable --now opennebula-ovirtapi
```

After changing `/etc/one/ovirtapi-server.yml` or `/etc/one/ovirtapi-puma.rb`, restart the service with `systemctl restart opennebula-ovirtapi`.

{{< alert title="Upgrading from 7.4.1 or earlier" type="warning" >}}
Up to OpenNebula 7.4.1, oVirtAPI ran inside Apache with Passenger. Starting with 7.4.2 it runs as the dedicated `opennebula-ovirtapi` service and no longer needs Apache or the Passenger packages.

After upgrading the `opennebula-ovirtapi` package, Apache may still be running and holding ports 80 and 443, which prevents the new service from starting. If Apache was installed only for oVirtAPI, stop and disable it, then enable the new service:

```shell
systemctl disable --now apache2    # Ubuntu/Debian
systemctl disable --now httpd      # RHEL/Alma
systemctl enable --now opennebula-ovirtapi
```

If Apache also serves other sites on this server, move them off ports 80 and 443 instead, as oVirtAPI must keep using both ports.
{{< /alert >}}

{{< alert title="High availability" type="info" >}}

If the ovirtapi module is going to be configured in High Availability mode, the ovirtapi package needs to be installed and configured in all frontends. Additionally, the `public_ip` must be the VIP address, which is also the one we will use when adding OpenNebula as a Virtualization Platform in Veeam.

Mount the Veeam backup datastore on a shared volume at the same path on every Front-end. Set `app.active_transfers_path` to the same file under the datastore's `BASE_PATH` on every Front-end, for example `/var/lib/one/datastores/<datastore-id>/active_transfers.pstore`. Ensure `oneadmin` has read and write access to the shared database, and keep `app.tmp_images_path` local to each Front-end. This allows the new leader to access the image transfer records needed to finalize backups after a failover. Restart `opennebula-ovirtapi` on every Front-end after changing the configuration.

{{< /alert >}}

#### 4.1 Configuring SSL in the Hosts

If using SSL, an NGINX proxy needs to be setup on all hosts. If an Image Transfer is attempted by Veeam against a non-configured host while the `onebex_port_ssl` variable is defined, the backup will fail.

First, you will need to create a certificate for the host. This certificate needs to be signed by the CA authority used by the ovirtAPI server (defined as `cert_path` in the configuration file.). To make this task easier, a script is provided at `/usr/lib/one/ovirtapi-server/scripts/generate_certificate.sh`. You can run it with:

```shell
./generate_certs.sh -n <hostname> -c <ca-certificate> -k <ca-key> -C <destination-host-cert> -K <destination-host-key>
```

After generating the certificate, copy it to the respective host. We recommend storing it in `/etc/one`.

Then, you will need to install nginx on the host.

```shell
apt install nginx # Ubuntu/Debian
dnf install nginx # Rhel/Alma
```

Depending on the distribution, you will need to create the configuration file on a different location:

```shell
/etc/nginx/sites-enabled/one-ssl.conf   # Ubuntu/Debian
/etc/nginx/conf.d/one-ssl.conf          # Rhel/Alma
```

The configuration file must look like the following. Change the `ssl_certificate` and `ssl_certificate_key` paths to the ones you generated for this host. If you used a different port than 13015 in the ovirtapi configuration for SSL, make sure to change it in this configuration too.

```conf
server {
    listen 13015 ssl;
    listen [::]:13015 ssl;
    server_name _;

    # TLS Certificates
    ssl_certificate /etc/one/ovirtapi-ssl.crt;
    ssl_certificate_key /etc/one/ovirtapi-ssl.key;

    # Secure TLS Defaults
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;

    # Crucial for large disk transfers
    client_max_body_size 0;
    proxy_request_buffering off;
    proxy_buffering off;

    # Extended timeouts for large images
    proxy_read_timeout 3600s;
    proxy_send_timeout 3600s;
    client_body_timeout 3600s;

    location / {
        proxy_pass http://127.0.0.1:13014;

        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto https;

        proxy_http_version 1.1;
        proxy_set_header Connection "";
    }
}
```

Finally, start/restart nginx to load the configuration file. You will need to repeat this workflow for each host.

#### 4.2 Route Backup Downloads over a Dedicated Network

If you use a separate backup network, run `onehost update <HOST_ID>` for each Host that can run protected Virtual Machines. Add the Host's backup-network fully qualified domain name (FQDN) to its template.

```default
VEEAM_FQDN="kvm01.backup.example.com"
```

Ensure that the Veeam Workers can resolve this name to the Host's backup-network address and reach the configured OneBEX transfer port. If you use HTTPS, include this name as a DNS subject alternative name in the Host's TLS certificate for OneBEX.

oVirtAPI uses `VEEAM_FQDN` in the transfer and proxy URLs for backup downloads. If the attribute is unset, invalid, or unavailable, oVirtAPI uses the Host name recorded in the Virtual Machine's history. OneBEX control requests use the management address, and restore uploads use `public_ip`.

### 5. Add OpenNebula to Veeam

This section will address the necessary steps to add OpenNebula as a Virtualization Platform into Veeam and deploy the necessary workers.

#### 5.1. Add the New Virtualization Manager

First you need to add OpenNebula as an oVirt platform. To do so, follow the [Adding oVirt KVM Manager to Backup Infrastructure](https://helpcenter.veeam.com/docs/vbr/userguide/ovirt_add_rhv_manager.html?ver=13) Veeam guide with the following considerations:

- Enter the oVirtAPI DNS name or IP address that the Veeam Server and Workers can reach for management requests. If management requests and restore uploads share an endpoint, use the same address for Veeam registration and `public_ip`.
- On the **Credentials** tab, set the user and password used to access the OpenNebula Front-end. Use the `oneadmin` user or another OpenNebula user with equivalent privileges. This is an OpenNebula user, not a system user. The user should be listed in the System/Users tab of FireEdge or through the CLI with `oneuser list`.
- If the default certificate is used, Veeam may show an untrusted certificate warning. This is expected and will not affect the integration.

#### 5.2. Deploy a KVM Worker

Next you need to deploy at least one KVM Worker. To do so, follow the [Adding Workers](https://helpcenter.veeam.com/docs/vbr/userguide/ovirt_workers_add.html?ver=13) Veeam guide with the following considerations:

- If you are not using a DHCP service, you will need to use a static address. You can set it to any free IP address in the management network.
- The DNS server used must be able to resolve the hostnames of all KVM hosts.

{{< alert title="Hostnames and DNS" type="info" >}}

For backups to work, the HOSTNAME attribute inside each OpenNebula Host must be a FQDN, not a shortname, and the DNS used by the workers and frontend must be able to resolve that FQDN.

{{< /alert >}}

## Restore Staging Space

{{< alert title="Note" type="info" >}}
Veeam restores require temporary space on the OpenNebula Front-end. When the destination Image Datastore is not available locally, including LVM datastores using `BRIDGE_LIST`, set `ONEBEX_TMP_DIR` in `/var/lib/one/remotes/etc/datastore/datastore.conf` on every Front-end to choose the staging directory (default: `/var/tmp`). The directory must exist, be writable by `oneadmin`, and have enough space for concurrent restored images and their conversion. When the destination is available locally, temporary files are created beside the destination image. See [Temporary Restore Files]({{% relref "product/integration_references/infrastructure_drivers_development/interactive_backup.md#temporary-restore-files" %}}) for details.
{{< /alert >}}

## Restore Cleanup

Successful restores and restores cancelled from Veeam complete the cleanup lifecycle automatically.

However, if a restore fails, Veeam reports the error and the incomplete OpenNebula Image remains in `LOCKED` state. In that case, remove the incomplete Image manually from OpenNebula:

{{< alert title="Note" type="info" >}}
Get the restore transfer port from the Image `PATH` attribute, which has the form `onebex://<IMAGE_DS_ID>:<PORT_ID>`. Send the `FINISH` frame (`0x01`) to the writer listening on that port. This stops the writer gracefully and allows OpenNebula to complete the transfer cleanup. Use a Front-end address that is reachable from the system where you run the command. If you run it directly on the Front-end, you can use `127.0.0.1`. The restore transfer port must be allowed by any intervening firewall:

```shell
python3 -c 'import socket, sys; s = socket.create_connection((sys.argv[1], int(sys.argv[2]))); s.sendall(b"\x01"); s.close()' <FRONTEND_ADDRESS> <PORT_ID>
```

After the writer finishes, delete the incomplete Image:

```shell
oneimage delete <IMAGE_ID>
```

{{< /alert >}}

## Logging Information

The oVirtAPI server writes its logs to `/var/log/one/ovirtapi.log` on the server where it runs. Service start and stop messages are available with `journalctl -u opennebula-ovirtapi`.

Additional logs for interactive backups are available on the hypervisors:

* OneBEX logs: `/var/log/one/onebex.log`

## Tune oVirtAPI Timeouts and Retries (Optional)

To override a default, add the setting as an integer under the existing `app` section in `/etc/one/ovirtapi-server.yml`. oVirtAPI uses the defaults in the table for any settings you omit.

| Setting | Default | Description |
|---------|---------|-------------|
| `slow_finalize_warning` | 300 seconds | Interval between log warnings while a restore upload is still finalizing. |
| `transfer_inactivity_timeout` | 3,600 seconds | Idle time before a transfer expires and time to retain a finished transfer record. Uploads that are finalizing are exempt from expiry. |
| `onebex_export_timeout` | 30 seconds | Time to wait for the requested disk export to appear in OneBEX. |
| `onebex_http_open_timeout` | 2 seconds | Time to establish a connection for a OneBEX HTTP request. |
| `onebex_http_read_timeout` | 5 seconds | Time to wait for data on each read of a OneBEX HTTP response. |
| `onebex_writer_connect_timeout` | 1 second | Time to connect to the OneBEX restore writer when checking upload readiness or deleting a pending restore disk. |
| `onebex_writer_close_timeout` | 1 second | Time to wait for the writer to close its connection after receiving the finish message during disk deletion. |
| `first_disk_setup_timeout` | 210 seconds | Time to wait for the Virtual Machine to reach the powered-off state during first-disk setup. |
| `disk_delete_unlock_timeout` | 5 seconds | Time allowed for a pending restore image to unlock before oVirtAPI force-deletes it. The timer starts before oVirtAPI attempts to close the writer. |
| `backup_phase_max_retries` | 30 retries | Number of times oVirtAPI checks an unknown backup phase again, at 5-second intervals. |
| `backup_id_max_retries` | 15 retries | Number of times oVirtAPI checks the Virtual Machine metadata again for the latest backup ID, at 2-second intervals. |

After saving changes, run `systemctl restart opennebula-ovirtapi` to apply them.
