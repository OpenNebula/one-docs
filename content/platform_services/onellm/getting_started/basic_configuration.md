---
title: "Basic Configuration"
linkTitle: "Basic Configuration"
date: "2026-12-01"
description:
type: docs
aliases: ["/platform_services/onellm/setup/"]
weight: 2
---

Before users create Model Deployments, prepare a OneKS Kubernetes Cluster with monitoring, OneLLM workers, and the OneLLM Ready application. Complete this preparation for each target Cluster before following the [Quick Start]({{% relref "platform_services/onellm/getting_started/quick_start.md" %}}).

## Prepare a Kubernetes Cluster with OneKS

Complete the [OneKS Basic Configuration]({{% relref "platform_services/oneks/getting_started/basic_configuration.md" %}}). Ensure to complete the [configuration for the GPU]({{% relref "platform_services/oneks/getting_started/basic_configuration/#configuring-the-worker-nodes-for-gpus" %}}) if you will be using a GPU for inference. 

OneLLM utilizes a Kubernetes load-balancer service. Therefore the public Virtual Network used for the OneKS Cluster that you will use to deploy OneLLM needs an additional Ethernet address range with an available MAC lease for the load balancer, as well as the IPv4 address range that will be used for the Virtual Router and Control Plane. Please refer to the [Configuration Documentation for LoadBalancer Services]({{% relref "platform_services/oneks/management/configuration/#public-virtual-network-for-loadbalancer-services" %}}). 

Next follow the first two steps of the [Managed Kubernetes Quick Start]({{% relref "platform_services/oneks/getting_started/quick_start.md" %}}) to create and access a Kubernetes Cluster:

* [Create a New K8s Cluster]({{% relref "platform_services/oneks/getting_started/quick_start/#create-a-new-k8s-cluster" %}})
  * It is recommended to increase the **Memory** of the **Single-Node Control Plane** to 8 Gb
* [Retrieve the Kubeconfig]({{% relref "platform_services/oneks/getting_started/quick_start/#retrieve-the-kubeconfig" %}})

**Do not** continue with the **Add Worker Capacity** section of that document, instead continue with [**Add OneLLM Workers**](#add-onellm-workers) below. 

The target OneKS Cluster must:

* Be in the `RUNNING` state
* Have its [OneKS monitor enabled and able to report to the OneKS service]({{% relref "platform_services/oneks/management/configuration.md#monitor-configuration" %}})

{{< alert title="Warning" type="warning" >}}
For OneLLM, allocating at least **8 GiB of RAM to each control-plane VM** is recommended to accommodate the shared platform services.
{{< /alert >}}

## Add OneLLM Workers

Add a node group from the **OneLLM Workers** family to the target OneKS Cluster. These workers provide the compute capacity and local model storage used by Model Deployments.

{{< tabpane text=true right=false >}}
{{% tab header="**Interfaces**:" disabled=true /%}}

{{% tab header="Sunstone"%}}
Node groups are the main operational unit for managing worker capacity in OneKS. After the K8s Cluster is running, you can add OneLLM worker capacity by creating a node group from the Sunstone Web UI.

From **Kubernetes -> K8S Clusters**, open the target K8s Cluster. Select the **Node Groups** tab, then click **+ Create Node Group**:

{{< image path="/images/onellm/light/cluster_nodegroups.png"
          pathDark="/images/onellm/dark/cluster_nodegroups.png"
alt="OneKS Cluster Node Groups tab and Create Node Group action" align="center" width="90%" mb="20px" >}}

The node-group creation wizard guides you through the required configuration steps. In the **General** step, provide the basic node group information. Enter a node group name and, optionally, a description:

{{< image path="/images/onellm/light/create_nodegroup_general.png"
          pathDark="/images/onellm/dark/create_nodegroup_general.png"
alt="OneLLM node-group General step" align="center" width="90%" mb="20px" >}}

In **Family**, select **OneLLM Workers**:

{{< image path="/images/onellm/light/create_nodegroup_family.png"
          pathDark="/images/onellm/dark/create_nodegroup_family.png"
alt="OneLLM Workers family selected in the node-group wizard" align="center" width="90%" mb="20px" >}}

In **Flavours**, select a worker node flavour from that family. The flavour defines the resource profile that will be used to deploy the worker nodes in this node group. Each flavour shows its default resource configuration, such as CPU, memory, and disk size.

{{< image path="/images/onellm/light/create_nodegroup_flavour.png"
          pathDark="/images/onellm/dark/create_nodegroup_flavour.png"
alt="OneLLM worker node flavour selection" align="center" width="90%" mb="20px" >}}

In **User inputs**, set the number of worker nodes to create. For example, set **Number of Worker Nodes** to `1` to create one OneLLM worker node. The remaining fields, such as **CPU**, **Virtual CPU**, **Memory**, and **Disk Size**, are populated from the selected flavour.

{{< image path="/images/onellm/light/create_nodegroup_inputs.png"
          pathDark="/images/onellm/dark/create_nodegroup_inputs.png"
alt="OneLLM node-group User inputs step" align="center" width="90%" mb="20px" >}}

After finishing the wizard, you will be redirected to the **Kubernetes Logs** view, where you can monitor the node group provisioning process.

{{< image path="/images/onellm/light/create_nodegroup_logs.png"
          pathDark="/images/onellm/dark/create_nodegroup_logs.png"
alt="Kubernetes Logs view showing OneLLM node-group provisioning" align="center" width="90%" mb="20px" >}}

Wait until the node group reaches the `RUNNING` state and the K8s Cluster returns to `RUNNING`.
{{% /tab %}}

{{% tab header="CLI"%}}

Starting from an existing OneKS Cluster, find its ID with `oneks list clusters`. Then use `oneks create nodegroup --cluster-id <CLUSTER_ID>` to add a node group from the **OneLLM Workers** family, completing the interactive form as shown below. This example uses Cluster ID `7`.

```shell
oneks create nodegroup --cluster-id 7
> Nodegroup name: onellm-workers
> Select a family for the Nodegroup:
    0: General Purpose
       Nodegroup configuration for general workloads

    1: OneLLM Workers
       Nodegroup configuration for OneLLM workloads, local model caching, and Longhorn shared model storage

    Select an option by number: 1
> Select a flavour for the Nodegroup:
    0: Extra Small OneLLM Worker Nodes
       Single OneLLM worker node deployment with minimal resources.
       2 CPU | 2 vCPU | 16 GB RAM | 256 GB Storage

    1: Small OneLLM Worker Nodes
       Small OneLLM worker node profile for lightweight workloads.
       4 CPU | 4 vCPU | 32 GB RAM | 256 GB Storage

    2: Medium OneLLM Worker Nodes
       Medium OneLLM worker node profile for balanced workloads.
       8 CPU | 8 vCPU | 64 GB RAM | 512 GB Storage

    3: Large OneLLM Worker Nodes
       Large OneLLM worker node profile for demanding workloads.
       16 CPU | 16 vCPU | 128 GB RAM | 1024 GB Storage

    4: Extra Large OneLLM Worker Nodes
       Extra large OneLLM worker node profile for very demanding workloads.
       32 CPU | 32 vCPU | 256 GB RAM | 2048 GB Storage

    Select an option by number: 0
There are some parameters that require user input.
  * (count) Number of Worker nodes [type: number]
    Enter a number: 1

ID: 21
```

After submitting the form, list the node groups to find the new group's ID:

```shell
oneks list nodegroups
 ID  USER      GROUP     NAME            ROLE       FLAVOUR      STATE         REGTIME
 21  oneadmin  oneadmin  onellm-workers  nodegroup  extra-small  PROVISIONING  12/03 10:00:00
```

Alternatively, use `--file workers.json` to provide a JSON document using the request fields described in the [OneKS REST API Reference]({{% relref "platform_services/oneks/references/oneks_api.md" %}}).
{{% /tab %}}

{{% tab header="API"%}}
Use the following request to create a node group from the `onellm` family:

```shell
curl -u "$(cat /var/lib/one/.one/one_auth)" \
  -X POST \
  http://127.0.0.1:10780/api/v1/clusters/7/nodegroups \
  -H "Content-Type: application/json" \
  -d '{
    "name": "onellm-workers",
    "family": "onellm",
    "flavour": "extra-small",
    "user_inputs_values": {
      "count": 1
    }
  }'
```

For further details about the API, see the [OneKS REST API Reference]({{% relref "platform_services/oneks/references/oneks_api.md" %}}).
{{% /tab %}}

{{< /tabpane >}}

For GPU inference, the administrator must also expose suitable NVIDIA GPUs to the worker VMs and make them available as Kubernetes GPU resources. Selecting a worker flavour does not assign a physical GPU. See [NVIDIA GPU Passthrough]({{% relref "product/cluster_configuration/pci_passthrough_sriov/nvidia_gpu_passthrough.md" %}}) for infrastructure preparation.

## Install OneLLM Ready Application

Install [**OneLLM Ready**]({{% relref "platform_services/oneks/catalog/onellm_ready.md" %}}) on the target OneKS Cluster after the OneLLM Workers are ready. The application prepares the shared services used by Model Deployments, including model caching and inference routing.

{{< tabpane text=true right=false >}}
{{% tab header="**Interfaces**:" disabled=true /%}}

{{% tab header="Sunstone"%}}
From **Kubernetes -> K8S Clusters**, open the target K8s Cluster. Select the **Applications** tab, then click **+ Install Application**:

{{< image path="/images/onellm/light/cluster_applications.png"
          pathDark="/images/onellm/dark/cluster_applications.png"
alt="OneKS Cluster Applications tab and Install Application action" align="center" width="90%" mb="20px" >}}

The application installation wizard guides you through the required configuration steps. In **Application**, select **OneLLM Ready** from the catalog:

{{< image path="/images/onellm/light/install_application_select.png"
          pathDark="/images/onellm/dark/install_application_select.png"
alt="OneLLM Ready selected in the application catalog" align="center" width="90%" mb="20px" >}}

In **Configuration**, keep **onellm-ready** as the release name, **kserve** as the target namespace, and namespace creation enabled:

{{< image path="/images/onellm/light/install_application_configuration.png"
          pathDark="/images/onellm/dark/install_application_configuration.png"
alt="OneLLM Ready configuration with release onellm-ready and namespace kserve" align="center" width="90%" mb="20px" >}}

In **User Inputs**, set **Local model cache size**, the model cache capacity allocated on each labeled worker. The default is **100Gi**:

{{< image path="/images/onellm/light/install_application_inputs.png"
          pathDark="/images/onellm/dark/install_application_inputs.png"
alt="OneLLM Ready User Inputs step with the local model cache size" align="center" width="90%" mb="20px" >}}

Finish the wizard to start installation. The release appears in the Cluster's **Applications** table. Open it to inspect installation progress and the managed dependencies.

{{< image path="/images/onellm/light/install_application_progress.png"
          pathDark="/images/onellm/dark/install_application_progress.png"
alt="OneLLM Ready installation progress in the Cluster Applications table" align="center" width="90%" mb="20px" >}}

Wait until the application reaches READY state before creating Model Deployments:

{{< image path="/images/onellm/light/install_application_ready.png"
          pathDark="/images/onellm/dark/install_application_ready.png"
alt="OneLLM Ready application in ready state with its managed dependencies" align="center" width="90%" mb="20px" >}}
{{% /tab %}}

{{% tab header="CLI"%}}
Starting from a OneKS Cluster with ready OneLLM Workers, find its ID with `oneks list clusters`. Then use `oneks install app` to install the **OneLLM Ready** application with catalog ID `159f4bdb-b793-45f0-8fa1-6ef99fa40742`, completing the interactive form as shown below. This example uses Cluster ID `7`.

```shell
oneks install app 159f4bdb-b793-45f0-8fa1-6ef99fa40742 --cluster-id 7
Application: OneLLM Ready
Version:     v0.2.0
Cluster:     7

There are some parameters that require user input.
  * (localModelCacheSize) Local model cache capacity allocated on each labeled worker node. [type: string]
    Press enter for default (100Gi).
```

After submitting the form, inspect the installed release:

```shell
oneks show cluster 7 --app onellm-ready
```

Wait until the application reaches `ready` before creating Model Deployments.

Alternatively, use `--file install.json` to provide a JSON document using the request fields described in the [OneKS REST API Reference]({{% relref "platform_services/oneks/references/oneks_api.md" %}}).
{{% /tab %}}

{{% tab header="API"%}}
Use the following request to install OneLLM Ready on the target Cluster:

```shell
curl -u "$(cat /var/lib/one/.one/one_auth)" \
  -X POST \
  http://127.0.0.1:10780/api/v1/clusters/7/applications \
  -H "Content-Type: application/json" \
  -d '{
    "application_id": "159f4bdb-b793-45f0-8fa1-6ef99fa40742",
    "release_name": "onellm-ready",
    "target_namespace": "kserve",
    "create_namespace": true,
    "user_input_values": {
      "localModelCacheSize": "100Gi"
    }
  }'
```

Installation returns `202 Accepted`. Inspect the release until it is ready:

```shell
curl -u "$(cat /var/lib/one/.one/one_auth)" \
  http://127.0.0.1:10780/api/v1/clusters/7/applications/onellm-ready
```

For further details about the API, see the [OneKS REST API Reference]({{% relref "platform_services/oneks/references/oneks_api.md" %}}).
{{% /tab %}}

{{< /tabpane >}}

## Configure User Access

To use OneLLM, users need an OpenNebula account and access to the OneKS Cluster where their Models will run. Registering Models and creating Model Deployments also requires permission to create OpenNebula Documents, which store these resources.

Models and Model Deployments have their own owners, groups, and permissions. Grant users access to the registered Models they need to deploy and to the Model Deployments they need to manage. See [Managing Permissions and ACL Rules]({{% relref "product/cloud_system_administration/multitenancy/chmod.md" %}}) for sharing resources and configuring access.

Users deploy Models within the worker capacity already prepared on the Cluster. Operators who create Clusters or worker groups also need the [OneKS infrastructure permissions]({{% relref "platform_services/oneks/getting_started/basic_configuration.md#user-permissions" %}}), access to the appliance, networks, and datastores, and sufficient quotas for the infrastructure VMs.

{{< alert title="Note" type="info" >}}
To enable the combined OneKS and OneLLM workflows in Sunstone, assign the **AI Operator view** to the intended user group through the [Sunstone view configuration]({{% relref "product/cloud_system_administration/multitenancy/fireedge_sunstone_views.md" %}}).

The AI Operator view provides access to **Kubernetes -> K8s Clusters** and **OneLLM -> Models / Deployments**:

{{< image path="/images/onellm/light/ai_operator_view.png"
          pathDark="/images/onellm/dark/ai_operator_view.png"
alt="AI Operator view with Kubernetes and OneLLM navigation and the Models list" align="center" width="90%" mb="20px" >}}

{{< /alert >}}

## Verify the Configuration

Before creating the first Model Deployment, check the following:

* **Cluster and monitoring**: Confirm that the target OneKS Cluster is `RUNNING` and has monitoring enabled. See [Monitor Configuration]({{% relref "platform_services/oneks/management/configuration.md#monitor-configuration" %}}).
* **OneLLM Workers**: In the Cluster's **Node groups** tab, confirm that a group from the **OneLLM Workers** family is `RUNNING` and its worker nodes are ready. These workers provide the capacity where inference workloads will run.
* **OneLLM Ready**: In the Cluster's **Applications** tab, confirm that the OneLLM Ready installation has reached `ready` and its managed dependencies have completed installation. The shared platform must be available before Model Deployments are created.
* **User access**: Confirm that the intended users can access the target Cluster and have permission to register Models and create Model Deployments. When using an existing Model, they also need access to its registration. See [Configure User Access](#configure-user-access) for the required permissions and Sunstone view settings.
* **GPUs, when required**: Confirm that the GPUs assigned to the worker VMs are available as Kubernetes GPU resources. The GPU count requested by a Model Deployment must fit the devices available on a suitable worker. This check is only needed for deployments that use GPUs. You can use the following command to confirm that GPUs are available:

  ```shell
  kubectl get nodes -o custom-columns='NAME:.metadata.name,GPUS:.status.allocatable.nvidia\.com/gpu'
  ```

## Next Steps

Once you’ve verified your configuration, follow the [Quick Start Guide]({{% relref "platform_services/onellm/getting_started/quick_start.md" %}}) to register a Model, create your first Model Deployment, and get its inference endpoint.
