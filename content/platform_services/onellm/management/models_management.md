---
title: "Models Management"
linkTitle: "Models Management"
date: "2026-12-01"
description:
type: docs
aliases: ["/platform_services/onellm/models/"]
weight: 1
---

Register a Model to make a source reference available for deployment. A Model record contains its name, source details, resolved revision and size, optional publisher and description, and registration time.

## Register a Model

Register the repository and revision you want to deploy using one of the supported [Model Sources]({{% relref "platform_services/onellm/references/model_sources.md" %}}). OneLLM resolves the source metadata and creates a Model registration; the model files are downloaded to the Cluster when needed for inference.

OneLLM resolves the requested revision to a specific commit when registering the Model. Later changes to the source branch do not change this registration.

{{< tabpane text=true right=false >}}
{{% tab header="**Interfaces**:" disabled=true /%}}

{{% tab header="Sunstone"%}}
From **OneLLM -> Models**, click **Create Model**:

{{< image path="/images/onellm/light/models_list.png"
          pathDark="/images/onellm/dark/models_list.png"
alt="OneLLM Models list and Create Model action" align="center" width="90%" mb="20px" >}}

The Model creation wizard guides you through the required configuration steps.

In **General**, enter a Model name and, optionally, a publisher and description. This example uses **qwen3-0-6b** as the name, **Qwen** as the publisher, and **Huggingface** as the source:

{{< image path="/images/onellm/light/create_model_general.png"
          pathDark="/images/onellm/dark/create_model_general.png"
alt="Create Model General step with the Qwen example and Hugging Face source" align="center" width="90%" mb="20px" >}}

In **Source Configuration**, enter **Qwen/Qwen3-0.6B** as the **Model Repository** and **main** as the **Repository Revision**. Leave **Access Token** empty for this public repository. Private or gated repositories require a token with access to the selected repository:

{{< image path="/images/onellm/light/create_model_source.png"
          pathDark="/images/onellm/dark/create_model_source.png"
alt="Hugging Face source configuration with repository Qwen/Qwen3-0.6B and revision main" align="center" width="90%" mb="20px" >}}

Click **Finish** to register the Model. Open the new Model to inspect its resolved revision and size.

{{< image path="/images/onellm/light/model_info.png"
          pathDark="/images/onellm/dark/model_info.png"
alt="Registered Qwen Model details with source, revision, permissions, and ownership" align="center" width="90%" mb="20px" >}}
{{% /tab %}}

{{% tab header="CLI"%}}

Choose the model repository and revision you want to register. Then use `onellm create model` and complete the interactive form as shown below. This example registers `Qwen/Qwen3-0.6B`:

```shell
onellm create model
> Model name: qwen3-0-6b
> Publisher (optional): Qwen
> Description (optional): Small language model for inference
> Select a source:
    0: huggingface
    Select an option by number: 0

HUGGINGFACE CONFIGURATION
There are some parameters that require user input.
  * (reference) Hugging Face model repository identifier in `owner/model` format (e.g., `Qwen/Qwen3-8B`). It can be copied from the model Hugging Face page. [type: string]
    Qwen/Qwen3-0.6B
  * (revision) Repository branch, tag, or commit hash to use. [type: string]
    Press enter for default (main).
  * (token) Hugging Face access token required for private or gated models. [type: string]

ID: 47
```

Leave the token empty for this public repository. Alternatively, use `--file model.json` to provide a JSON document using the request fields described in the [OneKS REST API Reference]({{% relref "platform_services/oneks/references/oneks_api.md" %}}).
{{% /tab %}}

{{% tab header="API"%}}

Use the following request to register `Qwen/Qwen3-0.6B` from Hugging Face:

```shell
curl -u "$(cat /var/lib/one/.one/one_auth)" \
  -X POST \
  http://127.0.0.1:10780/api/v1/models \
  -H "Content-Type: application/json" \
  -d '{
    "name": "qwen3-0-6b",
    "publisher": "Qwen",
    "description": "Small language model for inference testing",
    "source": {
      "type": "huggingface",
      "reference": "Qwen/Qwen3-0.6B",
      "revision": "main"
    }
  }'
```

Registration returns `201 Created` with the new Model ID. For private or gated repositories, include the access token in `source.credentials.token`.

For further details about the API, see the [OneKS REST API Reference]({{% relref "platform_services/oneks/references/oneks_api.md" %}}).
{{% /tab %}}

{{< /tabpane >}}

## Updating a Model

Update a Model's descriptive metadata to change how it appears in the list and details views. These changes do not modify its source or the serving configuration of existing Model Deployments.

{{< tabpane text=true right=false >}}
{{% tab header="**Interfaces**:" disabled=true /%}}

{{% tab header="Sunstone"%}}
From **OneLLM -> Models**, open the Model and click **Update** in its action bar:

{{< image path="/images/onellm/light/update_model_action.png"
          pathDark="/images/onellm/dark/update_model_action.png"
alt="Update action in the Model details view" align="center" width="90%" mb="20px" >}}

In the **Update** dialog, edit the **Name** and optional **Description**, then click **Continue** to save the changes:

{{< image path="/images/onellm/light/update_model_form.png"
          pathDark="/images/onellm/dark/update_model_form.png"
alt="Update Model dialog with Name and Description fields" align="center" width="90%" mb="20px" >}}
{{% /tab %}}

{{% tab header="CLI"%}}

Find the Model ID with `onellm list models`. Then use `onellm update model` to open its metadata in the editor. This example uses Model ID `47`:

```shell
onellm update model 47
```

Edit the `name`, `description`, or `publisher` fields, then save and close the editor to apply the changes. Alternatively, use `--file metadata.json` to provide a JSON document containing the fields to update.
{{% /tab %}}

{{% tab header="API"%}}

Use the following request to update the Model's description. This example uses Model ID `47`:

```shell
curl -u "$(cat /var/lib/one/.one/one_auth)" \
  -X PATCH \
  http://127.0.0.1:10780/api/v1/models/47 \
  -H "Content-Type: application/json" \
  -d '{
    "description": "Small language model for inference testing"
  }'
```

The request can update `name`, `description`, and `publisher`. For further details about the API, see the [OneKS REST API Reference]({{% relref "platform_services/oneks/references/oneks_api.md" %}}).
{{% /tab %}}

{{< /tabpane >}}

## Sharing a Model

Share a Model by granting **Use** permission to the users or groups that need to select it for deployment. A Model and its Model Deployments have independent owners and permissions. Users also need access to an eligible OneKS Cluster with available worker capacity.

For the underlying OpenNebula ownership and permission model, see [Managing Permissions and ACL Rules]({{% relref "product/cloud_system_administration/multitenancy/chmod.md" %}}).

{{< tabpane text=true right=false >}}
{{% tab header="**Interfaces**:" disabled=true /%}}

{{% tab header="Sunstone"%}}
From **OneLLM -> Models**, open the Model and locate the **Permissions** panel in the **Info** tab. Enable **Use** for **Group** to let members of the Model's group view and use it:

{{< image path="/images/onellm/light/share_model_permissions.png"
          pathDark="/images/onellm/dark/share_model_permissions.png"
alt="Model Permissions panel with the Group Use permission control" align="center" width="90%" mb="20px" >}}

To share it with a different group, use the edit icon next to **Group** in the **Ownership** panel. The same panel allows you to change the Model's owner when needed.
{{% /tab %}}

{{% tab header="CLI"%}}

Find the Model ID with `onellm list models` and the target group ID with `onegroup list`. This example uses Model ID `47` and group ID `100`; replace these IDs with those from your environment.

First, assign Model `47` to group `100`:

```shell
onellm chgrp model 47 100
```

Then set its permissions to `640`. This is a three-digit permission value, with one digit for the **owner**, **group**, and **other users**, in that order:

* **6**: The owner has **Use** (`4`) and **Manage** (`2`) permissions.
* **4**: Members of the Model's group have **Use** permission.
* **0**: Other users have no permissions on the Model.

```shell
onellm chmod model 47 640
```

To transfer ownership to another user, find the new owner's user ID with `oneuser list`, then use `onellm chown model`. In this example, `47` is the Model ID and `10` is the new owner's user ID:

```shell
onellm chown model 47 10
```
{{% /tab %}}

{{% tab header="API"%}}

Use the following request to change the Model's group. This example shares Model `47` with group `100`:

```shell
curl -u "$(cat /var/lib/one/.one/one_auth)" \
  -X POST \
  http://127.0.0.1:10780/api/v1/models/47/chgrp \
  -H "Content-Type: application/json" \
  -d '{
    "group_id": 100
  }'
```

Grant **Use** to the group while retaining **Use** and **Manage** for the owner:

```shell
curl -u "$(cat /var/lib/one/.one/one_auth)" \
  -X POST \
  http://127.0.0.1:10780/api/v1/models/47/chmod \
  -H "Content-Type: application/json" \
  -d '{
    "octet": "640"
  }'
```

To transfer ownership to another user, provide the new owner's user ID:

```shell
curl -u "$(cat /var/lib/one/.one/one_auth)" \
  -X POST \
  http://127.0.0.1:10780/api/v1/models/47/chown \
  -H "Content-Type: application/json" \
  -d '{
    "owner_id": 10
  }'
```

For further details about the API, see the [OneKS REST API Reference]({{% relref "platform_services/oneks/references/oneks_api.md" %}}).
{{% /tab %}}

{{< /tabpane >}}

## Deleting a Model

Delete Model Deployments that still need the Model before removing its registration: deployment and retry operations retrieve the registered source. Deleting a Model registration does not delete a Kubernetes serving workload or clear its cached files.

{{< tabpane text=true right=false >}}
{{% tab header="**Interfaces**:" disabled=true /%}}

{{% tab header="Sunstone"%}}
From **OneLLM -> Models**, open the Model and click **Delete** in its action bar:

{{< image path="/images/onellm/light/delete_model_action.png"
          pathDark="/images/onellm/dark/delete_model_action.png"
alt="Delete action in the Model details view" align="center" width="90%" mb="20px" >}}

Review the Model listed in the confirmation dialog, then click **Delete** to remove its registration:

{{< image path="/images/onellm/light/delete_model_confirmation.png"
          pathDark="/images/onellm/dark/delete_model_confirmation.png"
alt="Delete confirmation dialog listing the selected Model" align="center" width="90%" mb="20px" >}}
{{% /tab %}}

{{% tab header="CLI"%}}

Find the Model ID with `onellm list models`. Then use `onellm delete model` to remove its registration. This example uses Model ID `47`:

```shell
onellm delete model 47
```
{{% /tab %}}

{{% tab header="API"%}}

Use the following request to delete the Model registration. This example uses Model ID `47`:

```shell
curl -u "$(cat /var/lib/one/.one/one_auth)" \
  -X DELETE \
  http://127.0.0.1:10780/api/v1/models/47
```

Deletion returns `204 No Content`. For further details about the API, see the [OneKS REST API Reference]({{% relref "platform_services/oneks/references/oneks_api.md" %}}).
{{% /tab %}}

{{< /tabpane >}}
