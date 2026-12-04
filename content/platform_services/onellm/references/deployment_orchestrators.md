---
title: "Deployment Orchestrators"
linkTitle: "Deployment Orchestrators"
date: "2026-12-04"
description:
type: docs
weight: 4
---

A deployment orchestrator manages the serving resources on the target Cluster. Select the orchestrator when [creating a Model Deployment]({{% relref "platform_services/onellm/management/model_deployment_lifecycle_management.md#create-a-model-deployment" %}}), together with an [inference engine]({{% relref "platform_services/onellm/references/deployment_engines.md" %}}).

| **Orchestrator** | **Identifier** | **Purpose** |
| --- | --- | --- |
| [KServe](#kserve) | `kserve` | Manage Kubernetes serving workloads using the OneLLM Ready platform. |

## KServe

The KServe orchestrator creates the Kubernetes serving resources for each Model Deployment and connects them to the shared model cache and inference gateway. The selected engine supplies the runtime that loads the Model and handles requests.

### Requirements

Prepare the target Cluster as described in [Basic Configuration]({{% relref "platform_services/onellm/getting_started/basic_configuration.md" %}}).

### Parameters

KServe currently supports no orchestrator-specific parameters.
