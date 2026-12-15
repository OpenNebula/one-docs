---
title: "Troubleshooting and Limitations"
linkTitle: "Troubleshooting"
date: "2026-12-10"
type: docs
weight: 5
---

## Troubleshooting

| **Problem** | **What to check** |
| --- | --- |
| A running deployment is absent from LiteLLM | Add the model manually under **Models + Endpoints -> Add Model**. This integration does not synchronize deployments automatically. |
| LiteLLM cannot connect to OneLLM | Check that API Base matches the OneLLM **Endpoint** URL with `/v1` appended once, and that LiteLLM can reach that address. Confirm that the OneLLM deployment is `RUNNING`. |
| OneLLM reports a missing route or model | Preserve any path in the OneLLM **Endpoint**, append `/v1` once, and enter a model ID returned by `/v1/models` or accepted by a direct request. Select **Custom Openai** separately in the UI. |
| LiteLLM reports a missing provider API key | Set API Key for the model entry. Use `dummy` for the default OneLLM endpoint without authentication, or the OneLLM endpoint's API key if authentication is configured. |
| OneLLM rejects the request with HTTP `401` | Check the API Key configured in the LiteLLM model entry against the authentication requirements of the OneLLM endpoint. |
| A route fails after replacing a deployment | Update the API Base and backend model identifier for the new deployment. A reused display name does not preserve the old deployment ID. |

## Integration Boundaries

* Installing LiteLLM does not register OneLLM deployments. Administrators create, update, and remove the model entries manually.
* LiteLLM virtual API keys authenticate requests to LiteLLM. Configure any credentials required by the OneLLM endpoint separately in the model entry.
* OneLLM manages the Model Deployment lifecycle. Use [OneLLM Monitoring and Troubleshooting]({{% relref "platform_services/onellm/management/monitoring_and_troubleshooting.md" %}}) for deployment problems.
