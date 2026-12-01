---
title: "Model Deployments"
linkTitle: "Model Deployments"
date: "2026-12-01"
description: "Deploy a registered Model, monitor its lifecycle, and manage recovery and deletion."
type: docs
weight: 4
---

A Model Deployment runs a registered Model on an existing OneKS Kubernetes Cluster. Before starting, [register the Model]({{% relref "platform_services/onellm/models.md" %}}) and complete [Prerequisites and Setup]({{% relref "platform_services/onellm/setup.md" %}}).

## Create a Deployment

In Sunstone, follow these steps:

1. Open **OneLLM -> Deployments** and start **Create Deployment**.
2. In **General**, enter a name and optional description, select a registered Model, and select the inference engine and orchestrator.
3. In **Configuration**, select the prepared Kubernetes Cluster and enter CPU, memory, and GPU capacity.
4. Leave advanced YAML configuration disabled to use the generated manifest. For customization before creation, see [Advanced Configuration]({{% relref "platform_services/onellm/advanced_configuration.md" %}}).
5. Submit the form and follow the deployment's status and logs.

Creation starts an asynchronous operation. Wait for `RUNNING` before using the inference URL.

To create interactively from the CLI, run:

```shell
onellm create deployment --wait
```

The CLI asks for the Model, engine, orchestrator, Cluster, and capacity. It then offers to edit the generated YAML. The `--wait` option follows lifecycle logs after creation; you can also inspect the deployment later.

For file-based creation, save a configuration such as the following in `deployment.yaml`. Replace the Model and Cluster IDs with your own, and choose capacity that fits the Model and available workers:

```yaml
name: example-inference
model_id: 12
cluster_id: 7
orchestrator:
  type: kserve
engine:
  type: vllm
roles:
  main:
    replicas: 1
    resources:
      cpu: 4
      memory: 16Gi
      gpu: 0
```

To submit it, run:

```shell
onellm create deployment --file deployment.yaml
```

### Deployment Capacity

CPU must be a positive number; fractional CPU values are accepted. Memory must be a positive Kubernetes quantity, such as `16Gi`, in CLI or file input. Sunstone provides a memory unit selector. GPU must be a non-negative integer: use `0` for CPU inference or a positive count for NVIDIA GPU inference.

The standard configuration supports one `main` replica. The generated manifest sets CPU and memory requests and limits to the selected values, and adds matching NVIDIA GPU requests and limits when GPU is greater than zero.

Capacity settings request resources within existing worker VMs. They do not resize a VM or add workers. Ensure a suitable worker has enough available CPU, RAM, GPU resources, and model storage. A ready Cluster can still lack enough capacity to schedule or load a particular Model.

## Orchestrators

The orchestrator controls how OneLLM deploys and removes the serving resources. Select it when creating the deployment. OpenNebula 7.6 provides the following orchestrator.

### KServe

The KServe orchestrator (`kserve`) requires the OneLLM Ready application and ready `onellm` workers described in [Prerequisites and Setup]({{% relref "platform_services/onellm/setup.md" %}}).

It generates an `LLMInferenceService` in `onellm-system`, connected to the shared `onellm-gateway`, and a `LocalModelNamespaceCache` for the registered Model URI. It prepares or reuses cache credentials separately from the serving manifest. The serving workload selects workers labeled `kserve/localmodel=worker`.

KServe has no additional orchestrator-specific fields in the standard creation form. Use the generated manifest as the starting point for [advanced settings]({{% relref "platform_services/onellm/advanced_configuration.md" %}}).

## Inference Engines

The inference engine supplies the runtime that loads the Model and handles requests. Select it independently from the orchestrator during creation. OpenNebula 7.6 provides the following engine.

### vLLM

The vLLM engine (`vllm`) supplies the serving image, command, arguments, and environment used by the Kubernetes workload. OneLLM selects the vLLM CPU image when GPU is `0`, or the GPU image when GPU is greater than zero. The supplied images use vLLM `v0.30.0`.

The generated runtime loads the Model from `/mnt/models` and uses the serving name `onellm-<DEPLOYMENT_ID>`. Changing the deployment's display name does not change that serving identity. vLLM has no additional engine-specific fields in the standard form. Model compatibility and memory requirements still depend on the selected Model and runtime.

## Check Status and Logs

Open the deployment in Sunstone to inspect its state, selected Model and Cluster, capacity, and inference URL. Use **Logs** for lifecycle output and **Manifest** to view the saved Kubernetes manifest.

The deployment lifecycle uses these states:

| **State** | **Meaning** |
| --- | --- |
| `PENDING` | The record has been created and deployment has not started yet. |
| `DEPLOYING` | OneLLM is applying the serving resources and waiting for inference readiness. |
| `RUNNING` | The monitor has reported inference readiness and supplied the inference URL. |
| `DEPLOYING_FAILURE` | Deployment failed or the monitor reported a runtime failure. Inspect the error and logs. |
| `DELETING` | Serving-resource deletion is in progress. |
| `DELETING_FAILURE` | Deletion failed and needs recovery. |
| `DONE` | Cleanup completed; OneLLM removes the deployment record. |

To inspect a deployment and follow its lifecycle logs, replace `<DEPLOYMENT_ID>` with its numeric ID:

```shell
onellm show deployment <DEPLOYMENT_ID>
onellm logs deployment <DEPLOYMENT_ID> --all --follow
```

These are OneLLM lifecycle logs. For container output and Kubernetes scheduling failures, retrieve the [Cluster kubeconfig]({{% relref "platform_services/oneks/getting_started/quick_start.md#retrieve-the-kubeconfig" %}}) and inspect the workload in `onellm-system` with Kubernetes tools. A lifecycle log can be unavailable before its log file has been created.

The inference URL comes from the Cluster monitor. Clients need network access to that address. The URL serves model traffic; it is separate from the OneKS management API.

## Update Metadata and Access

You can update the deployment's name and description. The Model, Cluster, orchestrator, engine, resource settings, and saved manifest are immutable through the update operation. Create another deployment to change its serving configuration.

To edit permitted metadata using the CLI's editor, run:

```shell
onellm update deployment <DEPLOYMENT_ID>
```

Sunstone also provides ownership and permissions controls. The CLI provides `chmod`, `chown`, and `chgrp` operations for `deployment` resources.

## Recover a Deployment

Inspect the error, lifecycle logs, worker capacity, and Kubernetes resources before choosing **Recover** in Sunstone. Recovery supports these actions:

| **Action** | **Effect** |
| --- | --- |
| Retry (`retry`) | Retry the failed deployment or deletion operation. A reported runtime failure without an active operation starts a new deployment attempt. |
| Success (`success`) | Resolve the current lifecycle step as successful. |
| Failure (`failure`) | Resolve the current lifecycle step as failed. |
| Delete from database (`delete-db`) | Abandon the operation and remove the OpenNebula deployment record, leaving Kubernetes resources untouched. |

Retry applies to `DEPLOYING_FAILURE` and `DELETING_FAILURE`. Success and failure require an active lifecycle operation; they record an operator decision rather than repair the Kubernetes workload.

To retry a failed operation from the CLI, run:

```shell
onellm recover deployment <DEPLOYMENT_ID> --retry
```

The other CLI options are `--success`, `--failure`, and `--delete-db`.

{{< alert title="Warning" type="warning" >}}
Use success or failure only after checking the actual operation result. Database-only deletion leaves serving resources running or partially deleted and removes OneLLM's record for managing them. Arrange manual cleanup before using `delete-db`.
{{< /alert >}}

## Delete a Deployment

Select **Delete** in Sunstone or run:

```shell
onellm delete deployment <DEPLOYMENT_ID>
```

Normal deletion is allowed from `PENDING`, `RUNNING`, `DEPLOYING_FAILURE`, or `DELETING_FAILURE`. It removes the deployment's serving resource and waits for monitor confirmation before removing the record. If it fails, inspect the error and retry cleanup.

Deletion preserves the registered Model, shared model cache, OneLLM Ready application, worker groups, and Kubernetes Cluster. OneKS prevents Cluster deletion while any Model Deployment records still reference it, including deployments owned by other users. Delete those deployments first.
