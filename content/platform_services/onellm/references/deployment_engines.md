---
title: "Deployment Engines"
linkTitle: "Deployment Engines"
date: "2026-12-04"
description:
type: docs
weight: 5
---

A deployment engine loads the Model and serves inference requests. Select the engine when [creating a Model Deployment]({{% relref "platform_services/onellm/management/model_deployment_lifecycle_management.md#create-a-model-deployment" %}}), together with a [deployment orchestrator]({{% relref "platform_services/onellm/references/deployment_orchestrators.md" %}}).

| **Engine** | **Identifier** | **Purpose** |
| --- | --- | --- |
| [vLLM](#vllm) | `vllm` | Serve Models through an OpenAI-compatible inference API, using CPU or NVIDIA GPUs. |

## vLLM

The vLLM engine provides the inference runtime for the deployment. The supplied runtime uses vLLM `v0.30.0`.

### Requirements

Select a Model compatible with the supplied vLLM runtime and allocate enough worker CPU, memory, and GPU resources to load and serve it. Successful Model registration verifies the source metadata; runtime compatibility and capacity must also be considered when deploying it.

vLLM supports two execution modes:

* **CPU mode**: Set **GPU** to `0` to run inference using the vLLM CPU image.
* **GPU mode**: Set **GPU** to a positive integer to run inference using the vLLM GPU image and request that number of NVIDIA GPUs.

For GPU inference, prepare the worker VMs and Kubernetes GPU resources as described in [Basic Configuration]({{% relref "platform_services/onellm/getting_started/basic_configuration.md#add-onellm-workers" %}}).

### Parameters

| **Parameter** | **Type** | **Required** | **Example** | **Description** |
| --- | --- | --- | --- | --- |
| GPU Memory Utilization | Number | No | `0.9` | Fraction of GPU memory used by the model executor: `0.9` means 90%. Leave empty to use the runtime default. |

Set the GPU count separately in the deployment capacity. GPU memory utilization controls how the engine uses the allocated GPU memory.
