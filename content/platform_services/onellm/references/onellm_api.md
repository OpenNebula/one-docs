---
title: "OneLLM REST API Reference"
cardTitle: "REST API Reference"
linkTitle: "API"
date: "2026-12-03"
description:
type: swagger
weight: 7
---

The OpenNebula OneLLM API manages OneLLM Models and Model Deployments on OneKS Clusters. It uses the same backend (and therefore the same base URL) as OneKS, using the endpoints under the `/models/` and `/model-deployments/` prefixes.

This reference is intended for developers and integrators. For command-line workflows, see the [OneLLM CLI]({{% relref "platform_services/onellm/references/onellm_cli.md" %}}).

## API Authentication

User authentication is based on [HTTP Basic access authentication](http://tools.ietf.org/html/rfc1945#section-11). The required credentials are the username and password.

```shell
curl -u "username:password" http://oneks.example.server:10780/api/v1/clusters
```

By default, the OneKS (OneLLM) API listens at `http://localhost:10780` on the OpenNebula Front-end. Customize this value along with other API service settings in `/etc/one/oneks-server.conf`. For more information, see [OneKS Configuration]({{% relref "platform_services/oneks/management/configuration.md" %}}).

## API Methods

{{< tabpane text=true right=false >}}
{{% tab header="**API versions**:" disabled=true /%}}
{{% tab header="v1"%}}

> **Base URL**: *http://oneks.example.server:10780/api/v1*

{{< swaggerui src="openapi/onellm_v1.json?" >}}

{{% /tab %}}
{{< /tabpane >}}
