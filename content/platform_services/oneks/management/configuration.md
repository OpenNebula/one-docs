---
title: "Kubernetes Cluster Configuration"
linkTitle: "Configuration"
date: "2026-05-12"
description:
categories:
tags:
weight: "3"
type: docs
aliases: ["/platform_services/onellm/management/configuration/"]
---

This page summarizes the main runtime configuration used by the OneKS service. It covers the settings that define the service behavior and the server configuration options.

## Configuration File

By default, the main OneKS server configuration file is:

```default
/etc/one/oneks-server.conf
```

When OpenNebula is installed with `ONE_LOCATION` set, the same configuration file is resolved relative to that installation path:

```default
$ONE_LOCATION/etc/oneks-server.conf
```

The file follows the same YAML syntax used by other OpenNebula services.

{{< alert title="Note" type="info" >}}
After modifying this file, restart the OneKS service for the changes to take effect:
```shell
systemctl restart opennebula-ks.service
```
{{< /alert >}}

## Server Configuration

These options define how OneKS reaches OpenNebula and how the OneKS API listens for client requests.

| **Attribute**                     | **Default**                              | **Description** |
|-------------------------------|--------------------------------------|-------------|
| `:one_xmlrpc`                 | `http://localhost:2633/RPC2`         | OpenNebula XML-RPC endpoint used by the OneKS server to talk to the OpenNebula daemon. Change it when OneKS runs outside the Front-end Host or when OpenNebula uses a non-default endpoint. |
| `:one_xmlrpc_tproxy`          | `http://169.254.16.9:2633/RPC2`      | XML-RPC endpoint exposed through the transparent proxy network. Workloads that need to reach OpenNebula through the K8s Cluster router use this address. The matching TProxy rule must exist in `VAR_LOCATION/remotes/etc/vnm/OpenNebulaNetwork.conf`. |
| `:server`                     | See nested values                    | API listener configuration for the OneKS server. |
| `:server` / `:environment`    | `production`                         | Runtime environment used by the service. Production deployments should keep `production`. |
| `:server` / `:bind`           | `127.0.0.1`                          | IP address where the OneKS API listens. Keep it local when only local CLI or Sunstone access is required. When the monitor is enabled, use the Front-end address configured as the TProxy `:remote_addr`, or `0.0.0.0`, so the in-cluster monitor can reach the API. |
| `:server` / `:port`           | `10780`                              | TCP port where the OneKS API listens. The default local API endpoint is `http://127.0.0.1:10780/api/v1`. |
| `:subscriber_endpoint`        | `tcp://localhost:2101`               | OpenNebula event subscription endpoint. It must match the event publisher endpoint configured in `oned.conf`. |
| `:subscriber_timeout`         | `10`                                 | Receive timeout, in seconds, for OpenNebula event subscribers. Increase it only if event processing is timing out in a slow or overloaded environment. |

## Kubernetes Configuration

These options are used when OneKS runs Kubernetes commands from the Front-end Host.

| **Attribute**            | **Default**                                  | **Description** |
|----------------------|------------------------------------------|-------------|
| `:kubectl_path`      | `/var/lib/rancher/rke2/bin/kubectl`      | Path to the `kubectl` binary used by OneKS. Change it if `kubectl` is installed in a different location. |
| `:kubeconfig_path`   | `/etc/rancher/rke2/rke2.yaml`            | Kubeconfig file used by `kubectl` operations executed by the service. The file must be readable by the service user. |
| `:k8s_timeout`       | `15`                                     | Timeout, in seconds, while waiting for Kubernetes command execution results. Increase it for slow API servers or busy management Clusters. |

## Monitor Configuration

{{< alert title="Note" type="info" >}}
Before creating K8s Clusters with monitor support, ensure that the OneKS appliance is up to date. See [Updating the Appliance]({{% relref "platform_services/oneks/management/configuration/#updating-the-appliance" %}}) for instructions.

Monitor support is configured at cluster creation time and requires a valid, enabled `:monitor` configuration. Existing K8s Clusters provisioned without monitor support cannot use monitor-backed operations. Enabling or updating `:monitor` does not add monitor support to those clusters.
{{< /alert >}}

The `:monitor` section enables the in-cluster OneKS monitor. For each new K8s Cluster created while this section is enabled, OneKS deploys the monitor Helm chart in the `kube-system` namespace. The monitor reports node and pod state, configured Kubernetes resource observations, and managed application status to the OneKS API. The monitor must be enabled for monitor-backed operations, including application installation and management.

| **Attribute**                    | **Default**   | **Description** |
|------------------------------|-----------|-------------|
| `:monitor` / `:endpoint`     | Not set   | OneKS API URL reachable from inside the K8s Cluster. With the standard transparent proxy configuration, use `http://169.254.16.9:10780/api/v1`. |
| `:monitor` / `:chart_repo`   | Not set   | Helm repository containing the OneKS monitor chart. |
| `:monitor` / `:chart_version`| Not set   | Version of the OneKS monitor chart to deploy. |

Add the following block to `/etc/one/oneks-server.conf`:

```yaml
:monitor:
  :endpoint: 'http://169.254.16.9:10780/api/v1'
  :chart_repo: 'https://opennebula.github.io/cluster-api-provider-opennebula/charts/'
  :chart_version: '0.1.0'
```

{{< alert title="Warning" type="warning" >}}
Review the existing `:server` block in `/etc/one/oneks-server.conf` and ensure it allows the OneKS API to accept connections forwarded through TProxy:

```yaml
:server:
  :environment: production
  :bind: 0.0.0.0
  :port: 10780
```

You can use the Front-end address configured in the TProxy rule instead of `0.0.0.0`. The default loopback address (`127.0.0.1`) does not accept these forwarded connections.
{{< /alert >}}

{{< alert title="Note" type="info" >}}
The monitor `:endpoint` above uses the TProxy link-local address. Before enabling the monitor, ensure that the `:tproxy` list in `/var/lib/one/remotes/etc/vnm/OpenNebulaNetwork.conf` includes the following entries for OneGate, OpenNebula XML-RPC, and the OneKS API. Preserve any other existing entries:

```yaml
:tproxy:
  - :remote_addr: 192.168.150.1 # Front-end IP
    :remote_port: 5030
    :service_port: 5030
  - :remote_addr: 192.168.150.1 # Front-end IP
    :remote_port: 2633
    :service_port: 2633
  - :remote_addr: 192.168.150.1 # Front-end IP
    :remote_port: 10780
    :service_port: 10780
```

Replace `192.168.150.1` with the Front-end IP address accessible from the hypervisor Hosts. Set `:remote_port` to the port on which the OneKS API listens (`:port` in the `:server` block of `oneks-server.conf`, default `10780`) to forward requests from the OneKS monitor through TProxy. Save the file, then run the following command on the Front-end as the `oneadmin` system user to synchronize the configuration with the hypervisor Hosts:

```shell
onehost sync -f
```

See [Transparent Proxy Configuration]({{% relref "platform_services/oneks/getting_started/basic_configuration/#transparent-proxy-configuration" %}}) for the required OneGate endpoint configuration.
{{< /alert >}}

## Appliance Configuration

OneKS uses an appliance image and its VM Template to create Kubernetes Clusters. The appliance is available through the OpenNebula Marketplace and must be available in an image datastore accessible to the target OpenNebula
Cluster.

| **Attribute**                | **Default** | **Description** |
|--------------------------|---------|-------------|
| `:appliance_auto_import` | `true`  | If `true`, OneKS imports the appliance from the OpenNebula Marketplace when the service starts. Disable this option in air-gapped environments. |

### Automatic Marketplace Import

By default, OneKS imports the appliance specified by the control-plane family from the OpenNebula Marketplace into the default image datastore when the service starts.

If the target OpenNebula Cluster cannot access that datastore, import the OneKS appliance from the Marketplace into an alternative image datastore accessible from the target Cluster. See [OpenNebula Marketplace Appliances]({{% relref "product/virtual_machines_operation/guest_operating_systems/creating_images/#add-content-marketplace" %}}) for more details.

### Updating the Appliance

To update the OneKS appliance, delete its existing VM Template and appliance image from OpenNebula, then reimport the latest version of the [OneKS appliance from the OpenNebula Marketplace](https://marketplace.opennebula.io/appliance/c3ecb387-e726-49fe-975d-fa39c6d40d05). If automatic import is enabled, restart `opennebula-ks.service` after deleting both resources to import them again. Otherwise, manually download and import the appliance image and its VM Template from the OpenNebula Marketplace.

The updated appliance is used only for newly created K8s Clusters. Updating it does not modify existing clusters or enable monitor support in clusters created without it.

### Air-Gapped Environments

If the Front-end Host cannot access the OpenNebula Marketplace, disable automatic appliance import in `/etc/one/oneks-server.conf`:

```yaml
:appliance_auto_import: false
```

Then manually download the appliance image and its VM Template from the [OpenNebula Public Marketplace](https://marketplace.opennebula.io/) and import them into your OpenNebula installation. To allow OneKS to discover the imported image automatically, add the following attribute to the image. The `ONEKS_APPLIANCE_ID` value must match the `appliance_id` configured in the `seed_vm` dependency of the control-plane family file located in `/var/lib/one/oneks/controlplanes/<family>/controlplane.conf`:

```default
ONEKS_APPLIANCE_ID="c3ecb387-e726-49fe-975d-fa39c6d40d05"
```

The VM Template must reference the marked appliance image as a disk. The image must be stored in an image datastore accessible from the target OpenNebula Cluster.

If Kubernetes Clusters are deployed across multiple OpenNebula Clusters that do not share an image datastore, manually import and mark an appliance image, together with its VM Template, for each Cluster.

## Readiness Check Configuration

The optional `:readiness` section enables the OneKS readiness check service. When it is enabled, users can validate the full deployment placement that will be used by a K8s Cluster before starting a deployment.

The readiness check uses the OneKS appliance dependency defined by the selected control-plane family. It deploys a temporary probe VM from the same appliance and image datastore resolution path used by the real K8s Cluster provisioning flow.

Comment out the full `:readiness` section to disable the readiness check service.

| **Attribute**                         | **Default**                                 | **Description** |
|-----------------------------------|-----------------------------------------|-------------|
| `:readiness` / `:external_url`    | `https://get.rke2.io`                   | Public URL used by the probe VM to validate DNS resolution and outbound internet access. |
| `:readiness` / `:timeout`         | `60`                                    | Maximum time, in seconds, to wait for the probe VM and each readiness check step. |

## Operational Defaults

These values control retry behavior, concurrency, cooldowns, and generated resource names.

| **Attribute**             | **Default** | **Description** |
|-----------------------|---------|-------------|
| `:retries`            | `5`     | Number of retries for operations that can be retried after an aborted call. |
| `:default_cooldown`   | `300`   | Cooldown period, in seconds, after a scale operation. This prevents immediate repeated scale actions. |
| `:concurrency`        | `10`    | Number of worker threads used for K8s Cluster actions. Increase it only when the Front-end, OpenNebula, and the infrastructure can handle more concurrent lifecycle operations. |
| `:base_name`          | `oneks` | Prefix used when OneKS generates names for created resources. Change it to separate resources created by different OneKS environments. |

## Authentication

These options define how the OneKS API authenticates requests and how it authenticates against OpenNebula core.

| **Attribute**         | **Default**      | **Description** |
|-------------------|--------------|-------------|
| `:auth`           | `opennebula` | Authentication driver for incoming OneKS API requests. With `opennebula`, credentials are validated against OpenNebula. |
| `:core_auth`      | `cipher`     | Authentication driver used to communicate with OpenNebula core. Supported values are `cipher` for symmetric token encryption and `x509` for X.509 certificate based token encryption. |
| `:expire_delta`   | `3600`       | Token lifetime window, in seconds. Tune it according to the token expiration policy used by the deployment. |

## Logging

These values configure the OneKS service logging behavior and are defined under the `:log` section of the configuration file.

| **Attribute**            | **Default** | **Description** |
|----------------------|---------|-------------|
| `:log` / `:level`    | `3`     | Log verbosity. Values are `0` for ERROR, `1` for WARNING, `2` for INFO, and `3` for DEBUG. Use `3` for troubleshooting and reduce it in normal production operation if logs are too verbose. |
| `:log` / `:system`   | `file`  | Log destination. Supported values are `file` and `syslog`. |

Service logs are written to the standard OneKS log files. These files are useful to inspect general service activity, runtime errors, and unexpected failures. Service logs files can be found in the following paths:

```default
/var/log/one/oneks.log
/var/log/one/oneks.error
```

Each Cluster also has its own lifecycle log file. These per-cluster logs are useful to follow provisioning and monitoring operations for a specific Cluster:

```default
/var/log/one/oneks/<cluster_id>.log
```

With `ONE_LOCATION` set, these log files can be found in the below paths:

```default
$ONE_LOCATION/var/oneks.log
$ONE_LOCATION/var/oneks.error
$ONE_LOCATION/var/oneks/<cluster_id>.log
```

## Service Management

OneKS is managed through the packaged systemd unit `opennebula-ks.service`.

Use the following command to start the OneKS service:

```shell
systemctl start opennebula-ks.service
```

Use this command to check the current status of the service:

```shell
systemctl status opennebula-ks.service
```

Use this command to stop the OneKS service:

```shell
systemctl stop opennebula-ks.service
```

Use this command to restart the service after configuration changes or when troubleshooting:

```shell
systemctl restart opennebula-ks.service
```

When debugging service errors, always check the systemd journal for the OneKS unit:

```shell
journalctl -u opennebula-ks.service
```

## Related Configuration

OneKS relies on several OpenNebula services and network endpoints:

| **Area**                 | **What to Check** |
|----------------------|---------------|
| OneGate              | OneGate must be reachable by the Seed VM during provisioning. |
| OpenNebula XML-RPC   | `:one_xmlrpc` must point to the OpenNebula daemon endpoint used by the OneKS server. |
| TProxy               | `:one_xmlrpc_tproxy` must match the XML-RPC endpoint exposed through the transparent proxy network. When the monitor is enabled, TProxy must also forward port `10780` to the OneKS API. |
| OneKS monitor        | The `:monitor` endpoint must be reachable from the K8s Cluster, and the configured Helm repository must provide the selected chart version. |
| OpenNebula events    | `:subscriber_endpoint` must match the event endpoint configured in `oned.conf`. |
| Service logs         | Use service logs for daemon issues and per-cluster logs for provisioning, scaling, upgrade, and deletion workflows. |

## Public Virtual Network for LoadBalancer Services

Before deploying an application that uses a Kubernetes `LoadBalancer` Service managed by the [Kubernetes Cloud Provider]({{% relref "product/integration_references/kubernetes/kubernetes_cloud_provider/" %}}), configure the following address ranges on the public Virtual Network selected for the K8s Cluster. This configuration is required for OneLLM, which uses a `LoadBalancer` Service to expose its gateway.

* An IPv4 address range (`TYPE = "IP4"`) at `AR_ID = 0`, with one free IP address per `LoadBalancer` Service.
* An Ethernet address range (`TYPE = "ETHER"`) at `AR_ID = 1`, with a free MAC lease for the load balancer's Virtual Router.

For instructions, see [Managing Address Ranges]({{% relref "product/cluster_configuration/networking_system/manage_vnets#managing-address-ranges" %}}).

## Example Configuration

```yaml
################################################################################
# Server Configuration
################################################################################

:one_xmlrpc: http://localhost:2633/RPC2
:one_xmlrpc_tproxy: http://169.254.16.9:2633/RPC2

:server:
  :environment: production
  :bind: 0.0.0.0
  :port: 10780

:subscriber_endpoint: 'tcp://localhost:2101'
:subscriber_timeout: 10

################################################################################
# Kubernetes Configuration
################################################################################

:kubectl_path: '/var/lib/rancher/rke2/bin/kubectl'
:kubeconfig_path: '/etc/rancher/rke2/rke2.yaml'
:k8s_timeout: 15

################################################################################
# Monitor Configuration
################################################################################

:monitor:
  :endpoint: 'http://169.254.16.9:10780/api/v1'
  :chart_repo: 'https://opennebula.github.io/cluster-api-provider-opennebula/charts/'
  :chart_version: '0.1.0'

################################################################################
# Cluster Readiness Check
################################################################################

:readiness:
  :external_url: 'https://get.rke2.io'
  :timeout: 60

################################################################################
# Defaults
################################################################################

:retries: 5
:default_cooldown: 300
:concurrency: 10
:base_name: 'oneks'

################################################################################
# Auth
################################################################################

:auth: opennebula
:core_auth: cipher
:expire_delta: 3600

################################################################################
# Log
################################################################################

:log:
  :level: 3
  :system: file
```
