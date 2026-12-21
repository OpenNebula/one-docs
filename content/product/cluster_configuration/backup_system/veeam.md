---
title: "Veeam Backup"
linkTitle: "Veeam"
weight: "4"
---

<a id="vm-backups-veeam"></a>


The OpenNebula-Veeam&reg; Backup Integration exposes an **oVirt-compatible REST API** through the oVirtAPI server component, allowing Veeam to connect to OpenNebula as if it were an oVirt/RHV hypervisor. Veeam discovers OpenNebula resources through oVirtAPI and pulls backup data from hypervisors through the OpenNebula Backup Exporter (OneBEX). This integration enables image-level backups — incremental backups based on Changed Block Tracking (CBT) — and granular restores such as full VM and file-level restores from the Veeam console.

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

## Installation and Configuration

### 1. Configure OneBEX

OpenNebula starts OneBEX on demand on each hypervisor and stops it when no transfers remain. It serves the backup downloads over TLS with a Host certificate that the Front-end manages by default. See [Configure TLS on the Hosts](#41-configure-tls-on-the-hosts).

For LVM disks, OneBEX streams the data without staging a QCOW2 copy. To move the temporary export metadata, set [`BACKUP_BASE_PATH`]({{% relref "product/cluster_configuration/storage_system/datastores.md#global-datastore-driver-configuration" %}}).

<a id="firewall-configuration"></a>

**Network access.** Allow the Veeam Workers and oVirtAPI server to reach the OneBEX HTTPS port (TCP `13015`) on every Host. The oVirtAPI server also uses the OneBEX HTTP port (`13014`) for control requests.

{{< alert title="Restrict access to OneBEX" type="warning" >}}
OneBEX also listens on `0.0.0.0:13014` by default and serves unauthenticated HTTP there. Restrict access to that port to the systems that need the control API. The Host certificate does not protect HTTP traffic on this port. See [Restoring Interactive Backups]({{% relref "product/integration_references/infrastructure_drivers_development/interactive_backup.md#restoring-interactive-backups" %}}) for restore network requirements.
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
Before starting `opennebula-ovirtapi`, ensure that TCP ports **80 and 443** are available on its listening address. By default, the service binds to all IPv4 interfaces. If another service uses either port, configure it and Puma to bind to different local IP addresses.

Keep ports **80 and 443** for Veeam. If no suitable Front-end address has both ports available, install oVirtAPI in a separate environment, such as a VM. This deployment may degrade performance.
{{< /alert >}}

To install the oVirtAPI module, configure the OpenNebula repository on the server selected to run oVirtAPI by following the [OpenNebula Enterprise Edition Repository Setup Guide]({{% relref "software/installation_process/frontend_installation/opennebula_repository_configuration_ee.md" %}}). Then install the `opennebula-ovirtapi` package with the relevant package manager for your OS.

The configuration file can be found at `/etc/one/ovirtapi-server.yml`. Change the following variables before starting the service:

* `public_ip`: (Required) Address oVirtAPI advertises to Veeam Workers in HTTPS restore upload URLs. Use an address of the OpenNebula Front-end or the separate oVirtAPI server that Workers can reach on TCP port 443. If restore uploads use a dedicated backup network, set `public_ip` to the oVirtAPI address on that network. The service requires this setting at startup. To route backup downloads over a dedicated network, see [Route Backup Downloads over a Dedicated Network](#42-route-backup-downloads-over-a-dedicated-network).
* `one_xmlrpc` specifies the host running `oned`. The default is `localhost`. On a separate oVirtAPI server, use the Front-end address.
* `endpoint_port`: Port used by the OpenNebula RPC endpoint (defaults to 2633).
* `backup_freeze`: (Optional) Controls which filesystem freeze mode OpenNebula requests when performing backups initiated via the oVirtAPI/Veeam integration. Valid values are `NONE`, `AGENT`, and `SUSPEND`. For details on each mode see the Backup Modes section in the backup guide: [Backup Modes]({{% relref "product/virtual_machines_operation/virtual_machine_backups/operations/#backup-modes" %}}).

In the same configuration file, configure the OneBEX port and the port range reserved for interactive restores:

* `onebex_port`: Port where OneBEX listens on the hypervisors. It must match the port configured in `onebex-server.conf`.
* `onebex_port_ssl`: HTTPS port that oVirtAPI advertises to Veeam for downloads. The default is `13015`. It must match `:port_ssl:` in `onebex-server.conf`. See [Configure TLS on the Hosts](#41-configure-tls-on-the-hosts). Setting it to `null` advertises HTTP for downloads. This does not disable Host certificate management.
* `port_min` and `port_max`: Range of available ports reserved for interactive restores.
* `ports_path`: File where the oVirtAPI Server tracks ports used for interactive restores.
* `max_writers`: Number of parallel write tasks used to restore the image. This value should match `ONE_BEX_WRITER_MAX_THREADS` on the Front-end. See [Parallel Restore Writes]({{% relref "product/integration_references/infrastructure_drivers_development/interactive_backup#parallel-restore-writes" %}}).

To override backup and restore defaults, see [Tune oVirtAPI Timeouts and Retries (Optional)](#tune-ovirtapi-timeouts-and-retries-optional).

**Puma configuration.** To change the listening address, edit `/etc/one/ovirtapi-puma.rb`. Replace `0.0.0.0` in both `bind` directives with a local IP address reachable by the Veeam Server and Workers. The following example uses `192.0.2.10`.

```ruby
bind 'tcp://192.0.2.10:80'
bind "ssl://192.0.2.10:443?key=#{ssl_key}&cert=#{ssl_cert}"
```

The HTTP listener serves the certificate download endpoint and redirects other requests to HTTPS. Puma takes its listening address from the `bind` directives. Veeam Workers must also be able to reach the HTTPS listener at `app.public_ip` for restore uploads.

The default `threads 4, 16` setting configures a minimum of four and a maximum of 16 request threads. The default `workers 0` runs Puma in a single process.

<a id="ovirtapi-certificates"></a>

**Managed certificates.** At startup, `opennebula-ovirtapi` runs `onecert issue ovirtapi`. Puma reads the resulting certificate and key. The API publishes the public Zone CA at `/ovirt-engine/services/pki-resource`. Clients can use this CA to verify both the manager and the OneBEX endpoints.

In `/etc/one/ovirtapi-server.yml`, configure the top-level `pki` section. The following example adds the name registered in Veeam. Replace it with your manager name or leave `hostname` empty if the local hostname and `app.public_ip` cover all client connections.

```yaml
pki:
  managed: true
  hostname: "manager.example.com"
  cert: "/var/lib/one/pki/ovirtapi.crt"
  key: "/var/lib/one/pki/ovirtapi.key"
  ca: ""
```

Keep the default certificate and key paths and leave `ca` empty for managed issuance. The certificate automatically includes `app.public_ip` for restore uploads. The daily `opennebula-pki.timer` checks for renewal. After renewal, the hook restarts Puma in place.

**Verify the renewal endpoint.** The timer runs `onecert renew` as `oneadmin` and does not read `ovirtapi-server.yml`. On every oVirtAPI server, make sure the default endpoint for `oneadmin` reaches the same Zone as `app.one_xmlrpc` and `app.endpoint_port`.

1. On a separate server, configure the `oneadmin` credentials in `/var/lib/one/.one/one_auth` and put the full XML-RPC URL in `/var/lib/one/.one/one_endpoint`. Check any `ONE_XMLRPC` overrides in the startup and renewal services.
2. As `oneadmin`, compare the CA fingerprints. Replace the first URL with the configured oVirtAPI endpoint. Run the second command with the default endpoint used by the renewal service.

   ```shell
   onecert ca --endpoint http://frontend.example.com:2633/RPC2 | openssl x509 -noout -fingerprint -sha256
   onecert ca | openssl x509 -noout -fingerprint -sha256
   ```

3. Both commands must succeed and print the same fingerprint. Resolve any mismatch before starting oVirtAPI. Otherwise, renewal can fail or install a certificate signed by a different Zone.

**Use your own CA.** Set `pki.managed` to `false`, set `pki.cert` and `pki.key` to the server certificate chain and matching private key, and set `pki.ca` to the public CA certificate. Give `oneadmin` read access to these files. Cover both the registered manager address and `app.public_ip`. Use the same CA for the Host certificates and disable [OneBEX certificate management](#41-configure-tls-on-the-hosts). Restarting oVirtAPI removes its local renewal record and leaves the certificate and key in place. You are responsible for renewals.

{{< alert title="High Availability" type="info" >}}
In a single-Front-end deployment, the Veeam backup datastore can use local storage, and oVirtAPI uses its local TLS files and `ovirtapi-id`.

For HA, install and configure `opennebula-ovirtapi` on every Front-end. Complete these steps before registering the virtualization manager in Veeam.

- Set `app.public_ip` to the virtual IP address (VIP) on every Front-end and use that VIP when registering the manager in Veeam. With the default wildcard binds, Puma can start on each node before the VIP is assigned to it.
- Mount the entire Veeam backup datastore on one shared volume at the same path on every Front-end. Use the datastore's `BASE_PATH`, which defaults to `/var/lib/one/datastores/<datastore-id>`. Ensure `oneadmin` has read and write access so every node uses the same backup metadata, including `veeam_mapping.json` and `veeam_mapping.json.lock`. See [Shared Data Between HA Nodes]({{% relref "product/control_plane_configuration/high_availability/frontend_ha.md#shared-data-between-ha-nodes" %}}).
- For managed certificates, configure the same Zone and manager name on each Front-end. Each node obtains its own certificate and key. For custom certificates, install the certificate chain, key, and CA file on every node.
- Use the same `/var/lib/one/.one/ovirtapi-id` on every Front-end so Veeam sees the same manager identity after failover. For an existing installation, use its current file. For a new installation, start oVirtAPI on one Front-end to generate the file, then copy it to the other Front-ends before starting their services.
{{< /alert >}}

Enable and start the service.

```shell
systemctl enable --now opennebula-ovirtapi
```

After changing `/etc/one/ovirtapi-server.yml` or `/etc/one/ovirtapi-puma.rb`, restart the service with `systemctl restart opennebula-ovirtapi`.

For managed certificates, run `onecert check ovirtapi` as `oneadmin` and verify that `systemctl is-active opennebula-pki.timer` returns `active`. See [Manage Service Certificates]({{% relref "product/operation_references/opennebula_services_configuration/service_certificates.md" %}}) for renewal and CA replacement.

<a id="upgrading-ovirtapi"></a>

{{< alert title="Upgrading from 7.4" type="warning" >}}
The TLS setup of oVirtAPI and the Hosts changes in this release. Follow [Upgrade the TLS Setup from OpenNebula 7.4](#upgrade-the-tls-setup-from-opennebula-74) before running the first backup.
{{< /alert >}}

{{< alert title="Upgrading from 7.4.1 or earlier" type="warning" >}}
Up to OpenNebula 7.4.1, oVirtAPI ran inside Apache with Passenger. Starting with 7.4.2 it runs as the dedicated `opennebula-ovirtapi` service and no longer needs Apache or the Passenger packages.

After upgrading the `opennebula-ovirtapi` package, Apache may still be running and holding ports 80 and 443, which prevents the new service from starting. If Apache was installed only for oVirtAPI, stop and disable it, then enable the new service:

```shell
systemctl disable --now apache2    # Ubuntu/Debian
systemctl disable --now httpd      # RHEL/Alma
systemctl enable --now opennebula-ovirtapi
```

If Apache also serves other sites on this server, free ports 80 and 443 on the oVirtAPI listening address. For example, configure Apache and Puma to bind to different local IP addresses.
{{< /alert >}}

<a id="41-configuring-ssl-in-the-hosts"></a>

#### 4.1 Configure TLS on the Hosts

OneBEX serves the backup downloads over TLS on port `13015` (`:port_ssl:` in `onebex-server.conf`). It reads `/var/lib/one/pki/onebex.crt` and `/var/lib/one/pki/onebex.key` on the Host each time it starts. You do not need a TLS proxy such as NGINX on the Hosts.

1. Choose how to manage Host certificates in `/var/lib/one/remotes/etc/onebex/onebex-server.conf` on the Front-end. This setting is independent of `pki.managed` on the oVirtAPI server. After changing it, run `onehost sync -f`.

   - **Zone CA (default)**. Keep `:managed_cert: true`. No Host setup is needed.
   - **Your own CA**. Set `:managed_cert: false`. Install the certificate chain as `/var/lib/one/pki/onebex.crt` and the matching private key as `/var/lib/one/pki/onebex.key` on each Host. Both files must be readable by `oneadmin`. Set the key mode to `0600`. Include the management hostname and any [backup-network FQDN](#42-route-backup-downloads-over-a-dedicated-network) in the certificate. Use the CA configured in `pki.ca`.

2. For managed certificates, you can issue the first certificate in advance to check the names it covers. Run the following commands as `oneadmin` on the Front-end. Replace the Host name with the name registered in OpenNebula. Add `--host kvm01.backup.example.com` if you use that backup-network name.

   ```shell
   onecert issue onebex --target kvm01.example.com
   onecert ca > zone-ca.pem
   ssh kvm01.example.com cat /var/lib/one/pki/onebex.crt | openssl verify -CAfile zone-ca.pem
   ```

   A successful check reports `stdin: OK`.

Before each interactive backup, the Front-end checks the managed certificate over SSH and replaces it when needed. If that fails, backup preparation fails and the next attempt retries it. The daily timer does not renew Host certificates.

OneBEX runs only while a backup is in progress, so port `13015` is closed between backups. A running OneBEX keeps the certificate it started with. After a replacement, an idle OneBEX stops and the next backup starts it with the new certificate. If other backups are running on the Host, they finish with the previous certificate.

To serve the downloads over HTTP only, comment out `:port_ssl:` in `onebex-server.conf`, set `:managed_cert: false`, run `onehost sync -f`, and set `app.onebex_port_ssl` to `null` in `ovirtapi-server.yml`.

#### 4.2 Route Backup Downloads over a Dedicated Network

If you use a separate backup network, run `onehost update <HOST_ID>` for each Host that can run protected Virtual Machines. Add the Host's backup-network fully qualified domain name (FQDN) to its template.

```default
VEEAM_FQDN="kvm01.backup.example.com"
```

Ensure that the Veeam Workers can resolve this name to the Host's backup-network address and reach the configured OneBEX transfer port. With managed certificates, the Front-end adds `VEEAM_FQDN` as a DNS subject alternative name before the next interactive backup. For custom certificates, include this name yourself.

oVirtAPI uses `VEEAM_FQDN` in the transfer and proxy URLs for backup downloads. If the attribute is unset, invalid, or unavailable, oVirtAPI uses the Host name recorded in the Virtual Machine's history. OneBEX control requests use the management address, and restore uploads use `public_ip`.

### 5. Add OpenNebula to Veeam

This section will address the necessary steps to add OpenNebula as a Virtualization Platform into Veeam and deploy the necessary workers.

#### 5.1. Add the New Virtualization Manager

First you need to add OpenNebula as an oVirt platform. To do so, follow the [Adding oVirt KVM Manager to Backup Infrastructure](https://helpcenter.veeam.com/docs/vbr/userguide/ovirt_add_rhv_manager.html?ver=13) Veeam guide with the following considerations:

- Enter the oVirtAPI DNS name or IP address that the Veeam Server and Workers can reach for management requests. If management requests and restore uploads share an endpoint, use the same address for Veeam registration and `public_ip`.
- On the **Credentials** tab, enter the username and password of an OpenNebula account. Use `oneadmin` or grant a dedicated account the permissions below.
- Verify the manager certificate against the certificate served by Puma before accepting it. For managed certificates, compare the CA published at `/ovirt-engine/services/pki-resource` with the verified output of `onecert ca`. If you replace the CA, update the trusted certificate in Veeam. See [Editing oVirt KVM Manager Properties](https://helpcenter.veeam.com/docs/vbr/userguide/ovirt_edit_rhv_manager.html).

**Permissions for a dedicated Veeam account.** oVirtAPI calls OpenNebula using the account you configure in Veeam. Grant the following rights through resource permissions or [ACLs]({{% relref "product/cloud_system_administration/multitenancy/chmod.md#chmod" %}}), scoped to the resources Veeam manages. The table assumes the [default VM operation permissions]({{% relref "product/operation_references/opennebula_services_configuration/oned.md#oned-conf-vm-operations" %}}).

| Resource | Required rights | Purpose |
|----------|-----------------|---------|
| OpenNebula user account | `USE` and `MANAGE` on its own user record | Read the account and issue a login token. The authentication driver must allow login tokens. |
| Clusters and Hosts | `USE` | Discover the infrastructure used by the protected VMs and Veeam Workers. |
| Datastores | `USE` | Discover storage, use the Veeam backup datastore, and access the destination image and system datastores for Worker deployment and restores. |
| Virtual Networks (`NET`) | `USE` | Discover and attach the networks used by Veeam Workers and restored VMs. |
| VMs | `USE` and `MANAGE` on protected VMs, Workers, and restored VMs. `ADMIN` on protected VMs. `CREATE` to deploy Workers and restore VMs. | Discover VMs, update backup settings, start or cancel backups, and manage the lifecycle, disks, and NICs of Workers and restored VMs. |
| Images | `USE` on images that Veeam reads or attaches, including backup images. `CREATE` for Worker and restore images, and `MANAGE` on those images for cleanup. | Force-deleting a locked restore image during cleanup also requires `ADMIN` on that image. |

Preserving the original owner or group when restoring a VM also requires `MANAGE` on the destination user or `USE` on the destination group, respectively. Grant `USE` on any VM Group referenced by the restored template. If the template contains attributes restricted by `oned.conf`, use an OpenNebula administrator account for that restore.

#### 5.2. Deploy a KVM Worker

Next you need to deploy at least one KVM Worker. To do so, follow the [Adding Workers](https://helpcenter.veeam.com/docs/vbr/userguide/ovirt_workers_add.html?ver=13) Veeam guide with the following considerations:

- If you are not using a DHCP service, you will need to use a static address. You can set it to any free IP address in the management network.
- The DNS server used must be able to resolve the hostnames of all KVM hosts.

{{< alert title="Hostnames and DNS" type="info" >}}

For backups to work, the HOSTNAME attribute inside each OpenNebula Host must be a FQDN, not a shortname, and the DNS used by the workers and frontend must be able to resolve that FQDN.

{{< /alert >}}

## Upgrade the TLS Setup from OpenNebula 7.4

In OpenNebula 7.4, oVirtAPI used a self-signed certificate created by the package, and each Host ran NGINX with a certificate you created with `generate_certificate.sh`. From this release, the [Zone CA]({{% relref "product/operation_references/opennebula_services_configuration/service_certificates.md" %}}) issues both certificates and OneBEX serves TLS itself. Complete these steps after the [package and configuration upgrade]({{% relref "software/upgrade_process/upgrade_guide/upgrading_single.md" %}}) and before the first backup.

{{< alert title="Backups fail until NGINX releases the port" type="warning" >}}
The NGINX site from 7.4 and OneBEX both listen on port `13015`. While the site is enabled, OneBEX cannot start and interactive backups fail. `/var/log/one/onebex.log` on the Host reports `Address already in use`.
{{< /alert >}}

### 1. Check What the Configuration Upgrade Selected

The configuration upgrade (`onecfg upgrade`) inspects the certificate oVirtAPI was using and selects one of two modes. Run it on every server that runs oVirtAPI.

| **7.4 certificate** | **Result** |
|---|---|
| The self-signed certificate created by the package, on the default paths `/etc/one/ovirtapi-ssl.crt` and `/etc/one/ovirtapi-ssl.key` | Zone CA: `pki.managed: true` in `ovirtapi-server.yml` and `:managed_cert: true` in `onebex-server.conf`. |
| Any other certificate, a custom path in `ovirtapi-puma.rb`, or a custom `app.cert_path` | Your certificates are kept: `pki.managed: false` with your paths in `pki.cert`, `pki.key`, and `pki.ca`. `:managed_cert:` is set to `false` when oVirtAPI runs on the Front-end. |

Verify the result in `/etc/one/ovirtapi-server.yml` on the oVirtAPI server and in `/var/lib/one/remotes/etc/onebex/onebex-server.conf` on the Front-end. If oVirtAPI runs on a separate server and you keep your own certificates, set `:managed_cert: false` on the Front-end yourself. The upgrade there cannot see the oVirtAPI configuration. Run `onehost sync -f` after any change to `onebex-server.conf`.

To switch modes, edit both settings as described in [Managed certificates](#ovirtapi-certificates) and [Configure TLS on the Hosts](#41-configure-tls-on-the-hosts).

### 2. Move to the Zone CA

Follow these steps if the upgrade selected the Zone CA.

1. On a separate oVirtAPI server, configure the `oneadmin` credentials and endpoint as described in [Verify the renewal endpoint](#ovirtapi-certificates). Without them, the service fails to start and its journal reports `ONE_AUTH file not present`.
2. Restart oVirtAPI on every server that runs it and check its certificate as `oneadmin`.

   ```shell
   systemctl restart opennebula-ovirtapi
   onecert check ovirtapi
   ```

3. On every Host, remove the NGINX site created for 7.4. If NGINX serves nothing else on the Host, stop and disable it.

   ```shell
   rm /etc/nginx/sites-enabled/one-ssl.conf    # Ubuntu/Debian
   rm /etc/nginx/conf.d/one-ssl.conf           # RHEL/Alma
   systemctl reload nginx                      # or: systemctl disable --now nginx
   ```

   The old Host certificate and key, `/etc/one/onebex.crt` and `/etc/one/onebex.key`, are no longer used. You can delete them.
4. Update the trusted certificate in Veeam. oVirtAPI now presents a certificate signed by the Zone CA, so Veeam no longer recognizes the manager. Export the CA with `onecert ca`, verify its fingerprint, and accept the new certificate in the manager properties. See [Add the New Virtualization Manager](#51-add-the-new-virtualization-manager).
5. Run a backup job for one VM on each Host. The Front-end installs the Host certificate before the backup starts.

The files `/etc/one/ovirtapi-ssl.crt` and `/etc/one/ovirtapi-ssl.key` are no longer used.

### 3. Keep Your Own Certificates

Follow these steps if the upgrade kept your certificates, or if you set `pki.managed` and `:managed_cert:` to `false`. Veeam keeps trusting the same CA.

1. Check `pki.cert`, `pki.key`, and `pki.ca` in `/etc/one/ovirtapi-server.yml` and restart `opennebula-ovirtapi`. `pki.ca` replaces `app.cert_path`.
2. Choose how each Host serves TLS.

   - **OneBEX serves TLS (recommended)**. Copy the Host certificate and key to the paths OneBEX reads, then remove the NGINX site as in the previous section.

     ```shell
     install -d -o oneadmin -g oneadmin -m 750 /var/lib/one/pki
     install -o oneadmin -g oneadmin -m 644 /etc/one/onebex.crt /var/lib/one/pki/onebex.crt
     install -o oneadmin -g oneadmin -m 600 /etc/one/onebex.key /var/lib/one/pki/onebex.key
     ```

   - **Keep the NGINX proxy**. Comment out `:port_ssl:` in `/var/lib/one/remotes/etc/onebex/onebex-server.conf` on the Front-end and run `onehost sync -f`. OneBEX then serves only HTTP on port `13014` and NGINX keeps serving port `13015` with its current certificate.

3. Run a backup job for one VM on each Host.

In HA, repeat the oVirtAPI steps on every Front-end.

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
