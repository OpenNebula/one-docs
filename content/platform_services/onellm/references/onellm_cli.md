---
title: "OneLLM CLI Reference"
cardTitle: "CLI Reference"
linkTitle: "CLI"
date: "2026-12-03"
description:
type: docs
weight: 6
---

The OneLLM CLI is provided by the `onellm` binary. It uses the same service connection and OpenNebula credentials as the OneKS CLI.

<!--more-->

General form:

```shell
onellm <command> <resource> [<args>] [<options>]
```

Product-facing resources are:

* `model`: Registered Model resource.
* `deployment`: Model Deployment resource running a registered Model on a OneKS Cluster.

The CLI also accepts plural forms:

* `models`: Alias for Model resources.
* `deployments`: Alias for Model Deployment resources.

Run `onellm help` for available commands and `onellm <command> --help` for command options. For service access and authentication, see the [OneLLM API reference]({{% relref "platform_services/onellm/references/onellm_api.md#api-authentication" %}}).

## Common commands

* `onellm list models`: List registered Models.
* `onellm list deployments`: List Model Deployments.
* `onellm show model <MODEL_ID>`: Show detailed Model information.
* `onellm show deployment <DEPLOYMENT_ID>`: Show detailed Model Deployment information.
* `onellm show deployment <DEPLOYMENT_ID> --manifest`: Show the saved Kubernetes manifest.
* `onellm create model`: Register a Model.
* `onellm create deployment`: Create a Model Deployment.
* `onellm update model <MODEL_ID>`: Update Model metadata.
* `onellm update deployment <DEPLOYMENT_ID>`: Update Model Deployment metadata.
* `onellm recover deployment <DEPLOYMENT_ID>`: Retry a failed deployment or deletion operation.
* `onellm delete model <MODEL_ID>`: Delete a Model registration.
* `onellm delete deployment <DEPLOYMENT_ID>`: Delete a Model Deployment.
* `onellm logs deployment <DEPLOYMENT_ID>`: Show Model Deployment lifecycle logs.
* `onellm chgrp model <MODEL_ID> <GROUP_ID>`: Change Model group ownership.
* `onellm chown model <MODEL_ID> <USER_ID>`: Change Model owner.
* `onellm chmod model <MODEL_ID> <octet>`: Change Model permissions.
* `onellm chgrp deployment <DEPLOYMENT_ID> <GROUP_ID>`: Change Model Deployment group ownership.
* `onellm chown deployment <DEPLOYMENT_ID> <USER_ID>`: Change Model Deployment owner.
* `onellm chmod deployment <DEPLOYMENT_ID> <octet>`: Change Model Deployment permissions.

## Common Examples

Register a Model and create a deployment interactively:

```shell
onellm create model
onellm create deployment --wait
```

Alternatively, pass a JSON document through `--file` using the request fields described in the [OneLLM REST API Reference]({{% relref "platform_services/onellm/references/onellm_api.md" %}}). See [Models Management]({{% relref "platform_services/onellm/management/models_management.md" %}}) and [Create a Model Deployment]({{% relref "platform_services/onellm/management/model_deployments_management.md#create-a-model-deployment" %}}) for the interactive forms.

List and inspect resources:

```shell
onellm list models
onellm show model 12
onellm list deployments
onellm show deployment 42
```

Prepare a deployment document by completing the interactive form without creating a deployment:

```shell
onellm create deployment --dry --output prepared-deployment.yaml
```

See [Customizing Deployments]({{% relref "platform_services/onellm/management/customizing_model_deployments.md" %}}) for editing and submitting the generated YAML. `--output` requires `--dry`, and `--dry` cannot be combined with `--wait`. Alternatively, pass the structured settings as JSON through `--file`, following the request fields in the [OneLLM REST API Reference]({{% relref "platform_services/onellm/references/onellm_api.md" %}}), and supply the Kubernetes YAML through `--manifest`.

Export the saved manifest:

```shell
onellm show deployment 42 --manifest > manifest.yaml
```

Inspect logs:

```shell
onellm logs deployment 42
onellm logs deployment 42 --all --follow
```

Update resource metadata:

```shell
onellm update model 12
onellm update deployment 42
onellm update model 12 --file model-metadata.yaml
onellm update deployment 42 --file deployment-metadata.yaml
```

Without a file, `update` opens the permitted metadata fields in the default editor. Serving configuration is set at deployment creation.

Recover a Model Deployment:

```shell
onellm recover deployment 42
onellm recover deployment 42 --retry
```

Retry is the default recovery action. The CLI also supports `--success`, `--failure`, and `--delete-db`; choose one action. Database-only deletion leaves Kubernetes resources untouched. See [Recovering a Model Deployment]({{% relref "platform_services/onellm/management/model_deployments_management.md#recovering-a-model-deployment" %}}) for the action semantics.

Delete a Model Deployment, then remove its Model registration when no longer needed:

```shell
onellm delete deployment 42
onellm delete model 12
```

Wait for deployment cleanup to complete before removing its Model registration or Cluster. See [Deleting a Model Deployment]({{% relref "platform_services/onellm/management/model_deployments_management.md#deleting-a-model-deployment" %}}).

Administrative resource operations:

```shell
onellm chgrp model 12 100
onellm chown model 12 10
onellm chmod model 12 640
onellm chgrp deployment 42 100
onellm chown deployment 42 10
onellm chmod deployment 42 640
```
