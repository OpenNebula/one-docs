---
title: "Requirements"
linkTitle: "Requirements"
date: "2026-12-10"
type: docs
weight: 2
---

Before you configure the integration, check the following requirements.

| **Requirement** | **What you need** |
| --- | --- |
| OneLLM Model Deployment | A deployment in `RUNNING` state with a working OpenAI-compatible chat endpoint. Follow the [OneLLM Quick Start]({{% relref "platform_services/onellm/getting_started/quick_start.md" %}}) to create and test one. |
| Inference URL | The **Endpoint** value shown in the deployment's **Info** tab, including any path. See [Accessing a Model Deployment]({{% relref "platform_services/onellm/management/model_deployments_management.md#accessing-a-model-deployment" %}}). |
| Backend model identifier | A model ID returned by the deployment's `/v1/models` endpoint or accepted by a successful direct inference request. |
| LiteLLM application | A ready installation from the [OneKS Application Catalog]({{% relref "platform_services/oneks/catalog/litellm.md" %}}), including its managed database and storage dependencies. |
| Administrator access | A LiteLLM administrator account, or the initial administrator credential described in the catalog entry. A default administrator account is installed by default with LiteLLM unless configured otherwise. |
| Consumer access | A browser or API client that can reach the LiteLLM service. |

The LiteLLM application can run on the inference Cluster or on a separate Cluster. LiteLLM must be able to reach the OneLLM inference URL from its own network.

## Addresses and Credentials

Keep the following addresses and credentials.

| **Item** | **Use** |
| --- | --- |
| `http://<LITELLM_ADDRESS>:4000/ui/` | Sign in to the LiteLLM administrator or consumer UI. |
| `http://<LITELLM_ADDRESS>:4000` | Base URL for consumer requests to LiteLLM. |
| OneLLM inference URL with `/v1` appended | API Base for the model entry in LiteLLM. Keep any path in the original URL and append `/v1` only once. |
| LiteLLM administrator credential | Configure LiteLLM and manage its users and models. |
| LiteLLM virtual API key | Authenticate consumer requests to LiteLLM. |
| Backend API key, if configured | Authenticate LiteLLM requests to the inference endpoint. |

## Next Steps

Follow the [Quick Start]({{% relref "platform_services/onellm/integrations/litellm/quick_start.md" %}}) to register the endpoint in LiteLLM.
