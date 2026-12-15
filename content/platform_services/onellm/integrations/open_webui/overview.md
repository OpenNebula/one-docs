---
title: "Overview"
linkTitle: "Overview"
date: "2026-12-15"
type: docs
weight: 1
---

[Open WebUI](https://docs.openwebui.com/) provides a browser chat interface for your OneLLM Model Deployments. Users sign in to Open WebUI, select a model, and send prompts. OneLLM continues to manage the serving workload on the OneKS Cluster.

## How It Works

Requests follow this path: **Browser -> Open WebUI -> OneLLM inference gateway -> Model Deployment**.

Open WebUI uses the OneLLM endpoint and its model identifier.

Open WebUI must be able to reach the OneLLM endpoint. Users' browsers need access to the Open WebUI service. See the [Open WebUI connection guide](https://docs.openwebui.com/getting-started/quick-start/connect-a-provider/) for the provider connection settings.

## What You Configure

The administrator installs Open WebUI from the [OneKS Application Catalog]({{% relref "platform_services/oneks/catalog/open_webui.md" %}}), adds the model connection, and uses the chat interface. These steps do not create a OneLLM Model or Model Deployment. Prepare and test the deployment before connecting it.

## Next Steps

Check [Requirements]({{% relref "platform_services/onellm/integrations/open_webui/requirements.md" %}}), then follow the [Quick Start]({{% relref "platform_services/onellm/integrations/open_webui/quick_start.md" %}}) to connect a deployment and send your first prompt.
