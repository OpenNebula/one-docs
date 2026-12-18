---
title: "Quick Start"
linkTitle: "Quick Start"
date: "2026-12-15"
type: docs
weight: 3
---

This guide connects Open WebUI to a running OneLLM deployment. Complete [Requirements]({{% relref "platform_services/onellm/integrations/open_webui/requirements.md" %}}) first. Installation is covered in the [Open WebUI catalog entry]({{% relref "platform_services/oneks/catalog/open_webui.md" %}}).

## Step 1: Sign In to Open WebUI

Open `http://<OPEN_WEBUI_ADDRESS>` using the external Service address shown in the catalog installation procedure. You can find the value for `<OPEN_WEBUI_ADDRESS>` with the following kubectl command in the `EXTERNAL_IP` column:

```shell
kubectl get pods,services,pvc -n openwebui
```

On a fresh installation with no accounts, create the initial account. The first account becomes the administrator. For an existing installation, sign in with an Open WebUI administrator account. See [Open WebUI roles](https://docs.openwebui.com/features/authentication-access/rbac/roles/) for account setup.

## Step 2: Record the OneLLM Endpoint

In Sunstone, open **OneLLM -> Deployments** and select a deployment in `RUNNING` state. Find the OneLLM **Endpoint** in the **Info** tab. Confirm that it answers a [direct inference request]({{% relref "platform_services/onellm/getting_started/quick_start.md#send-an-inference-request" %}}).

## Step 3: Add the Connection

As an Open WebUI administrator, open **Settings -> Connections** in the administration area (lower left). Under **Manage OpenAI API Connections**, click **+** to add a connection and use **Chat Completions** as the API type.

{{< image path="/images/onellm/open_webui/admin_connections.png"
alt="Open WebUI administrator Connections page with the add-connection control and a OneLLM endpoint" align="center" width="90%" mb="20px" >}}

Configure the connection as follows:

| **Setting** | **Value** |
| --- | --- |
| URL | The OneLLM **Endpoint** URL with `/v1` appended once, preserving any existing path. |
| Auth | **None** for the default OneLLM endpoint without authentication. **Bearer** with a placeholder such as `dummy` also works for the default OneLLM endpoint without authentication. Use **Bearer** and the OneLLM endpoint's API key if authentication is required. |
| API Type | **Chat Completions**. |
| Advanced -> Provider | **Default** for OneLLM's OpenAI-compatible chat API. |
| Advanced -> Model IDs | Leave empty to discover models from the OneLLM endpoint. |
| Advanced -> Prefix ID | Leave empty. |

Click **Verify Connection**, then save the connection and any remaining changes on the Connections page. Leave **Model IDs** empty for automatic discovery. The screenshot shows **Bearer** authentication with a masked key.

{{< image path="/images/onellm/open_webui/onellm_connection.png"
alt="Direct OneLLM connection with the full endpoint path, Chat Completions, Default provider, and empty Model IDs for automatic discovery" align="center" width="90%" mb="20px" >}}

Open WebUI adds `/chat/completions` to the URL when sending a prompt. Enter the API base through `/v1`, without `/chat/completions`. Select the model ID advertised by the OneLLM endpoint.

**Verify Connection** retrieves the model list from the OneLLM endpoint at `/v1/models`. See the [Open WebUI OpenAI-compatible connection guide](https://docs.openwebui.com/getting-started/quick-start/connect-a-provider/starting-with-openai-compatible/).

### Disable Builtin Tools

It is also necessary to disable the Builtin Tools for the chosen model in order for the web chat to function. The Builtin Tools extend the LLM's capabilities to include tasks such as web search, web retrieval and chat history. However, these capabilities require special configuration of the vLLM engine on deployment that are not covered in this quick-start guide. 

In the Open WebUI interface, go to **Settings -> Models**, choose your newly added model and open the **Features** section. Disable the **Builtin Tools** option:

{{< image path="/images/onellm/open_webui/webui_disable_builtin_tools.png"
alt="Disable Builtin Tools for the OneLLM model." align="center" width="90%" mb="20px" >}}

## Step 4: Send a Prompt

1. Return to the chat interface and start a new chat.
2. Open the model selector and select the model ID from your OneLLM endpoint.
3. Send a short prompt, such as `What is OpenNebula?`.
4. Confirm that an answer appears.

{{< image path="/images/onellm/open_webui/chat_response.png"
alt="Successful Open WebUI chat response from the OneLLM model onellm-118" align="center" width="90%" mb="20px" >}}

The prompt travels through the Open WebUI server to the selected OneLLM deployment.

## Next Steps

Use [Operations]({{% relref "platform_services/onellm/integrations/open_webui/operations.md" %}}) to chat with models and manage connections. If a connection or prompt fails, see [Troubleshooting]({{% relref "platform_services/onellm/integrations/open_webui/troubleshooting.md" %}}).
