---
title: "Overview"
linkTitle: "Overview"
date: "2026-12-01"
description:
type: docs
aliases: ["/platform_services/onellm/overview/"]
weight: 1
---

OneLLM provides a streamlined way to manage and deploy LLMs for high-performance inference on OpenNebula clouds. It enables users to register large language models, deploy them on prepared OneKS Kubernetes Clusters, and manage and monitor their entire deployment lifecycle.

OneLLM is designed for teams that need a repeatable way to provide model inference on their OpenNebula infrastructure. Users can maintain a shared catalog of registered Models and create separate inference deployments for different applications or environments, including multiple deployments of the same Model.

## How Should I Read this Chapter

If you have not used OneLLM before, start with [Basic Configuration]({{% relref "platform_services/onellm/getting_started/basic_configuration.md" %}}) to prepare a OneKS Kubernetes Cluster, OneLLM workers, the shared platform, and user access. Then follow the [Quick Start Guide]({{% relref "platform_services/onellm/getting_started/quick_start.md" %}}) to register a Model and create your first inference deployment.

After completing the introductory documentation, refer to the following guides and references for more details:

* [Service Architecture]({{% relref "platform_services/onellm/references/architecture.md" %}})
* [Models Management]({{% relref "platform_services/onellm/management/models_management.md" %}})
* [Model Deployments Management]({{% relref "platform_services/onellm/management/model_deployments_management.md" %}})
* [Monitoring and Troubleshooting]({{% relref "platform_services/onellm/management/monitoring_and_troubleshooting.md" %}})
* [Configuration]({{% relref "platform_services/oneks/management/configuration.md" %}}) and [Customizing Deployments]({{% relref "platform_services/onellm/management/customizing_model_deployments.md" %}})
* [OneLLM CLI]({{% relref "platform_services/onellm/references/onellm_cli.md" %}}) and [OneLLM REST API]({{% relref "platform_services/onellm/references/onellm_api.md" %}})

## Models and Model Deployments

A **Model** is a registered LLM source reference with a name, optional descriptive metadata, and the information needed to retrieve the model files. Registration resolves the source metadata; it does not start an inference server or download the model files to the Cluster.

A **Model Deployment** runs a registered Model on a selected OneKS Kubernetes Cluster. Each deployment has its own identity, resource requirements, lifecycle state, and inference URL. Multiple deployments can be derived from the same Model, including deployments on separate Kubernetes Clusters.

Model registration and deployment are separate operations. It is only necessary to register an individual Model once, then select it while creating deployments for inference.

### Supported Components

<div class="reference-cards">
{{< cardpane >}}
{{< card header="Model Sources" >}}
<span class="reference-card-description">A source identifies where model files come from and how to retrieve them.</span>
<span class="reference-card-label">Hugging Face</span>
<a class="reference-card-link" href="{{< relref "platform_services/onellm/references/model_sources.md" >}}">View model sources&nbsp;<span aria-hidden="true">-></span></a>
{{< /card >}}
{{< card header="Deployment Engines" >}}
<span class="reference-card-description">An engine loads a model and serves inference requests.</span>
<span class="reference-card-label">vLLM</span>
<a class="reference-card-link" href="{{< relref "platform_services/onellm/references/deployment_engines.md" >}}">View deployment engines&nbsp;<span aria-hidden="true">-></span></a>
{{< /card >}}
{{< card header="Deployment Orchestrators" >}}
<span class="reference-card-description">An orchestrator deploys and manages inference workloads.</span>
<span class="reference-card-label">KServe</span>
<a class="reference-card-link" href="{{< relref "platform_services/onellm/references/deployment_orchestrators.md" >}}">View deployment orchestrators&nbsp;<span aria-hidden="true">-></span></a>
{{< /card >}}
{{< /cardpane >}}
</div>

## How OneLLM Runs Inference

OneLLM deploys your chosen model on a OneKS Cluster and manages its lifecycle. Once the deployment is ready, your application sends inference requests directly to its endpoint.

{{< image path="/images/onellm/diagrams/how_inference_works.png"
          alt="How OneLLM deploys models and routes client inference requests to the inference engine on a OneKS Kubernetes Cluster"
          align="center" width="100%" mb="20px" border="false" roundBorder="false" shadow="false" >}}

OneLLM uses the following components:

| **Component** | **Role** |
| --- | --- |
| [OneKS]({{% relref "platform_services/oneks/getting_started/overview.md" %}}) | Provisions and manages the Kubernetes Cluster, including [OneLLM Workers]({{% relref "platform_services/onellm/getting_started/basic_configuration.md#add-onellm-workers" %}}) node groups and managed applications. |
| [OneLLM Ready]({{% relref "platform_services/oneks/catalog/onellm_ready.md" %}}) | Prepares the shared serving platform, including controllers, model caching, gateway routing, storage integration, GPU support, and monitoring. |
| [Model source]({{% relref "platform_services/onellm/references/model_sources.md" %}}) | Resolves the model reference and supplies the information needed to retrieve its files. |
| [Model Deployment]({{% relref "platform_services/onellm/management/model_deployments_management.md" %}}) | Runs a registered Model using an [orchestrator]({{% relref "platform_services/onellm/references/deployment_orchestrators.md" %}}) to manage Kubernetes serving resources and an [inference engine]({{% relref "platform_services/onellm/references/deployment_engines.md" %}}) to load the model and serve inference requests. |
| [Inference Endpoint]({{% relref "platform_services/onellm/management/model_deployments_management.md#accessing-a-model-deployment" %}}) | The URL your application uses to send inference requests to the deployed Model on the OneKS Cluster. |

## What OneLLM Manages

OneLLM exposes Models and Model Deployments as OpenNebula resources. These records provide the information and operations used to manage inference workloads:

* **Models**: Registered LLM source references, resolved revisions, descriptive metadata, and credentials needed to retrieve model files. A Model can be shared and used by multiple deployments.
* **Deployment Configuration**: The selected Model and Kubernetes Cluster, orchestrator, inference engine, resource requirements, and saved Kubernetes manifest for each Model Deployment.
* **Ownership and Permissions**: Independent owners, groups, and access controls for Model registrations and Model Deployments.
* **Deployment Lifecycle**: State, errors, and logs for deployment, recovery, and deletion, together with the inference URL reported when the workload becomes ready.

The orchestrator uses the deployment configuration to prepare the Kubernetes resources described in [What OneLLM Creates](#what-onellm-creates). The lifecycle state and inference URL are updated from events reported by the Cluster monitor.

OneKS manages the underlying Kubernetes Cluster, OneLLM worker node groups, and shared applications. Creating a Model Deployment uses that existing infrastructure and the shared serving platform; it does not create another OneKS Cluster or add workers.

## What OneLLM Creates

OneLLM deploys inference workloads on the OneKS Cluster and worker groups prepared through [Basic Configuration]({{% relref "platform_services/onellm/getting_started/basic_configuration.md" %}}). The shared platform and each Model Deployment have separate Kubernetes resources and lifecycles.

### Shared Platform Resources

OneLLM Ready installs the controllers and resource definitions needed to manage inference workloads and model caching. It also prepares the `onellm-system` namespace, the shared `onellm-gateway` gateway, and the `kserve-localmodel-jobs` namespace used for model downloads.

The `onellm-local-model-workers` resource, of kind `LocalModelNodeGroup`, defines the local cache storage for the OneLLM Workers. Its storage configuration uses the `/models` directory on the workers and the cache capacity selected during application installation. These resources are shared by the Model Deployments on the Cluster.

### Model Deployment Resources

When a Model Deployment is created with the KServe orchestrator, OneLLM prepares the following resources:

| **Resource** | **Namespace** | **Purpose** |
| --- | --- | --- |
| `LLMInferenceService` | `onellm-system` | Represents the deployment's serving workload. It is named `onellm-<DEPLOYMENT_ID>` and specifies the Model, inference engine runtime, CPU, memory, GPU requests, and connection to the shared gateway. |
| `LocalModelNamespaceCache` | `onellm-system` | Identifies the model files to cache and the worker storage group to use. Deployments using the same resolved model URI on the same Cluster reuse this cache. |
| `Secret` | `kserve-localmodel-jobs` | Holds the credentials needed to download the model files when authentication is required. It belongs to the shared cache. |
| `ServiceAccount` | `kserve-localmodel-jobs` | Associates the cache downloader with its credential Secret. It is shared with the cache rather than created separately for every serving workload. |

KServe reconciles these resources to prepare the model cache and start the inference workload on eligible workers. The workload runs the selected inference engine in Kubernetes Pods, while model download jobs populate the cache. The engine loads the cached model from `/mnt/models`, and inference requests reach the workload through the shared gateway.

Source credentials are managed separately from the serving manifest. An existing cache and its credential resources are reused rather than overwritten by each new deployment. See [Shared Model Caches]({{% relref "platform_services/onellm/references/deployment_orchestrators.md#shared-model-caches" %}}) for cache lifetime and credential handling.

### Resource Cleanup

Deleting a Model Deployment removes its `LLMInferenceService` and the serving resources managed beneath it. OneLLM waits for monitor confirmation before completing deletion of the deployment record.

The shared model cache, its credential resources, the gateway, and the OneLLM Ready application remain available for other deployments. The OneKS Cluster and worker groups also remain in place. See [Model Deployments Management]({{% relref "platform_services/onellm/management/model_deployments_management.md#deleting-a-model-deployment" %}}) for deletion and recovery operations.

## Interfaces

OneLLM can be accessed through the following interfaces:

* [**OneLLM CLI**]({{% relref "platform_services/onellm/references/onellm_cli.md" %}}): Used for Model and Model Deployment operations from the command line.
* [**OneLLM REST API**]({{% relref "platform_services/onellm/references/onellm_api.md" %}}): Available through the OneKS API for automation and programmatic integration.
* **Sunstone Web UI**: Provides graphical workflows for registering Models and creating and managing Model Deployments.

## Related Components

The following optional applications can be used to consume or organize access to model inference:

* [**LiteLLM**]({{% relref "platform_services/onellm/integrations/litellm/overview.md" %}}): Provides an LLM gateway and administration interface. Follow the integration guide to register inference endpoints and manage consumer access.
* [**Open WebUI**]({{% relref "platform_services/onellm/integrations/open_webui/overview.md" %}}): Provides a web chat interface. Follow the integration guide to connect OneLLM endpoints and chat with models.

Both applications are available in the [OneKS Application Catalog]({{% relref "platform_services/oneks/catalog/_index.md" %}}). They are configured separately and are not required to register Models or create Model Deployments with OneLLM.
