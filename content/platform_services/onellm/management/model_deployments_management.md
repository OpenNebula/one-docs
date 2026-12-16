---
title: "OneLLM Model Deployments Management"
cardTitle: "Model Deployments Management"
linkTitle: "Model Deployments Management"
date: "2026-12-01"
description:
type: docs
aliases: ["/platform_services/onellm/deployments/", "/platform_services/onellm/management/model_deployment_lifecycle_management/"]
weight: 2
---

A Model Deployment runs a registered Model on an existing OneKS Kubernetes Cluster. Before starting, [register the Model]({{% relref "platform_services/onellm/management/models_management.md" %}}) and complete [Basic Configuration]({{% relref "platform_services/onellm/getting_started/basic_configuration.md" %}}).

## Create a Model Deployment

Create a Model Deployment from a registered Model on a prepared OneKS Cluster, using a supported [orchestrator]({{% relref "platform_services/onellm/references/deployment_orchestrators.md" %}}) and [engine]({{% relref "platform_services/onellm/references/deployment_engines.md" %}}). Choose CPU, memory, and GPU resources that fit the Model and the available worker capacity.

{{< tabpane text=true right=false >}}
{{% tab header="**Interfaces**:" disabled=true /%}}

{{% tab header="Sunstone"%}}
From **OneLLM -> Deployments**, click **Create Deployment**:

{{< image path="/images/onellm/light/deployments_list.png"
          pathDark="/images/onellm/dark/deployments_list.png"
alt="OneLLM Deployments list and Create Deployment action" align="center" width="90%" mb="20px" >}}

The creation wizard guides you through the required configuration steps. In **General**, enter a deployment name and optional description, then select the registered Model, inference engine, and orchestrator. This example uses **model-deployment-example** as the name, the **qwen3-0-6b** Model, **vllm** as the engine, and **kserve** as the orchestrator:

{{< image path="/images/onellm/light/create_deployment_general.png"
          pathDark="/images/onellm/dark/create_deployment_general.png"
alt="Create Deployment General step with the Qwen Model, vLLM engine, and KServe orchestrator" align="center" width="90%" mb="20px" >}}

In **Configuration**, select the prepared **K8s Cluster** and set the deployment capacity. This example uses Cluster **onellm-cluster**, **2** CPUs, **8 GB** of memory, and **1** GPU. Leave the optional **GPU Memory Utilization** field empty to use the runtime default:

{{< image path="/images/onellm/light/create_deployment_configuration.png"
          pathDark="/images/onellm/dark/create_deployment_configuration.png"
alt="Deployment configuration with the target Cluster, CPU, memory, GPU, and engine settings" align="center" width="90%" mb="20px" >}}

In **Advanced Configuration**, leave **Enable advanced YAML configuration** disabled to use the generated manifest. For custom YAML edits before creation, follow [Customizing Deployments]({{% relref "platform_services/onellm/management/customizing_model_deployments.md" %}}):

{{< image path="/images/onellm/light/create_deployment_advanced.png"
          pathDark="/images/onellm/dark/create_deployment_advanced.png"
alt="Advanced Configuration step with the YAML editor disabled" align="center" width="90%" mb="20px" >}}

Click **Finish** to start deployment. You will be redirected to the **Deployment Logs** view, where you can follow the creation process. Wait until the deployment reaches `RUNNING`:

{{< image path="/images/onellm/light/create_deployment_logs.png"
          pathDark="/images/onellm/dark/create_deployment_logs.png"
alt="Deployment creation progress and lifecycle logs" align="center" width="90%" mb="20px" >}}
{{% /tab %}}

{{% tab header="CLI"%}}

Find the registered Model ID with `onellm list models` and the target Cluster ID with `oneks list clusters`. Then use `onellm create deployment` and complete the interactive form as shown below. This example uses Model ID `47` and Cluster ID `23`; replace them with the IDs from your environment:

```shell
onellm create deployment
> Deployment name: model-deployment-example
> Description (optional): Model deployment example for testing
> Select a Model:
    0: qwen3-0-6b (ID: 47)
    Select an option by number: 0
> Select an engine:
    0: vllm
    Select an option by number: 0
> Select an orchestrator:
    0: kserve
    Select an option by number: 0

DEPLOYMENT LOCATION
> Select a K8s Cluster:
    0: onellm-cluster (ID: 23)
    Select an option by number: 0

DEPLOYMENT CAPACITY
There are some parameters that require user input.
  * (cpu) CPU [type: number]
    Enter a number: 2
  * (memory) Memory (Kubernetes quantity, e.g. 16Gi) [type: string]
    8Gi
  * (gpu) GPUs (non-negative integer) [type: number]
    Enter a number: 1

ENGINE
There are some parameters that require user input.
  * (gpu_memory_utilization) Fraction of GPU memory to be used for the model executor, between 0 and 1. [type: number]
    Enter a number (0 to 1):

ADVANCED CONFIGURATION
OneLLM generates the Kubernetes manifest from the settings above.
Edit the generated YAML for advanced or custom configuration? [y/N] n
ID: 48
```

Press Enter to leave the optional GPU memory utilization setting empty. Answer `n` to use the generated YAML. For custom edits, see [Customizing Deployments]({{% relref "platform_services/onellm/management/customizing_model_deployments.md" %}}).

The returned ID, `48` in this example, identifies the new Model Deployment. Add `--wait` to follow lifecycle logs after creation, or inspect its state with `onellm show deployment 48`.

Alternatively, use `--file deployment.json` to provide a JSON document using the request fields described in the [OneLLM REST API Reference]({{% relref "platform_services/onellm/references/onellm_api.md" %}}).
{{% /tab %}}

{{% tab header="API"%}}

Use the following request to create a Model Deployment on a prepared OneKS Cluster. In this example, `47` is the registered Model ID and `23` is the Cluster ID. The main workload requests **2** CPUs, **8Gi** of memory, and **1** GPU:

```shell
curl -u "$(cat /var/lib/one/.one/one_auth)" \
  -X POST \
  http://127.0.0.1:10780/api/v1/model-deployments \
  -H "Content-Type: application/json" \
  -d '{
    "name": "model-deployment-example",
    "description": "Model deployment example for testing",
    "model_id": 47,
    "cluster_id": 23,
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
          "cpu": 2,
          "memory": "8Gi",
          "gpu": 1
        }
      }
    }
  }'
```

Creation returns `201 Created` with the new deployment ID and starts an asynchronous operation. Use that ID to inspect the deployment and wait for `RUNNING` before accessing its inference URL.

Omit `manifest` to use the generated Kubernetes YAML. For custom manifests, see [Customizing Deployments]({{% relref "platform_services/onellm/management/customizing_model_deployments.md" %}}). For further details about the API, see the [OneLLM REST API Reference]({{% relref "platform_services/onellm/references/onellm_api.md" %}}).
{{% /tab %}}

{{< /tabpane >}}

## Accessing a Model Deployment

Wait for the Model Deployment to reach `RUNNING` before using its inference URL. The URL comes from the Cluster monitor and serves model traffic. Clients need network access to that address.

The generated runtime serves the Model as `onellm-<DEPLOYMENT_ID>`. For example, deployment `48` uses the serving name `onellm-48`, independently of its display name.

{{< tabpane text=true right=false >}}
{{% tab header="**Interfaces**:" disabled=true /%}}

{{% tab header="Sunstone"%}}
From **OneLLM -> Deployments**, open the running deployment. In the **Info** tab, locate **Endpoint** in the **Information** panel. Copy this URL for use in your inference client:

{{< image path="/images/onellm/light/deployment_info.png"
          pathDark="/images/onellm/dark/deployment_info.png"
alt="Running Model Deployment Info tab with the inference Endpoint, permissions, and resource configuration" align="center" width="90%" mb="20px" >}}
{{% /tab %}}

{{% tab header="CLI"%}}

Find the deployment ID with `onellm list deployments`, then use `onellm show deployment` to inspect its state and URL. This example uses deployment ID `48`:

```shell
onellm show deployment 48
ONELLM DEPLOYMENT 48 INFORMATION
ID                  : 48
NAME                : model-deployment-example
DESCRIPTION         : Model deployment example for testing
USER                : oneadmin
GROUP               : oneadmin
STATE               : RUNNING
MODEL ID            : 47
K8S CLUSTER ID      : 23
URL                 : https://onellm-48.example.test
...
```

{{% /tab %}}

{{% tab header="API"%}}

Use the following request to retrieve the deployment. This example uses deployment ID `48`:

```shell
curl -u "$(cat /var/lib/one/.one/one_auth)" \
  http://127.0.0.1:10780/api/v1/model-deployments/48
```

Read `state` and `url` from `DOCUMENT.TEMPLATE.MODEL_DEPLOYMENT_BODY`. For example, use `jq` to display those fields:

```shell
curl -u "$(cat /var/lib/one/.one/one_auth)" \
  http://127.0.0.1:10780/api/v1/model-deployments/48 \
  | jq '.DOCUMENT.TEMPLATE.MODEL_DEPLOYMENT_BODY | {state, url}'
```

Use the returned `url` when `state` is `RUNNING`. For further details about the API, see the [OneLLM REST API Reference]({{% relref "platform_services/onellm/references/onellm_api.md" %}}).
{{% /tab %}}

{{< /tabpane >}}

## Updating a Model Deployment

You can update a Model Deployment's name and description. The Model, Cluster, orchestrator, engine, resource settings, and saved manifest are immutable through this operation. Create another deployment to change its serving configuration.

{{< tabpane text=true right=false >}}
{{% tab header="**Interfaces**:" disabled=true /%}}

{{% tab header="Sunstone"%}}
From **OneLLM -> Deployments**, open the deployment and click **Update** in its action bar:

{{< image path="/images/onellm/light/update_deployment_action.png"
          pathDark="/images/onellm/dark/update_deployment_action.png"
alt="Update action in the Model Deployment details view" align="center" width="90%" mb="20px" >}}

In the **Update** dialog, edit the **Name** and optional **Description**, then click **Continue** to save the changes:

{{< image path="/images/onellm/light/update_deployment_form.png"
          pathDark="/images/onellm/dark/update_deployment_form.png"
alt="Update Model Deployment dialog with Name and Description fields" align="center" width="90%" mb="20px" >}}
{{% /tab %}}

{{% tab header="CLI"%}}

Find the deployment ID with `onellm list deployments`. Then use `onellm update deployment` to open its metadata in the editor. This example uses deployment ID `48`:

```shell
onellm update deployment 48
```

Edit the `name` or `description` fields, then save and close the editor to apply the changes. Alternatively, use `--file metadata.json` to provide a JSON document containing the fields to update.
{{% /tab %}}

{{% tab header="API"%}}

Use the following request to update the deployment's description. This example uses deployment ID `48`:

```shell
curl -u "$(cat /var/lib/one/.one/one_auth)" \
  -X PATCH \
  http://127.0.0.1:10780/api/v1/model-deployments/48 \
  -H "Content-Type: application/json" \
  -d '{
    "description": "Shared inference deployment"
  }'
```

The request can update `name` and `description`. For further details about the API, see the [OneLLM REST API Reference]({{% relref "platform_services/onellm/references/onellm_api.md" %}}).
{{% /tab %}}

{{< /tabpane >}}

## Sharing a Model Deployment

Grant **Use** permission to users or groups that need to view the Model Deployment and its endpoint. Models, Model Deployments, and Clusters have independent owners and permissions; sharing a deployment does not change access to its Model or Cluster.

For the underlying OpenNebula ownership and permission model, see [Managing Permissions and ACL Rules]({{% relref "product/cloud_system_administration/multitenancy/chmod.md" %}}).

{{< tabpane text=true right=false >}}
{{% tab header="**Interfaces**:" disabled=true /%}}

{{% tab header="Sunstone"%}}
From **OneLLM -> Deployments**, open the deployment and locate the **Permissions** panel in the **Info** tab. Enable **Use** for **Group** to let members of the deployment's group view it:

{{< image path="/images/onellm/light/share_deployment_permissions.png"
          pathDark="/images/onellm/dark/share_deployment_permissions.png"
alt="Model Deployment Permissions panel with the Group Use permission control" align="center" width="90%" mb="20px" >}}

To share it with a different group, use the edit icon next to **Group** in the **Ownership** panel. The same panel allows you to change the deployment's owner when needed.
{{% /tab %}}

{{% tab header="CLI"%}}

Find the deployment ID with `onellm list deployments` and the target group ID with `onegroup list`. This example uses deployment ID `48` and group ID `100`; replace these IDs with those from your environment.

First, assign deployment `48` to group `100`:

```shell
onellm chgrp deployment 48 100
```

Then set its permissions to `640`. The digits apply to the **owner**, **group**, and **other users**, in that order:

* **6**: The owner has **Use** (`4`) and **Manage** (`2`) permissions.
* **4**: Members of the deployment's group have **Use** permission.
* **0**: Other users have no permissions on the deployment.

```shell
onellm chmod deployment 48 640
```

To transfer ownership, find the new owner's user ID with `oneuser list`, then use `onellm chown deployment`. In this example, `48` is the deployment ID and `10` is the new owner's user ID:

```shell
onellm chown deployment 48 10
```
{{% /tab %}}

{{% tab header="API"%}}

Use the following request to change the deployment's group. This example shares deployment `48` with group `100`:

```shell
curl -u "$(cat /var/lib/one/.one/one_auth)" \
  -X POST \
  http://127.0.0.1:10780/api/v1/model-deployments/48/chgrp \
  -H "Content-Type: application/json" \
  -d '{
    "group_id": 100
  }'
```

Grant **Use** to the group while retaining **Use** and **Manage** for the owner:

```shell
curl -u "$(cat /var/lib/one/.one/one_auth)" \
  -X POST \
  http://127.0.0.1:10780/api/v1/model-deployments/48/chmod \
  -H "Content-Type: application/json" \
  -d '{
    "octet": "640"
  }'
```

To transfer ownership to another user, provide the new owner's user ID. In this example, `10` is the new owner's user ID:

```shell
curl -u "$(cat /var/lib/one/.one/one_auth)" \
  -X POST \
  http://127.0.0.1:10780/api/v1/model-deployments/48/chown \
  -H "Content-Type: application/json" \
  -d '{
    "owner_id": 10
  }'
```

For further details about the API, see the [OneLLM REST API Reference]({{% relref "platform_services/onellm/references/onellm_api.md" %}}).
{{% /tab %}}

{{< /tabpane >}}

## Recovering a Model Deployment

OneLLM includes recovery actions for selected Model Deployment failure states. Recovery retries the failed deployment or deletion operation where possible. The following actions are available:

| **Action**           | **Effect** |
| ---                  | --- |
| Retry                | Retry the failed state. |
| Success              | Resolve the current lifecycle step as successful. |
| Failure              | Resolve the current lifecycle step as failed. |
| Delete from database | Abandon the operation and remove the OpenNebula Model Deployment record from OpenNebula Database, leaving Kubernetes resources untouched. |

{{< alert title="Warning" type="warning" >}}
Use success or failure only after checking the actual operation result. Database-only deletion leaves serving resources running or partially deleted and removes OneLLM's record for managing them. Arrange manual cleanup before using `delete-db`.
{{< /alert >}}

{{< tabpane text=true right=false >}}
{{% tab header="**Interfaces**:" disabled=true /%}}

{{% tab header="Sunstone"%}}
From **OneLLM -> Deployments**, open the deployment and click **Recover** in its action bar:

{{< image path="/images/onellm/light/recover_deployment_action.png"
          pathDark="/images/onellm/dark/recover_deployment_action.png"
alt="Recover action in the Model Deployment details view" align="center" width="90%" mb="20px" >}}

In the **Recover** dialog, select the appropriate **Operation**, then click **Recover**. This example selects **Retry**:

{{< image path="/images/onellm/light/recover_deployment_form.png"
          pathDark="/images/onellm/dark/recover_deployment_form.png"
alt="Recover Model Deployment dialog with the Retry operation selected" align="center" width="90%" mb="20px" >}}
{{% /tab %}}

{{% tab header="CLI"%}}

Find the failed deployment ID with `onellm list deployments`. Then use `onellm recover deployment --retry` to retry its current operation. This example uses deployment ID `48`:

```shell
onellm recover deployment 48 --retry
```

Inspect the deployment with `onellm show deployment 48` to follow its state. The other recovery options are `--success`, `--failure`, and `--delete-db`; choose one action using the table above.
{{% /tab %}}

{{% tab header="API"%}}

Use the following request to retry a failed deployment or deletion operation. This example uses deployment ID `48`:

```shell
curl -u "$(cat /var/lib/one/.one/one_auth)" \
  -X POST \
  http://127.0.0.1:10780/api/v1/model-deployments/48/recover \
  -H "Content-Type: application/json" \
  -d '{
    "action": "retry"
  }'
```

An accepted recovery returns `202 Accepted` without a response body. Retrieve the deployment with `GET /model-deployments/48` to follow its state. The other `action` values are `success`, `failure`, and `delete-db`; see the table above for their effects.

For further details about the API, see the [OneLLM REST API Reference]({{% relref "platform_services/onellm/references/onellm_api.md" %}}).
{{% /tab %}}

{{< /tabpane >}}

## Deleting a Model Deployment

Deletion removes the deployment's serving resources and waits for monitor confirmation before removing its record.

Deletion preserves the registered Model, OneLLM Ready application, worker groups, and Kubernetes Cluster. With the KServe orchestrator, the shared model cache and its credentials also remain available for other deployments. See [Shared Model Caches]({{% relref "platform_services/onellm/references/deployment_orchestrators.md#shared-model-caches" %}}) for cache lifetime and credential handling.

Before removing the Cluster, delete all Model Deployments that reference it, including deployments owned by other users. OneKS prevents Cluster deletion while any Model Deployments remain.

{{< tabpane text=true right=false >}}
{{% tab header="**Interfaces**:" disabled=true /%}}

{{% tab header="Sunstone"%}}
From **OneLLM -> Deployments**, open the deployment and click **Delete** in its action bar:

{{< image path="/images/onellm/light/delete_deployment_action.png"
          pathDark="/images/onellm/dark/delete_deployment_action.png"
alt="Delete action in the Model Deployment details view" align="center" width="90%" mb="20px" >}}

Review the deployment listed in the confirmation dialog, then click **Delete** to start cleaning up its serving resources:

{{< image path="/images/onellm/light/delete_deployment_confirmation.png"
          pathDark="/images/onellm/dark/delete_deployment_confirmation.png"
alt="Delete confirmation dialog listing the selected Model Deployment" align="center" width="90%" mb="20px" >}}

After cleanup completes, the deployment no longer appears in **OneLLM -> Deployments**.
{{% /tab %}}

{{% tab header="CLI"%}}

Find the deployment ID with `onellm list deployments`. Then use `onellm delete deployment` to remove its serving workload. This example uses deployment ID `48`:

```shell
onellm delete deployment 48
```

Cleanup continues asynchronously. Use `onellm list deployments` to follow the state; after cleanup completes, the deployment no longer appears in the list. If it reaches `DELETING_FAILURE`, inspect the error with `onellm show deployment 48` before retrying cleanup.
{{% /tab %}}

{{% tab header="API"%}}

Use the following request to delete the deployment. This example uses deployment ID `48`:

```shell
curl -u "$(cat /var/lib/one/.one/one_auth)" \
  -X DELETE \
  http://127.0.0.1:10780/api/v1/model-deployments/48
```

An accepted deletion returns `202 Accepted` without a response body. Cleanup continues asynchronously; the deployment disappears from `GET /model-deployments` after cleanup completes.

For further details about the API, see the [OneLLM REST API Reference]({{% relref "platform_services/onellm/references/onellm_api.md" %}}).
{{% /tab %}}

{{< /tabpane >}}
