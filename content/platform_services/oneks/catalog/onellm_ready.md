---
title: "OneLLM Ready"
linkTitle: "OneLLM Ready"
date: "2026-12-03"
description: ""
aliases: ["/platform_services/oneks/catalog/kserve_llmisvc_platform/"]
weight: "1"
type: docs
---

## Description and Purpose

**OneLLM Ready** prepares a OneKS Kubernetes Cluster for [OneLLM Model Deployments]({{% relref "platform_services/onellm/getting_started/overview.md" %}}). It installs the shared serving platform; individual Model Deployments create their own inference workloads on that platform.

| **Attribute** | **Value** |
| --- | --- |
| Application ID | `159f4bdb-b793-45f0-8fa1-6ef99fa40742` |
| Catalog name | `OneLLM Ready v0.1.0` |
| Helm chart | `oci://ghcr.io/kserve/charts/kserve-runtime-configs` |
| Chart version | `v0.20.0` |
| Default release name | `onellm-ready` |
| Default target namespace | `kserve` |
| Create namespace | Enabled |

OneKS installs and manages the required KServe CRDs and controllers, Envoy Gateway and Envoy AI Gateway, LeaderWorkerSet, local model caching, Longhorn, NVIDIA GPU Operator, and Prometheus as dependencies. The root chart enables KServe LLM inference configurations and disables its default `servingruntime`.

The application also prepares the `onellm-system` namespace, the `onellm-gateway` gateway, the `kserve-localmodel-jobs` namespace, and local model storage for workers labeled `kserve/localmodel=worker`.

## Parameters

| **Parameter** | **Type** | **Required** | **Default** | **Description** |
| --- | --- | --- | --- | --- |
| `localModelCacheSize` | String | No | `100Gi` | Model cache capacity allocated on each labeled worker. Use a positive integer followed by `Ki`, `Mi`, `Gi`, or `Ti`. |

Choose a cache capacity that fits the worker disk and the Models you intend to use. This setting configures storage capacity; it does not enlarge worker VM disks.

## Usage and Configuration

Complete [OneLLM Basic Configuration]({{% relref "platform_services/onellm/getting_started/basic_configuration.md" %}}), including monitoring and OneLLM worker node groups. For GPU inference, also prepare GPU passthrough to the worker VMs. Installing the application does not assign physical GPUs to those VMs.

Install the application through [Managing Applications]({{% relref "platform_services/oneks/management/k8s_cluster_lifecycle_management.md#managing-applications" %}}) using the catalog ID above. For example:

```shell
oneks install app 159f4bdb-b793-45f0-8fa1-6ef99fa40742 --cluster-id <CLUSTER_ID>
```

Use the supplied installation defaults and wait for installation to complete before creating Model Deployments. For a first deployment, follow the [OneLLM Quick Start]({{% relref "platform_services/onellm/getting_started/quick_start.md" %}}).

Retrieve the Cluster kubeconfig and inspect the shared platform:

```shell
oneks show cluster <CLUSTER_ID> --kubeconfig > kubeconfig
KUBECONFIG=./kubeconfig kubectl get pods -n kserve
KUBECONFIG=./kubeconfig kubectl -n onellm-system get gateway onellm-gateway
KUBECONFIG=./kubeconfig kubectl get localmodelnodegroup onellm-local-model-workers
```

## Lifecycle and Storage

Keep the application installed while Model Deployments use it. Deleting an individual Model Deployment preserves the shared platform and model cache. Delete those deployments before uninstalling the platform or removing the Cluster.

Some namespace and storage resources are retained by the application hooks. Application removal is not a request to purge every cached model or retained volume. See [Shared Model Caches]({{% relref "platform_services/onellm/references/customizing_model_deployments.md#shared-model-caches" %}}) for cache lifetime and credentials.
