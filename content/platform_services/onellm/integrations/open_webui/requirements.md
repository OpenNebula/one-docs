---
title: "Requirements"
linkTitle: "Requirements"
date: "2026-12-15"
type: docs
weight: 2
---

Before you configure the integration, check the following requirements.

| **Requirement** | **What you need** |
| --- | --- |
| OneLLM Model Deployment | A deployment in `RUNNING` state that answers the [direct inference request]({{% relref "platform_services/onellm/getting_started/quick_start.md#send-an-inference-request" %}}). |
| Inference URL | The **Endpoint** value in the deployment's **Info** tab, including any path. See [Accessing a Model Deployment]({{% relref "platform_services/onellm/management/model_deployments_management.md#accessing-a-model-deployment" %}}). |
| Backend model identifier | A model ID discovered from the endpoint or accepted by a successful direct request. |
| Open WebUI application | A ready installation from the [OneKS Application Catalog]({{% relref "platform_services/oneks/catalog/open_webui.md" %}}), including its persistent storage. |
| Administrator account | An Open WebUI administrator account to configure model connections. |
| Network access | Open WebUI can reach the OneLLM inference endpoint. Users' browsers can reach Open WebUI. |

The short OneLLM model identifier has the form `onellm-<id>`, where `<id>` is the OneLLM deployment ID. The endpoint can also advertise a qualified identifier. Use an ID advertised or accepted by your OneLLM endpoint. The Model's name and the deployment's display name in Sunstone do not replace the runtime model ID.

## Addresses and Credentials

| **Item** | **Use** |
| --- | --- |
| `http://<OPEN_WEBUI_ADDRESS>` | Browser access through the catalog application's external Service on port `80`. |
| OneLLM **Endpoint** URL with `/v1` appended once | API URL for a direct connection. Preserve any path in the OneLLM endpoint. |
| Backend API key, if configured | Authenticate a direct connection to an inference endpoint that requires a key. The default OneLLM Quick Start request requires no key. |

## Next Steps

Follow the [Quick Start]({{% relref "platform_services/onellm/integrations/open_webui/quick_start.md" %}}) to configure the connection.
