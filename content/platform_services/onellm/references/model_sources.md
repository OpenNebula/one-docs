---
title: "Model Sources"
linkTitle: "Model Sources"
date: "2026-12-04"
description:
type: docs
weight: 3
---

A Model source identifies where OneLLM retrieves the model files. Select the source when [registering a Model]({{% relref "platform_services/onellm/management/models_management.md#register-a-model" %}}) and provide the settings for that source.

| **Source** | **Identifier** | **Purpose** |
| --- | --- | --- |
| [Hugging Face](#hugging-face) | `huggingface` | Register a model repository from Hugging Face Hub. |

## Hugging Face

The Hugging Face source registers a repository and resolves its revision and file size. The model files are downloaded to the Cluster when needed for inference.

### Requirements

The Front-end needs access to Hugging Face to resolve the repository metadata. Cluster workers need access to download the model files during deployment.

Public repositories can be used without an access token. For private or gated repositories, supply a token with access to the selected repository and complete any required access approval before registration.

### Parameters

| **Parameter** | **Type** | **Required** | **Example** | **Description** |
| --- | --- | --- | --- | --- |
| Model Repository | String | Yes | `Qwen/Qwen3-0.6B` | Repository identifier in `owner/model` format. |
| Repository Revision | String | Yes | `main` | Branch, tag, or commit hash. Sunstone and the interactive CLI offer `main` as the default. Specify it explicitly in file or API input. |
| Access Token | String | When needed | `hf_...` | Token with access to the selected private or gated repository. Leave empty for public repositories that do not require authentication. |

At registration, OneLLM resolves the requested revision to a specific commit. Later changes to the source branch do not change the registered Model. Register another Model to use a different revision.
