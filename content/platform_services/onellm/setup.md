---
title: "Prerequisites and Setup"
linkTitle: "Prerequisites and Setup"
date: "2026-12-01"
description: "Prepare a OneKS Cluster, OneLLM worker capacity, shared services, and user access."
type: docs
weight: 2
---

Before users create Model Deployments, prepare a OneKS Kubernetes Cluster with monitoring, OneLLM workers, and the OneLLM Ready application. This guide separates the shared infrastructure from the resources created for each deployment.

## Prepare OneKS

Complete the [OneKS Basic Configuration]({{% relref "platform_services/oneks/getting_started/basic_configuration.md" %}}), including OneGate, networking, the OneKS service, and user permissions. Follow the [Managed Kubernetes Quick Start]({{% relref "platform_services/oneks/getting_started/quick_start.md" %}}) to create and access a Kubernetes Cluster.

The target Cluster must:

* Be in the `RUNNING` state.
* Have its OneKS monitor enabled and able to report to the OneKS service.
* Have at least one running, ready node group of family `onellm`, containing worker VMs.
* Have a completed installation of OneLLM Ready, including its dependencies.

The deployment form lists Clusters with the OneLLM application and worker family. OneLLM checks the worker group's readiness again when preparing and starting a deployment. If a Cluster is missing from the selector or creation fails, review these prerequisites and the [OneKS monitoring configuration]({{% relref "platform_services/oneks/management/configuration.md#monitor-configuration" %}}).

The Front-end needs network access to the selected model source for registration. Cluster workers need access to the model source and container registries to download model files and runtime images.

## Add OneLLM Workers

In Sunstone, open the target Cluster under **Kubernetes -> K8S Clusters**. Create a node group with family **OneLLM Workers** (`onellm`). Follow the [node-group management procedure]({{% relref "platform_services/oneks/management/k8s_cluster_lifecycle_management.md" %}}) for the creation workflow.

The supplied family prepares nodes for model caching and storage, including the `/models` directory, required storage packages, and the labels used to select inference workers. A general-purpose worker group alone does not satisfy OneLLM's worker-family requirement.

The supplied worker flavours have these default resources per VM:

| **Flavour** | **CPU / vCPU** | **Memory** | **Disk** |
| --- | --- | --- | --- |
| Extra Small OneLLM Worker Nodes | 2 / 2 | 16 GiB | 256 GiB |
| Small OneLLM Worker Nodes | 4 / 4 | 32 GiB | 256 GiB |
| Medium OneLLM Worker Nodes | 8 / 8 | 64 GiB | 512 GiB |
| Large OneLLM Worker Nodes | 16 / 16 | 128 GiB | 1 TiB |
| Extra Large OneLLM Worker Nodes | 32 / 32 | 256 GiB | 2 TiB |

These are infrastructure defaults, not model-specific capacity recommendations. Select the worker count and adjust resources for your models and the shared platform services. Leave memory and disk capacity for Kubernetes, container images, cache contents, and storage services in addition to inference workloads.

For GPU inference, the administrator must also expose suitable NVIDIA GPUs to the worker VMs and make them available as Kubernetes GPU resources. Selecting a worker flavour does not assign a physical GPU. See [NVIDIA GPU Passthrough]({{% relref "product/cluster_configuration/pci_passthrough_sriov/nvidia_gpu_passthrough.md" %}}) and [OneKS Profile Customization]({{% relref "platform_services/oneks/management/customizing_specs.md" %}}) for infrastructure preparation. The OneLLM Ready dependencies include the NVIDIA GPU Operator; the GPU count in a Model Deployment requests devices already available to Kubernetes.

## Install OneLLM Ready

From the Cluster's **Applications** tab, install **OneLLM Ready v0.1.0**. Follow [Managing Applications]({{% relref "platform_services/oneks/management/k8s_cluster_lifecycle_management.md#managing-applications" %}}) using these catalog settings:

| **Setting** | **Value** |
| --- | --- |
| Application ID | `159f4bdb-b793-45f0-8fa1-6ef99fa40742` |
| Default release name | `onellm-ready` |
| Default target namespace | `kserve` |
| Create namespace | Enabled |
| Local model cache capacity per labeled worker (`localModelCacheSize`) | `100Gi` by default |

Use the application's installation defaults. Size `localModelCacheSize` for the models that will be cached on each worker and the available worker disk capacity.

OneLLM Ready installs shared KServe controllers and resource definitions, gateway components, storage integration, NVIDIA GPU support, and Prometheus. It also prepares the `onellm-system` namespace, the `onellm-gateway` gateway, and the local model worker storage configuration. Wait for the application and all dependencies to complete installation before creating a Model Deployment.

## Configure User Access

Users need an OpenNebula account with access to the selected Model and OneKS Cluster, and permission to create the OpenNebula document resources used for Models and Model Deployments. Ownership and permissions also control visibility and management of existing records. See [Managing Permissions and ACL Rules]({{% relref "product/cloud_system_administration/multitenancy/chmod.md" %}}).

Operators who also create Clusters or worker groups need the [OneKS infrastructure permissions]({{% relref "platform_services/oneks/getting_started/basic_configuration.md#user-permissions" %}}), access to the appliance, networks and datastores, and sufficient quotas for the infrastructure VMs. Model deployment capacity is scheduled within those existing workers.

To provide the combined interface, assign **AI Operator view** (`aioperator`) to the intended group through the [Sunstone view configuration]({{% relref "product/cloud_system_administration/multitenancy/fireedge_sunstone_views.md" %}}). A view exposes UI actions; it does not grant resource permissions.

## What OneLLM Creates

The administrator or authorized Cluster operator prepares the Cluster, worker groups, application, and GPU access. During model deployment, OneLLM creates the serving resources on that existing Cluster and prepares or reuses the model cache. It supplies source credentials to the cache downloader when needed.

Deleting a Model Deployment removes its serving workload. It leaves the Cluster, worker groups, shared OneLLM application, and shared model cache in place. See [Model Deployments]({{% relref "platform_services/onellm/deployments.md" %}}) for normal deletion and recovery.
