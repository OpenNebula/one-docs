---
title: "Open WebUI"
linkTitle: "Open WebUI"
date: "2026-12-03"
description:
weight: "6"
type: docs
---

**Open WebUI** provides a web interface for model endpoints. The OneKS application installs one Open WebUI instance with SQLite and persistent Longhorn storage. Connect it to an existing inference endpoint, such as one created by [OneLLM]({{% relref "platform_services/onellm/getting_started/overview.md" %}}), or a configured gateway such as [LiteLLM]({{% relref "platform_services/oneks/catalog/litellm.md" %}}).

| **Attribute** | **Value** |
| --- | --- |
| Application ID | `0b27b206-0292-5778-b0ea-86f7c3708a87` |
| Helm repository | `https://helm.openwebui.com/` |
| Helm chart | `open-webui` |
| Chart version | `18.5.0` |
| Runtime image | `ghcr.io/open-webui/open-webui:v0.13.5` |
| Default release name | `openwebui` |
| Default target namespace | `openwebui` |
| Create namespace | Enabled |

OneKS installs **Longhorn** as a managed dependency. The application uses a `5Gi` persistent volume with the `longhorn` StorageClass and `ReadWriteOnce` access.

## Parameters

This application has no application-specific user inputs. During installation, provide the standard release name, target namespace, and namespace-creation option.

The Service uses `LoadBalancer` on port `80`, and ingress is disabled.

## Usage and Configuration

Install the application through [Managing Applications guide]({{% relref "platform_services/oneks/management/k8s_cluster_lifecycle_management.md#managing-applications" %}}) using the catalog ID shown above.

From the OpenNebula Front-end, retrieve the kubeconfig for the target K8s Cluster:

```shell
oneks show cluster <CLUSTER_ID> --kubeconfig > kubeconfig
```

After the application reaches `ready`, inspect its workloads, Service, and persistent volume claim. The following example assumes that the application was installed with `openwebui` as the target namespace:

```shell
KUBECONFIG=./kubeconfig kubectl get pods,services,pvc -n openwebui
```

Open `http://<EXTERNAL_IP>` in a web browser, using the external address shown for the Service. Access it from a network that can reach that address.

Follow the [Open WebUI documentation](https://docs.openwebui.com/) to configure user access and model connections. Supply the selected inference endpoint or LiteLLM gateway address and its required credentials. The connection must be reachable from the Open WebUI workload.

OneKS does not automatically configure these connections or register Models in OneLLM. Complete the [OneLLM Quick Start]({{% relref "platform_services/onellm/getting_started/quick_start.md" %}}) separately when using OneLLM as the inference backend.

Follow the [OneLLM integration guide]({{% relref "platform_services/onellm/integrations/open_webui/overview.md" %}}) to connect Open WebUI to a OneLLM deployment and chat with the model.

## Persistent Data

The persistent data volume holds the SQLite database and WebUI secret key. Plan backups and review the volume's reclaim behavior before uninstalling the application. Running multiple replicas or enabling a separate database requires a different configuration from the supplied single-instance preset.
