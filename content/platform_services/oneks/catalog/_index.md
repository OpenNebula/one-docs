---
title: "OneKS Application Catalog"
linkTitle: "Catalog"
date: "2026-10-01"
description: ""
categories:
pageintoc: "13"
tags:
type: docs
weight: "3"
---

The OneKS application catalog contains validated Helm-based applications that can be installed and managed as part of a K8s Cluster. 

You can manage applications through Sunstone or the CLI. See the [K8s Cluster Lifecycle Management Guide]({{% relref "platform_services/oneks/management/k8s_cluster_lifecycle_management/#managing-applications" %}}) for details. To add new applications or reusable components to the catalog, see [Creating Custom Applications]({{% relref "platform_services/oneks/references/creating_custom_applications/" %}}).

| **Application** | **Purpose** |
| --- | --- |
| [OneLLM Ready]({{% relref "platform_services/oneks/catalog/onellm_ready.md" %}}) | Shared inference platform for OneLLM Model Deployments, including KServe, caching, gateway, storage, GPU support, and monitoring. |
| [NVIDIA GPU Operator]({{% relref "platform_services/oneks/catalog/nvidia_gpu_operator.md" %}}) | NVIDIA GPU software stack for Kubernetes workers. |
| [Prometheus]({{% relref "platform_services/oneks/catalog/prometheus.md" %}}) | Kubernetes metrics collection and storage. |
| [NVIDIA Run:ai Platform]({{% relref "platform_services/oneks/catalog/nvidia_runai_platform.md" %}}) | Run:ai control plane and its supporting services. |
| [LiteLLM]({{% relref "platform_services/oneks/catalog/litellm.md" %}}) | LLM gateway and administration interface with PostgreSQL persistence. |
| [Open WebUI]({{% relref "platform_services/oneks/catalog/open_webui.md" %}}) | Web interface connected to existing model endpoints or an LLM gateway. |

OneLLM Ready installs shared platform services. LiteLLM and Open WebUI are separate applications that can use the resulting inference endpoints; they are not required to create a OneLLM Model Deployment. Configure their model connections after installation.
