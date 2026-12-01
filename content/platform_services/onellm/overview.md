---
title: "Overview"
linkTitle: "Overview"
date: "2026-12-01"
description: "Understand OneLLM models, deployments, and the services that run them."
type: docs
weight: 1
---

OneLLM provides model registration and inference deployment management on OpenNebula. You can register a large language model, deploy it to a prepared OneKS Kubernetes Cluster, and follow its status and lifecycle logs through Sunstone or the `onellm` CLI.

## Models and Model Deployments

A **Model** is a registered source reference with a name, optional descriptive metadata, and the information needed to retrieve the model files. Registration resolves the source metadata; it does not start an inference server or download the model files to the Cluster.

A **Model Deployment** runs a registered Model on a selected Kubernetes Cluster. Each deployment has its own identity, resource requirements, lifecycle state, and inference URL. You can create several deployments from the same Model, including deployments on different Clusters.

Model registration and deployment are separate operations. Register a Model once, then select it when creating a deployment. For source details and authentication, see [Models]({{% relref "platform_services/onellm/models.md" %}}).

## How OneLLM Runs Inference

OneLLM uses the following components:

| **Component** | **Role** |
| --- | --- |
| OneKS | Provisions and manages the Kubernetes Cluster, its worker node groups, and managed applications. |
| Kubernetes | Schedules and runs the model workloads on the prepared worker capacity. |
| Model source | Resolves the model reference and supplies the information needed to retrieve its files. |
| Orchestrator | Creates and manages the Kubernetes serving resources for a deployment. |
| Inference engine | Loads the model and serves inference requests. |

For OpenNebula 7.6, OneLLM provides **Hugging Face** as a model source, **KServe** as an orchestrator, and **vLLM** as an inference engine. KServe manages the serving resources, model cache integration, and gateway routing. vLLM runs inside the serving workload.

The **OneLLM Ready** application prepares shared services on the target Cluster. Individual model deployments use these services; creating a deployment does not create another Kubernetes Cluster or worker node group. See [Prerequisites and Setup]({{% relref "platform_services/onellm/setup.md" %}}) for the administrator's preparation steps.

## Start Using OneLLM

Follow these guides in order:

1. [Prepare a Cluster and user access]({{% relref "platform_services/onellm/setup.md" %}}).
2. [Register and manage Models]({{% relref "platform_services/onellm/models.md" %}}).
3. [Create and operate Model Deployments]({{% relref "platform_services/onellm/deployments.md" %}}).
4. [Customize the Kubernetes manifest]({{% relref "platform_services/onellm/advanced_configuration.md" %}}) when the standard deployment settings are insufficient.

## Interfaces

In Sunstone, use **OneLLM -> Models** and **OneLLM -> Deployments**. The **AI Operator view** combines OneKS and OneLLM workflows for operators. Administrators control the views and actions available to each user group.

The `onellm` CLI manages both resource types. For example, `onellm list models` lists registered Models and `onellm list deployments` lists Model Deployments. It uses the OneKS service connection and OpenNebula credentials. Run `onellm help` for the available commands and `onellm create --help` for creation options.

OneLLM's model and deployment REST operations are part of the OneKS API under `/api/v1/models` and `/api/v1/model-deployments`. See the [OneKS API connection and authentication settings]({{% relref "platform_services/oneks/references/oneks_api.md" %}}) for service access.
