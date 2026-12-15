---
title: "Operations"
linkTitle: "Operations"
date: "2026-12-15"
type: docs
weight: 4
---

Complete the [Quick Start]({{% relref "platform_services/onellm/integrations/open_webui/quick_start.md" %}}) to connect your first OneLLM deployment.

## Use the Chat Interface

1. Open the Open WebUI service and sign in.
2. Start a new chat.
3. Select the connected OneLLM model in the model selector.
4. Enter a prompt and read the answer.

Use the model ID from your own OneLLM endpoint. To chat with another connected model, select it in a new chat.

## Add a Connection

To chat with another OneLLM deployment:

1. Prepare a deployment in `RUNNING` state and find its OneLLM endpoint as described in [Record the OneLLM Endpoint]({{% relref "platform_services/onellm/integrations/open_webui/quick_start.md#step-2-record-the-onellm-endpoint" %}}).
2. Open **Settings -> Connections** in the administration area and add the OneLLM endpoint under **Manage OpenAI API Connections**, following [Add the Connection]({{% relref "platform_services/onellm/integrations/open_webui/quick_start.md#step-3-add-the-connection" %}}).
3. Save the connection, start a new chat, and select the model to test it.

## Update or Remove a Connection

Open **Settings -> Connections** and use the connection's **Configure** control to change its URL, authentication, or Model IDs.

* Update the URL when you replace the OneLLM deployment and refresh the discovered model list. Update any explicit Model IDs too. A replacement has its own deployment ID.
* Disable a connection with its toggle to stop using it temporarily, or remove it when it is no longer needed.

Removing an Open WebUI connection does not delete the Model Deployment in OneLLM. Send a test prompt after changing a connection.

## Next Steps

See [Troubleshooting]({{% relref "platform_services/onellm/integrations/open_webui/troubleshooting.md" %}}) for connection, model discovery, and chat problems.
