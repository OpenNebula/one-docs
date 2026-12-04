---
title: "Model Deployment Lifecycle Management"
linkTitle: "Model Deployment Lifecycle Management"
date: "2026-12-01"
description:
type: docs
aliases: ["/platform_services/onellm/deployments/"]
weight: 2
---

A Model Deployment runs a registered Model on an existing OneKS Kubernetes Cluster. Before starting, [register the Model]({{% relref "platform_services/onellm/management/models_management.md" %}}) and complete [Basic Configuration]({{% relref "platform_services/onellm/getting_started/basic_configuration.md" %}}).

## Create a Deployment

{{< tabpane text=true right=false >}}
{{% tab header="**Interfaces**:" disabled=true /%}}

{{% tab header="Sunstone"%}}
In Sunstone, follow these steps:

1. Open **OneLLM -> Deployments** and start **Create Deployment**.
2. In **General**, enter a name and optional description, select a registered Model, and select the inference engine and orchestrator.
3. In **Configuration**, select the prepared Kubernetes Cluster and enter CPU, memory, and GPU capacity.
4. Leave advanced YAML configuration disabled to use the generated manifest. For customization before creation, see [Customizing Model Deployments]({{% relref "platform_services/onellm/references/customizing_model_deployments.md" %}}).
5. Submit the form and follow the deployment's status and logs.

> **Sunstone screenshot placeholder:** Create Deployment wizard: General step with Model, inference engine, and orchestrator.

> **Sunstone screenshot placeholder:** Create Deployment wizard: Configuration step with Cluster, CPU, memory, and GPU fields.
{{% /tab %}}

{{% tab header="CLI"%}}
Starting from a registered Model and a prepared OneKS Cluster, find their IDs with `onellm list models` and `oneks list clusters`. Then use `onellm create deployment` and complete the interactive form as shown below. This example uses Model ID `12` and Cluster ID `7`.

```shell
onellm create deployment
> Deployment name: example-inference
> Description (optional): Small model for inference testing
> Select a Model:
    0: smollm2-135m-instruct (ID: 12)
    Select an option by number: 0
> Select an engine:
    0: vllm
    Select an option by number: 0
> Select an orchestrator:
    0: kserve
    Select an option by number: 0

DEPLOYMENT LOCATION
> Select a K8s Cluster:
    0: inference-cluster (ID: 7)
    Select an option by number: 0

DEPLOYMENT CAPACITY
There are some parameters that require user input.
  * (cpu) CPU [type: number]
    Enter a number: 4
  * (memory) Memory (Kubernetes quantity, e.g. 16Gi) [type: string]
    16Gi
  * (gpu) GPUs (non-negative integer) [type: number]
    Enter a number: 0

ENGINE
There are some parameters that require user input.
  * (gpu_memory_utilization) Fraction of GPU memory to be used for the model executor, between 0 and 1. [type: number]
    Enter a number (0 to 1):

ADVANCED CONFIGURATION
OneLLM generates the Kubernetes manifest from the settings above.
Edit the generated YAML for advanced or custom configuration? [y/N] n
ID: 42
```

Press Enter to leave the optional GPU memory utilization setting empty. Add `--wait` to follow lifecycle logs after creation.

Alternatively, use `--file deployment.json` to provide a JSON document using the request fields described in the [OneKS REST API Reference]({{% relref "platform_services/oneks/references/oneks_api.md" %}}).
{{% /tab %}}

{{% tab header="API"%}}
Use the following request to create a Model Deployment from a registered Model on a prepared OneKS Cluster:

```shell
curl -u "$(cat /var/lib/one/.one/one_auth)" \
  -X POST \
  http://127.0.0.1:10780/api/v1/model-deployments \
  -H "Content-Type: application/json" \
  -d '{
    "name": "example-inference",
    "model_id": 12,
    "cluster_id": 7,
    "orchestrator": {
      "type": "kserve"
    },
    "engine": {
      "type": "vllm"
    },
    "roles": {
      "main": {
        "replicas": 1,
        "resources": {
          "cpu": 4,
          "memory": "16Gi",
          "gpu": 0
        }
      }
    }
  }'
```

Use the ID returned by creation to inspect the deployment and follow its lifecycle. The example IDs `12` and `7` refer to the Model and Cluster.

For further details about the API, see the [OneKS REST API Reference]({{% relref "platform_services/oneks/references/oneks_api.md" %}}).
{{% /tab %}}

{{< /tabpane >}}

Creation starts an asynchronous operation. Wait for `RUNNING` before using the inference URL.

### Creation Fields

| **Field** | **Purpose** |
| --- | --- |
| `name` | Deployment name, up to 63 lowercase letters, digits, or hyphens, beginning and ending with a letter or digit. |
| `description` | Optional descriptive text. |
| `model_id` | Numeric ID of a registered Model accessible to the user. |
| `cluster_id` | Numeric ID of a prepared OneKS Cluster accessible to the user. |
| `orchestrator` | Orchestrator type and its supported options. The supplied type is `kserve`. |
| `engine` | Engine type and its supported options. The supplied type is `vllm`. |
| `roles.main.replicas` | Replica count; the standard configuration accepts `1`. |
| `roles.main.resources` | CPU, memory, and GPU requests for the main workload. |
| `manifest` | Optional raw Kubernetes YAML string. See [Customizing Model Deployments]({{% relref "platform_services/onellm/references/customizing_model_deployments.md" %}}). |

When `manifest` is omitted, OneLLM generates it from the structured settings. A custom manifest replaces that generated YAML; the Model, Cluster, engine, orchestrator, and role settings are still required.

### Deployment Capacity

CPU must be a positive number; fractional CPU values are accepted. Memory must be a positive Kubernetes quantity, such as `16Gi`, in CLI or file input. Sunstone provides a memory unit selector. GPU must be a non-negative integer: use `0` for CPU inference or a positive count for NVIDIA GPU inference.

The standard configuration supports one `main` replica. The generated manifest sets CPU and memory requests and limits to the selected values, and adds matching NVIDIA GPU requests and limits when GPU is greater than zero.

Capacity settings request resources within existing worker VMs. They do not resize a VM or add workers. Ensure a suitable worker has enough available CPU, RAM, GPU resources, and model storage. A ready Cluster can still lack enough capacity to schedule or load a particular Model.

## Orchestrators

The orchestrator controls how OneLLM deploys and removes the serving resources. Select it when creating the deployment. OneLLM provides the following orchestrator.

### KServe

The KServe orchestrator (`kserve`) requires the OneLLM Ready application and ready `onellm` workers described in [Basic Configuration]({{% relref "platform_services/onellm/getting_started/basic_configuration.md" %}}).

It generates an `LLMInferenceService` in `onellm-system`, connected to the shared `onellm-gateway`, and a `LocalModelNamespaceCache` for the registered Model URI. It prepares or reuses cache credentials separately from the serving manifest. The serving workload selects workers labeled `kserve/localmodel=worker`.

KServe has no additional orchestrator-specific fields in the standard creation form. Use the generated manifest as the starting point for [advanced settings]({{% relref "platform_services/onellm/references/customizing_model_deployments.md" %}}).

## Inference Engines

The inference engine supplies the runtime that loads the Model and handles requests. Select it independently from the orchestrator during creation. OneLLM provides the following engine.

### vLLM

The vLLM engine (`vllm`) supplies the serving image, command, arguments, and environment used by the Kubernetes workload. OneLLM selects the vLLM CPU image when GPU is `0`, or the GPU image when GPU is greater than zero. The supplied images use vLLM `v0.30.0`.

The generated runtime loads the Model from `/mnt/models` and uses the serving name `onellm-<DEPLOYMENT_ID>`. Changing the deployment's display name does not change that serving identity. Model compatibility and memory requirements still depend on the selected Model and runtime.

The optional `engine.gpu_memory_utilization` field controls the fraction of GPU memory used by the vLLM model executor. Supply a number greater than `0` and at most `1`, such as `0.9`. Omit it to use the runtime default. This option does not assign GPUs or replace `roles.main.resources.gpu`.

For example, the engine section for a GPU deployment can include:

```yaml
engine:
  type: vllm
  gpu_memory_utilization: 0.9
```

For other runtime arguments or environment changes, use [Customizing Model Deployments]({{% relref "platform_services/onellm/references/customizing_model_deployments.md" %}}) before creation.

## Monitor a Deployment

Creation and deletion are asynchronous. Inspect the deployment state and lifecycle logs to follow progress; use the inference URL after the deployment reaches `RUNNING`. See [Monitoring and Troubleshooting]({{% relref "platform_services/onellm/management/monitoring_and_troubleshooting.md" %}}) for the lifecycle state table, log commands, and Kubernetes checks.

The inference URL comes from the Cluster monitor. Clients need network access to that address. The URL serves model traffic and is separate from the OneKS management API.

## Update Metadata and Access

You can update the deployment's name and description. The Model, Cluster, orchestrator, engine, resource settings, and saved manifest are immutable through the update operation. Create another deployment to change its serving configuration.

{{< tabpane text=true right=false >}}
{{% tab header="**Interfaces**:" disabled=true /%}}

{{% tab header="Sunstone"%}}
Use the deployment metadata controls in Sunstone to edit its name and description. Use the ownership and permissions controls to manage access.

> **Sunstone screenshot placeholder:** Deployment metadata editor and ownership and permissions controls.
{{% /tab %}}

{{% tab header="CLI"%}}
Find the deployment ID with `onellm list deployments`. Then use `onellm update deployment` to open its metadata editor. This example uses deployment ID `42`.

```shell
onellm update deployment 42
```

Save and close the editor, then inspect the updated deployment:

```shell
onellm show deployment 42
ONELLM DEPLOYMENT 42 INFORMATION
ID                  : 42
NAME                : example-inference
DESCRIPTION         : Shared inference deployment
USER                : oneadmin
GROUP               : oneadmin
STATE               : DEPLOYING
MODEL ID            : 12
K8S CLUSTER ID      : 7
REGISTRATION TIME   : 12/03 10:05:00
...
```

Change ownership or permissions as needed:

```shell
onellm chmod deployment 42 640
onellm chown deployment 42 10
onellm chgrp deployment 42 100
```

Alternatively, use `--file metadata.json` with `onellm update deployment` to provide a JSON document using the request fields described in the [OneKS REST API Reference]({{% relref "platform_services/oneks/references/oneks_api.md" %}}).
{{% /tab %}}

{{% tab header="API"%}}
Use the following request to update a Model Deployment's metadata:

```shell
curl -u "$(cat /var/lib/one/.one/one_auth)" \
  -X PATCH \
  http://127.0.0.1:10780/api/v1/model-deployments/42 \
  -H "Content-Type: application/json" \
  -d '{
    "description": "Shared inference deployment"
  }'
```

To manage access:

```shell
curl -u "$(cat /var/lib/one/.one/one_auth)" \
  -X POST \
  http://127.0.0.1:10780/api/v1/model-deployments/42/chmod \
  -H "Content-Type: application/json" \
  -d '{
    "octet": "640"
  }'
```

```shell
curl -u "$(cat /var/lib/one/.one/one_auth)" \
  -X POST \
  http://127.0.0.1:10780/api/v1/model-deployments/42/chown \
  -H "Content-Type: application/json" \
  -d '{
    "owner_id": 10
  }'
```

```shell
curl -u "$(cat /var/lib/one/.one/one_auth)" \
  -X POST \
  http://127.0.0.1:10780/api/v1/model-deployments/42/chgrp \
  -H "Content-Type: application/json" \
  -d '{
    "group_id": 100
  }'
```

For further details about the API, see the [OneKS REST API Reference]({{% relref "platform_services/oneks/references/oneks_api.md" %}}).
{{% /tab %}}

{{< /tabpane >}}

## Recover a Deployment

Inspect the error, lifecycle logs, worker capacity, and Kubernetes resources before recovery. Recovery supports these actions:

| **Action** | **Effect** |
| --- | --- |
| Retry (`retry`) | Retry the failed deployment or deletion operation. A reported runtime failure without an active operation starts a new deployment attempt. |
| Success (`success`) | Resolve the current lifecycle step as successful. |
| Failure (`failure`) | Resolve the current lifecycle step as failed. |
| Delete from database (`delete-db`) | Abandon the operation and remove the OpenNebula deployment record, leaving Kubernetes resources untouched. |

Retry applies to `DEPLOYING_FAILURE` and `DELETING_FAILURE`. Success and failure require an active lifecycle operation; they record an operator decision rather than repair the Kubernetes workload.

{{< tabpane text=true right=false >}}
{{% tab header="**Interfaces**:" disabled=true /%}}

{{% tab header="Sunstone"%}}
Select the deployment in **OneLLM -> Deployments**, choose **Recover**, and select the appropriate action.

> **Sunstone screenshot placeholder:** Model Deployment recovery dialog with the available actions.
{{% /tab %}}

{{% tab header="CLI"%}}
Find the failed deployment with `onellm list deployments`, then use `onellm recover deployment --retry` to retry its current operation. This example uses deployment ID `42`.

```shell
onellm recover deployment 42 --retry
```

Follow the retried operation in its lifecycle logs:

```shell
onellm logs deployment 42 --all --follow
Thu Dec 03 10:10:00 2026 [I] [MDP]: Starting Model Deployment recovery action retry
...
```

The other recovery options are `--success`, `--failure`, and `--delete-db`. See the action table above to choose the appropriate operation.
{{% /tab %}}

{{% tab header="API"%}}
Use the following request to retry a failed deployment or deletion operation:

```shell
curl -u "$(cat /var/lib/one/.one/one_auth)" \
  -X POST \
  http://127.0.0.1:10780/api/v1/model-deployments/42/recover \
  -H "Content-Type: application/json" \
  -d '{
    "action": "retry"
  }'
```

An accepted recovery returns `202 Accepted` without a response body. Inspect the deployment and logs to follow the retried operation.

For further details about the API, see the [OneKS REST API Reference]({{% relref "platform_services/oneks/references/oneks_api.md" %}}).
{{% /tab %}}

{{< /tabpane >}}

{{< alert title="Warning" type="warning" >}}
Use success or failure only after checking the actual operation result. Database-only deletion leaves serving resources running or partially deleted and removes OneLLM's record for managing them. Arrange manual cleanup before using `delete-db`.
{{< /alert >}}

## Delete a Deployment

{{< tabpane text=true right=false >}}
{{% tab header="**Interfaces**:" disabled=true /%}}

{{% tab header="Sunstone"%}}
Select the deployment in **OneLLM -> Deployments** and choose **Delete**.

> **Sunstone screenshot placeholder:** Model Deployment deletion action and confirmation dialog.
{{% /tab %}}

{{% tab header="CLI"%}}
Find the deployment ID with `onellm list deployments`, then use `onellm delete deployment` to remove its serving workload. This example uses deployment ID `42`.

```shell
onellm delete deployment 42
```

Follow cleanup in the lifecycle logs:

```shell
onellm logs deployment 42 --all --follow
Thu Dec 03 10:15:00 2026 [I] [MDP]: Starting Model Deployment deletion
...
```

After cleanup completes, the deployment no longer appears in `onellm list deployments`.
{{% /tab %}}

{{% tab header="API"%}}
Use the following request to delete a Model Deployment:

```shell
curl -u "$(cat /var/lib/one/.one/one_auth)" \
  -X DELETE \
  http://127.0.0.1:10780/api/v1/model-deployments/42
```

An accepted deletion returns `202 Accepted` without a response body. Cleanup continues asynchronously.

For further details about the API, see the [OneKS REST API Reference]({{% relref "platform_services/oneks/references/oneks_api.md" %}}).
{{% /tab %}}

{{< /tabpane >}}

Normal deletion is allowed from `PENDING`, `RUNNING`, `DEPLOYING_FAILURE`, or `DELETING_FAILURE`. It removes the deployment's serving resource and waits for monitor confirmation before removing the record. If it fails, inspect the error and retry cleanup.

Deletion preserves the registered Model, shared model cache, OneLLM Ready application, worker groups, and Kubernetes Cluster. OneKS prevents Cluster deletion while any Model Deployment records still reference it, including deployments owned by other users. Delete those deployments first.
