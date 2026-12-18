---
title: "Deployment Orchestrators"
linkTitle: "Deployment Orchestrators"
date: "2026-12-04"
description:
type: docs
weight: 3
---

A deployment orchestrator manages the serving resources on the target Cluster. Select the orchestrator when [creating a Model Deployment]({{% relref "platform_services/onellm/management/model_deployments_management.md#create-a-model-deployment" %}}), together with an [inference engine]({{% relref "platform_services/onellm/references/deployment_engines.md" %}}).

| **Orchestrator** | **Identifier** | **Purpose** |
| --- | --- | --- |
| [KServe](#kserve) | `kserve` | Manage Kubernetes serving workloads using the OneLLM Ready platform. |

## KServe

The KServe orchestrator creates the Kubernetes serving resources for each Model Deployment and connects them to the shared model cache and inference gateway. The selected engine supplies the runtime that loads the Model and handles requests.

### Requirements

Prepare the target Cluster as described in [Basic Configuration]({{% relref "platform_services/onellm/getting_started/basic_configuration.md" %}}).

### Parameters

KServe currently supports no orchestrator-specific parameters.

### Shared Model Caches

On a given Cluster, the KServe orchestrator identifies a shared cache by the resolved model artifact URI. Deployments using the same URI reuse that cache, including separate Model registrations that resolve to the same artifacts. A different resolved URI uses a different cache identity. Caches are separate on different Clusters.

OneLLM creates the shared cache and its credential resources if they do not exist. It does not replace existing cache credentials as part of another deployment. If supplied credentials differ from the existing cache credentials, deployment fails and asks the operator to resolve the mismatch.

The shared cache and its credentials remain after an individual deployment is deleted. Removing a Model registration also does not purge the cache. See [Deleting a Model Deployment]({{% relref "platform_services/onellm/management/model_deployments_management.md#deleting-a-model-deployment" %}}) for resource cleanup and Cluster deletion requirements.

Plan cache capacity and retained storage as an operator responsibility. Use the OneLLM Ready `localModelCacheSize` setting described in [Basic Configuration]({{% relref "platform_services/onellm/getting_started/basic_configuration.md#install-onellm-ready" %}}).
