---
title: "OneLLM Service Architecture"
linkTitle: "Service Architecture"
date: "2026-12-03"
description:
type: docs
weight: 7
---

OneLLM adds model registration and inference deployment management to the OneKS service. Users manage Models and Model Deployments through Sunstone, the `onellm` CLI, or the shared REST API. OneKS supplies the Kubernetes infrastructure on which these inference workloads run.

## Service Architecture

{{< alert title="Diagram placeholder" type="info" >}}
OneLLM service architecture diagram to be added: Sunstone, CLI, and REST clients; the shared OneKS service; OpenNebula Model and Model Deployment documents; model sources; and the target Kubernetes Cluster with monitor feedback.
{{< /alert >}}

The shared service authenticates OpenNebula users and stores Models and Model Deployments as separate OpenNebula document resources. Each resource has its own ID, owner, group, and permissions. A Model Deployment references both a registered Model and an existing OneKS Cluster.

| **Component** | **Responsibility** |
| --- | --- |
| Model source | Resolves the repository reference, immutable revision, file size, and credentials needed to retrieve the model artifacts. |
| Model Deployment lifecycle manager | Applies deployment operations, records progress and errors, and waits for readiness or deletion events. |
| Orchestrator | Renders and applies the Kubernetes serving resources and starts their removal. |
| Inference engine | Supplies the runtime image, command, arguments, and environment that load the Model and serve requests. |
| OneKS Cluster monitor | Reports readiness, runtime failures, and deletion progress to the shared service. |

The supplied implementations are [Hugging Face]({{% relref "platform_services/onellm/references/model_sources.md#hugging-face" %}}) for model sources, [KServe]({{% relref "platform_services/onellm/references/deployment_orchestrators.md#kserve" %}}) for orchestration, and [vLLM]({{% relref "platform_services/onellm/references/deployment_engines.md#vllm" %}}) for inference. Registering a Model contacts the source for metadata; it does not deploy a runtime or download model files to workers.

## Deployed Infrastructure Architecture

{{< alert title="Diagram placeholder" type="info" >}}
OneLLM deployed architecture diagram to be added: the existing OneKS Cluster, OneLLM workers and local model storage, shared serving controllers and gateway, per-deployment inference workloads, model downloads, and the inference client request path.
{{< /alert >}}

The administrator prepares OneLLM worker node groups and installs OneLLM Ready once on the target Cluster. The application installs shared KServe controllers and resource definitions, gateway components, storage integration, NVIDIA GPU support, and Prometheus. The workers provide compute capacity, model storage, and GPU resources when configured.

| **Resource** | **Scope and role** |
| --- | --- |
| OneKS Cluster and worker node groups | Existing infrastructure shared by deployments. Deployment creation does not allocate another Cluster or add workers. |
| OneLLM Ready | Shared platform application installed and managed through the OneKS application workflow. |
| `onellm-system` | Namespace containing the managed inference services, model cache references, and shared gateway. |
| `onellm-gateway` | Shared gateway through which inference clients reach the serving workloads. |
| `LocalModelNamespaceCache` | Cache reference for a resolved model URI, reusable by deployments on the same Cluster. |
| `kserve-localmodel-jobs` | Namespace used for model download jobs and cache credentials. |
| `LLMInferenceService` | Per-deployment serving resource, named `onellm-<DEPLOYMENT_ID>`. |
| vLLM runtime | Loads the cached model from `/mnt/models` and serves inference inside the workload. |

During deployment, OneLLM prepares or reuses the model cache and applies the serving manifest through the Cluster control plane. Kubernetes and KServe reconcile the resources, retrieve the artifacts, and start the runtime on eligible workers. The monitor supplies the inference URL when inference becomes ready.

Inference requests follow the reported gateway URL to the serving workload. They do not pass through the OneKS management API. The management API and inference endpoint have separate network access requirements.

## Resource Domains and Lifecycle Ownership

{{< alert title="Diagram placeholder" type="info" >}}
OneLLM domain architecture diagram to be added: Model and its source; Model Deployment with its engine, orchestrator, and lifecycle; references to the OneKS Cluster; and shared platform and cache resources.
{{< /alert >}}

| **Domain** | **Responsibility and lifetime** |
| --- | --- |
| Model | Registered source metadata and credentials. It can be referenced by several deployments, including deployments on different Clusters. Removing its registration does not remove a serving workload or clear cached files. |
| Model Deployment | One serving instance of a Model on one Cluster, with its own capacity, saved manifest, state, logs, and URL. Normal deletion removes its serving resources and then its management record. |
| Shared model cache | Identified by the resolved model URI within a Cluster. It and its credentials survive deletion of an individual deployment. |
| Shared platform | OneLLM Ready controllers, gateway, and supporting services. Managed through OneKS rather than an individual Model Deployment. |
| Cluster infrastructure | Cluster, control plane, and worker groups managed by OneKS. They remain after individual Model Deployments are deleted. |

Model Deployment lifecycles are independent of Cluster provisioning, but require the referenced infrastructure to remain available. OneKS prevents Cluster deletion while Model Deployment records still reference it. Delete the deployments before removing their Cluster.

See [Monitoring and Troubleshooting]({{% relref "platform_services/onellm/management/monitoring_and_troubleshooting.md" %}}) for the deployment state table, [Shared Model Caches]({{% relref "platform_services/onellm/references/customizing_model_deployments.md#shared-model-caches" %}}) for cache ownership, and [OneKS Service Architecture]({{% relref "platform_services/oneks/references/architecture.md" %}}) for the infrastructure underneath OneLLM.
