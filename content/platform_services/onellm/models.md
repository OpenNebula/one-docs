---
title: "Models"
linkTitle: "Models"
date: "2026-12-01"
description: "Register a model source, inspect resolved metadata, and manage model records."
type: docs
weight: 3
---

Register a Model to make a source reference available for deployment. A Model record contains its name, source details, resolved revision and size, optional publisher and description, and registration time.

## Register a Model

In Sunstone, follow these steps:

1. Open **OneLLM -> Models** and start **Create Model**.
2. Enter a name. Use up to 63 lowercase letters, digits, or hyphens, beginning and ending with a letter or digit.
3. Optionally enter a publisher and description. These describe the registered Model; they do not change its source.
4. Select a source and complete its source-specific fields, as described under [Model Sources](#model-sources).
5. Submit the form.

OneLLM contacts the source to resolve the requested revision and size before creating the record. If the repository or revision cannot be accessed, registration fails. Successful registration creates a Model ID; it does not download the model files or create a serving workload.

To register interactively from the CLI, run:

```shell
onellm create model
```

Select the source when prompted and enter its required values. To supply the same configuration in a file, use `onellm create model --file model.yaml`. The source's reference fields and credentials belong inside the `source` object.

## View and Manage Models

Open a Model in **OneLLM -> Models** to inspect its source, resolved revision, size, publisher, and registration details. The view also exposes ownership and permissions.

To list Models and inspect one from the CLI, replace `<MODEL_ID>` with its numeric ID:

```shell
onellm list models
onellm show model <MODEL_ID>
```

You can update the name, description, and publisher. The source reference, revision, and credentials cannot be changed through a metadata update. Register another Model to use different source settings. Updating a Model's descriptive metadata does not change an existing deployment's serving configuration.

To edit permitted metadata with the CLI's editor, run:

```shell
onellm update model <MODEL_ID>
```

Use the ownership and permissions controls to share a Model with the intended users or groups. The CLI provides `chmod`, `chown`, and `chgrp` operations for `model` resources.

Delete Model Deployments that still need the Model before removing its registration: deployment and retry operations retrieve the registered source. To remove the Model record, select **Delete** in Sunstone or run:

```shell
onellm delete model <MODEL_ID>
```

Deleting the registration does not delete a Kubernetes serving workload or clear its cached files.

## Model Sources

A source defines where OneLLM resolves and retrieves a model. Select the source during registration; the registration and management workflow above remains the same. OpenNebula 7.6 provides the following source.

### Hugging Face

The Hugging Face source (`huggingface`) registers a model repository from Hugging Face Hub.

| **Field** | **Value** |
| --- | --- |
| Reference (`reference`) | Repository identifier in `owner/model` format, such as `Qwen/Qwen3-8B`. |
| Revision (`revision`) | Branch, tag, or commit hash. The interactive forms default to `main`. Supply the revision explicitly in file or API input. |
| Token | Optional for public repositories; required when the repository needs authentication. In file or API input, use `source.credentials.token`. |

For example, the following `model.yaml` registers a public repository without credentials:

```yaml
name: qwen3-8b
source:
  type: huggingface
  reference: Qwen/Qwen3-8B
  revision: main
```

To register it, run:

```shell
onellm create model --file model.yaml
```

At registration, OneLLM queries Hugging Face metadata, resolves the requested revision to a commit SHA, and calculates the repository size from its file metadata. The Model records that resolved SHA. A later change to the repository's `main` branch does not automatically change the registered Model.

For a private or gated repository, supply a Hugging Face token that grants access to the selected repository. Complete any access approval required by that repository before registration. OneLLM uses the token for metadata resolution and supplies it to the model downloader during deployment. Ordinary Model output masks source credentials.

When a deployment starts, KServe's model caching resources retrieve the files from the registered repository revision. OneLLM generates the internal artifact URI in the form `hf://owner/model:commit`; you enter the repository identifier and revision in the source fields rather than importing a datastore image.

Deployments on the same Cluster can reuse a cache for the same resolved model URI. See [Shared Model Caches]({{% relref "platform_services/onellm/advanced_configuration.md#shared-model-caches" %}}) for cache lifetime and credential restrictions.
