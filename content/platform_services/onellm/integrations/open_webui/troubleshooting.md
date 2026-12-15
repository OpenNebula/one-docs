---
title: "Troubleshooting and Limitations"
linkTitle: "Troubleshooting"
date: "2026-12-15"
type: docs
weight: 5
---

## Troubleshooting

| **Problem** | **What to check** |
| --- | --- |
| Open WebUI cannot connect to OneLLM | Check that the connection URL matches the OneLLM **Endpoint** with `/v1` appended, and that Open WebUI can reach that address. |
| Verify Connection fails | Check the OneLLM endpoint URL and its API key if authentication is configured. Confirm that the deployment is `RUNNING` and its `/v1/models` endpoint returns the model list. |
| The model is absent from the selector | Confirm that the connection is enabled and the OneLLM endpoint returns the expected model in `/v1/models`. |
| A chat request reports a missing route or model | Preserve the path in OneLLM's **Endpoint**, append `/v1` once, and use the model ID advertised by the OneLLM endpoint. Use the Chat Completions API type. |
| The connection stops working after replacing a deployment | Update the URL and refresh the discovered models. Update any explicit Model IDs for the replacement. A reused display name does not preserve the old identifier. |

## Integration Boundaries

* The catalog application installs Open WebUI. Administrators configure and maintain its model connections separately.
* This guide uses OpenAI-compatible chat completions. Additional features require support from the selected OneLLM Model and its deployment.
* OneLLM manages the Model Deployment lifecycle. Use [OneLLM Monitoring and Troubleshooting]({{% relref "platform_services/onellm/management/monitoring_and_troubleshooting.md" %}}) for deployment problems.
