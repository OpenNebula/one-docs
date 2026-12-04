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

{{< tabpane text=true right=false >}}
{{% tab header="**Interfaces**:" disabled=true /%}}

{{% tab header="Sunstone"%}}
In Sunstone, follow these steps:

1. Open **OneLLM -> Models** and start **Create Model**.
2. Enter a name. Use up to 63 lowercase letters, digits, or hyphens, beginning and ending with a letter or digit.
3. Optionally enter a publisher and description. These describe the registered Model; they do not change its source.
4. Select a source and complete its source-specific fields, as described under [Model Sources](#model-sources).
5. Submit the form.

> **Sunstone screenshot placeholder:** Create Model wizard: General step with name, publisher, and description.

> **Sunstone screenshot placeholder:** Create Model wizard: Hugging Face source fields, with the access token hidden.
{{% /tab %}}

{{% tab header="CLI"%}}
Choose the model repository and revision you want to register. Then use `onellm create model` and complete the interactive form as shown below. This example registers `HuggingFaceTB/SmolLM2-135M-Instruct`.

```shell
onellm create model
> Model name: smollm2-135m-instruct
> Publisher (optional): Hugging Face
> Description (optional): Small model for inference testing
> Select a source:
    0: huggingface
    Select an option by number: 0

HUGGINGFACE CONFIGURATION
There are some parameters that require user input.
  * (reference) Hugging Face model repository identifier in `owner/model` format (e.g., `Qwen/Qwen3-8B`). It can be copied from the model's Hugging Face page. [type: string]
    HuggingFaceTB/SmolLM2-135M-Instruct
  * (revision) Repository branch, tag, or commit hash to use. [type: string]
    Press enter for default (main).
  * (token) Hugging Face access token required for private or gated models. [type: string]

ID: 12
```

Alternatively, use `--file model.json` to provide a JSON document using the request fields described in the [OneKS REST API Reference]({{% relref "platform_services/oneks/references/oneks_api.md" %}}).
{{% /tab %}}

{{% tab header="API"%}}
Use the following request to register a Model from Hugging Face:

```shell
curl -u "$(cat /var/lib/one/.one/one_auth)" \
  -X POST \
  http://127.0.0.1:10780/api/v1/models \
  -H "Content-Type: application/json" \
  -d '{
    "name": "smollm2-135m-instruct",
    "source": {
      "type": "huggingface",
      "reference": "HuggingFaceTB/SmolLM2-135M-Instruct",
      "revision": "main"
    }
  }'
```

For further details about the API, see the [OneKS REST API Reference]({{% relref "platform_services/oneks/references/oneks_api.md" %}}).
{{% /tab %}}

{{< /tabpane >}}

OneLLM contacts the source to resolve the requested revision and size before creating the record. If the repository or revision cannot be accessed, registration fails. Successful registration creates a Model ID; it does not download the model files or create a serving workload.

## View and Manage Models

You can update the name, description, and publisher. The source reference, revision, and credentials cannot be changed through a metadata update. Register another Model to use different source settings. Updating a Model's descriptive metadata does not change an existing deployment's serving configuration.

{{< tabpane text=true right=false >}}
{{% tab header="**Interfaces**:" disabled=true /%}}

{{% tab header="Sunstone"%}}
Open a Model in **OneLLM -> Models** to inspect its source, resolved revision, size, publisher, and registration details. The view also exposes ownership and permissions.

Use the metadata, ownership, and permissions controls to update or share the Model. Select **Delete** to remove its registration.

> **Sunstone screenshot placeholder:** Model details showing source, resolved revision, size, ownership, permissions, and management actions.
{{% /tab %}}

{{% tab header="CLI"%}}
Find the Model ID with `onellm list models`, then use it to inspect or manage the registration. This example uses Model ID `12`.

```shell
onellm list models
 ID OWNER    GROUP    NAME                 REPOSITORY                              SOURCE      SIZE REGTIME
 12 oneadmin oneadmin smollm2-135m-instruct HuggingFaceTB/SmolLM2-135M-Instruct huggingface 1.0G 12/03 10:00:00
```

Inspect the Model:

```shell
onellm show model 12
ONELLM MODEL 12 INFORMATION
ID                  : 12
NAME                : smollm2-135m-instruct
DESCRIPTION         : Small model for inference testing
USER                : oneadmin
GROUP               : oneadmin
PUBLISHER           : Hugging Face
REGISTRATION TIME   : 12/03 10:00:00
...
```

Use `onellm update model` to open the metadata editor. Save and close it to apply the changes:

```shell
onellm update model 12
```

Change ownership or permissions as needed:

```shell
onellm chmod model 12 640
onellm chown model 12 10
onellm chgrp model 12 100
```

To remove the registration after its deployments have been cleaned up:

```shell
onellm delete model 12
```

Alternatively, use `--file metadata.json` with `onellm update model` to provide a JSON document using the request fields described in the [OneKS REST API Reference]({{% relref "platform_services/oneks/references/oneks_api.md" %}}).
{{% /tab %}}

{{% tab header="API"%}}
Use the following requests to inspect and manage a registered Model. The examples below use Model ID `12`:

List Models and inspect Model `12`:

```shell
curl -u "$(cat /var/lib/one/.one/one_auth)" \
  http://127.0.0.1:10780/api/v1/models
```

```shell
curl -u "$(cat /var/lib/one/.one/one_auth)" \
  http://127.0.0.1:10780/api/v1/models/12
```

Update its descriptive metadata:

```shell
curl -u "$(cat /var/lib/one/.one/one_auth)" \
  -X PATCH \
  http://127.0.0.1:10780/api/v1/models/12 \
  -H "Content-Type: application/json" \
  -d '{
    "description": "Shared example model"
  }'
```

Change permissions, owner, or group as needed:

```shell
curl -u "$(cat /var/lib/one/.one/one_auth)" \
  -X POST \
  http://127.0.0.1:10780/api/v1/models/12/chmod \
  -H "Content-Type: application/json" \
  -d '{
    "octet": "640"
  }'
```

```shell
curl -u "$(cat /var/lib/one/.one/one_auth)" \
  -X POST \
  http://127.0.0.1:10780/api/v1/models/12/chown \
  -H "Content-Type: application/json" \
  -d '{
    "owner_id": 10
  }'
```

```shell
curl -u "$(cat /var/lib/one/.one/one_auth)" \
  -X POST \
  http://127.0.0.1:10780/api/v1/models/12/chgrp \
  -H "Content-Type: application/json" \
  -d '{
    "group_id": 100
  }'
```

To remove the registration after its deployments have been cleaned up:

```shell
curl -u "$(cat /var/lib/one/.one/one_auth)" \
  -X DELETE \
  http://127.0.0.1:10780/api/v1/models/12
```

For further details about the API, see the [OneKS REST API Reference]({{% relref "platform_services/oneks/references/oneks_api.md" %}}).
{{% /tab %}}

{{< /tabpane >}}

Delete Model Deployments that still need the Model before removing its registration: deployment and retry operations retrieve the registered source. Deleting the registration does not delete a Kubernetes serving workload or clear its cached files.

## Model Sources

A source defines where OneLLM resolves and retrieves a model. Select the source during registration; the registration and management workflow above remains the same. OneLLM provides the following source.

### Hugging Face

The Hugging Face source (`huggingface`) registers a model repository from Hugging Face Hub.

| **Field** | **Value** |
| --- | --- |
| Reference (`reference`) | Repository identifier in `owner/model` format, such as `HuggingFaceTB/SmolLM2-135M-Instruct`. |
| Revision (`revision`) | Branch, tag, or commit hash. The interactive forms default to `main`. Supply the revision explicitly in file or API input. |
| Token | Optional for public repositories; required when the repository needs authentication. In file or API input, use `source.credentials.token`. |

At registration, OneLLM queries Hugging Face metadata, resolves the requested revision to a commit SHA, and calculates the repository size from its file metadata. The Model records that resolved SHA. A later change to the repository's `main` branch does not automatically change the registered Model.

For a private or gated repository, supply a Hugging Face token that grants access to the selected repository. Complete any access approval required by that repository before registration. OneLLM uses the token for metadata resolution and supplies it to the model downloader during deployment. Ordinary Model output masks source credentials.

When a deployment starts, KServe's model caching resources retrieve the files from the registered repository revision. OneLLM generates the internal artifact URI in the form `hf://owner/model:commit`; you enter the repository identifier and revision in the source fields rather than importing a datastore image.

Deployments on the same Cluster can reuse a cache for the same resolved model URI. See [Shared Model Caches]({{% relref "platform_services/onellm/references/customizing_model_deployments.md#shared-model-caches" %}}) for cache lifetime and credential restrictions.

## Revisions and Credentials

Register another Model when you want to use a different repository revision or token. Updating the name, publisher, or description does not refresh the resolved source. Several Model registrations may resolve to the same repository commit and reuse its cache on a given Cluster.

Keep the registration available while its deployments may need to deploy or retry: these operations retrieve the Model's source and credentials. Removing a registration does not revoke a token at Hugging Face or remove credentials already retained by a shared cache. Coordinate token changes and cache access with the Cluster operator; see [Shared Model Caches]({{% relref "platform_services/onellm/references/customizing_model_deployments.md#shared-model-caches" %}}).

## Sharing Models

A Model and its Model Deployments have independent owners and permissions. Grant access to the Model to users who need to select it for deployment, and provide access to an eligible OneKS Cluster separately. Sharing the Model does not grant infrastructure permissions or allocate worker capacity.

Use the metadata and access operations above to manage the Model record. For the underlying OpenNebula ownership and permission model, see [Managing Permissions and ACL Rules]({{% relref "product/cloud_system_administration/multitenancy/chmod.md" %}}).
