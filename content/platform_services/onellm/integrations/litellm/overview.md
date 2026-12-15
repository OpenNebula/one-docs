---
title: "Overview"
linkTitle: "Overview"
date: "2026-12-10"
type: docs
weight: 1
---

[LiteLLM](https://docs.litellm.ai/) provides an LLM gateway and an administration interface. Connect it to your OneLLM Model Deployments to give consumers a shared API, virtual API keys, model permissions, and request and token limits.

## How It Works

Requests follow this path: **Consumer -> LiteLLM -> OneLLM inference gateway -> Model Deployment**.

| **Component** | **Role** |
| --- | --- |
| OneLLM | Registers Models, creates Model Deployments, and reports their state and inference URL. |
| Inference gateway | Routes inference requests to the serving workload on the OneKS Cluster. |
| LiteLLM | Maps a public model name to an inference endpoint and controls consumer access through its own accounts and keys. |
| Consumer | Uses the LiteLLM Playground or sends API requests with a virtual API key. |

The administrator adds each running OneLLM deployment to LiteLLM manually. This integration uses the deployment's OpenAI-compatible inference API and requires no connector. The administrator also updates or removes the LiteLLM entry when the corresponding deployment changes or is deleted.

Registering an endpoint in LiteLLM is separate from registering a Model in OneLLM. The LiteLLM entry points to an existing deployment; it does not deploy a Model or allocate workers.

## Model Names

LiteLLM distinguishes between the backend model identifier used by OneLLM and the public model name requested by consumers. You choose the public name when registering the deployment in LiteLLM; it does not need to match the OneLLM model identifier.

The short OneLLM model identifier has the form `onellm-<id>`, where `<id>` is the OneLLM deployment ID. The endpoint can also advertise a qualified identifier. Use an identifier returned by the OneLLM endpoint's `/v1/models` API or accepted by a successful [direct inference request]({{% relref "platform_services/onellm/getting_started/quick_start.md#send-an-inference-request" %}}).

In the LiteLLM UI, select the provider separately and enter the OneLLM model identifier in **LiteLLM Model Name(s)**. Configure the public name under **Model Mappings**. Consumers use that public name in their requests.

## Next Steps

Check [Requirements]({{% relref "platform_services/onellm/integrations/litellm/requirements.md" %}}), then follow the [Quick Start]({{% relref "platform_services/onellm/integrations/litellm/quick_start.md" %}}) to add your first deployment.
