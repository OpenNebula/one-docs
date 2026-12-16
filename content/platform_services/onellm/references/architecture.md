---
title: "OneLLM Service Architecture"
cardTitle: "Service Architecture"
linkTitle: "Service Architecture"
date: "2026-12-03"
description:
type: docs
weight: 1
---

This page describes how OneLLM manages model registration and inference workloads on Kubernetes Clusters provided by [OneKS]({{% relref "platform_services/oneks/_index.md" %}}), and how the service, cluster components, and inference clients work together.

## Service Architecture

OneLLM extends the OneKS server with **model registration** and **inference deployment management**, bringing Kubernetes Cluster management and LLM serving into the same OpenNebula service. OpenNebula clients such as **Sunstone** and the [`onellm` CLI]({{% relref "platform_services/onellm/references/onellm_cli.md" %}}) use the [OneLLM REST API]({{% relref "platform_services/onellm/references/onellm_api.md" %}}) to manage **Models** and **Model Deployments**, each with its own ownership and permissions.

{{< image path="/images/onellm/diagrams/onellm_architecture.png"
          alt="OneLLM service architecture showing management interfaces, model sources, the target OneKS Cluster, and inference clients"
          align="center" width="100%" mb="20px" border="false" roundBorder="false" shadow="false" >}}

During [Model registration]({{% relref "platform_services/onellm/management/models_management.md#register-a-model" %}}), OneLLM contacts the selected [model source]({{% relref "platform_services/onellm/references/model_sources.md" %}}) to resolve the model reference and record the metadata needed to retrieve its artifacts. The model files are downloaded later, when a serving workload needs them on a worker node. A single registered Model can be used by multiple deployments, including deployments on different OneKS Clusters.

A [Model Deployment]({{% relref "platform_services/onellm/management/model_deployments_management.md#create-a-model-deployment" %}}) specifies the registered Model, the target OneKS Cluster, the [orchestrator]({{% relref "platform_services/onellm/references/deployment_orchestrators.md" %}}), the [inference engine]({{% relref "platform_services/onellm/references/deployment_engines.md" %}}), and the required capacity. The **Model Deployment lifecycle manager** coordinates creation and deletion of the serving resources. The orchestrator prepares the **manifest**, which is applied through the Cluster's Kubernetes API.

[OneLLM Ready]({{% relref "platform_services/oneks/catalog/onellm_ready.md" %}}) is installed once per Cluster and provides the shared infrastructure that deployments rely on, including the serving controllers, storage integration, gateway, and monitoring components. In the example shown, [KServe]({{% relref "platform_services/onellm/references/deployment_orchestrators.md#kserve" %}}) reconciles the deployment's `LLMInferenceService`, and [vLLM]({{% relref "platform_services/onellm/references/deployment_engines.md#vllm" %}}) loads the model from the local cache on an eligible OneLLM worker node.

The **OneKS monitor** runs inside the Cluster, observes the serving resources, and reports readiness, runtime errors, and deletion progress back to the service. When the workload is ready, the monitor also reports the [inference URL]({{% relref "platform_services/onellm/management/model_deployments_management.md#accessing-a-model-deployment" %}}), which the service exposes on the Model Deployment. **Inference clients** use that URL to send requests through the Cluster's shared gateway to the serving workload.

## What OneLLM Ready Provides

Before creating a Model Deployment, an administrator prepares the [OneLLM worker node groups]({{% relref "platform_services/onellm/getting_started/basic_configuration.md#add-onellm-workers" %}}) and installs [**OneLLM Ready**]({{% relref "platform_services/oneks/catalog/onellm_ready.md" %}}) on the target Cluster through the [OneKS application workflow]({{% relref "platform_services/oneks/management/k8s_cluster_lifecycle_management.md#managing-applications" %}}). The workers provide compute capacity, local storage for model files, and GPUs where configured. OneLLM Ready is installed once per Cluster and provides the components shared by all Model Deployments on that Cluster.

| **Component** | **Role** |
| --- | --- |
| Orchestrator controllers | Controllers for the selected [orchestrator]({{% relref "platform_services/onellm/references/deployment_orchestrators.md" %}}) reconcile the serving resources created by OneLLM and any model cache resources it uses. |
| Storage integration | Makes locally cached model files available to inference workloads on eligible workers. |
| Shared gateway | Routes inference requests through `onellm-gateway` to the corresponding serving workload. |
| Monitoring | A preconfigured Prometheus instance collects metrics from inference workloads. |
| NVIDIA GPU support | Makes NVIDIA GPUs available to inference workloads on workers configured with GPUs. |

The **OneKS monitor** also runs inside the Cluster. It observes serving resources and reports readiness, runtime failures, and deletion progress to the OneKS service, which updates the [Model Deployment state]({{% relref "platform_services/onellm/management/monitoring_and_troubleshooting.md#model-deployment-states" %}}) shown in **Sunstone** and the CLI.

## How a Model Deployment Runs

A [Model Deployment]({{% relref "platform_services/onellm/management/model_deployments_management.md#create-a-model-deployment" %}}) brings together a registered Model, a target OneKS Cluster, an orchestrator, and an inference engine. The **orchestrator** prepares the serving resources in the Cluster, and the **engine** loads the model artifacts and serves inference requests. The **OneKS monitor** reports workload status back to the service, which updates the deployment and publishes its inference URL when ready.

The following Model Deployment example uses [**KServe**]({{% relref "platform_services/onellm/references/deployment_orchestrators.md#kserve" %}}) as the orchestrator and [**vLLM**]({{% relref "platform_services/onellm/references/deployment_engines.md#vllm" %}}) as the inference engine. The model artifacts come from the [source]({{% relref "platform_services/onellm/references/model_sources.md" %}}) configured on the registered Model.

1. **Prepare the Model Cache**: OneLLM uses the resolved artifact URI to create or reuse a `LocalModelNamespaceCache` in `onellm-system`. When a worker needs the model files, a download job in `kserve-localmodel-jobs` retrieves them from the configured source.
2. **Start the Serving Workload**: The orchestrator applies the [serving manifest]({{% relref "platform_services/onellm/management/customizing_model_deployments.md" %}}), and KServe reconciles the `LLMInferenceService` named `onellm-<DEPLOYMENT_ID>`. On an eligible OneLLM worker, vLLM loads the model from `/mnt/models`.
3. **Publish the Inference URL**: When the OneKS monitor reports that the workload is ready, OneLLM publishes the [URL on the Model Deployment]({{% relref "platform_services/onellm/management/model_deployments_management.md#accessing-a-model-deployment" %}}). Inference clients use it to reach the workload through the Cluster's shared gateway. Clients need network access to that gateway independently of their access to the management API.
4. **Remove the Serving Resources**: On [deletion]({{% relref "platform_services/onellm/management/model_deployments_management.md#deleting-a-model-deployment" %}}), the lifecycle manager requests removal of the serving resources and waits for the monitor to confirm it before deleting the Model Deployment record. The registered Model, shared cache and its credentials, gateway, and workers remain available to other deployments.

OneKS blocks Cluster deletion while any Model Deployment records reference it. Delete those deployments before removing the Cluster.
