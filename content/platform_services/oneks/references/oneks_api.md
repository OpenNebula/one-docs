---
title: "REST API Reference"
linkTitle: "API"
date: "2026-05-12"
description:
categories:
tags:
weight: "1"
type: swagger
---

The OpenNebula OneKS API manages Kubernetes infrastructure, managed applications, and OneLLM Models and Model Deployments. It provides Cluster and node-group lifecycle operations, model registration, manifest previews, and independent model deployment on prepared Clusters. OneLLM uses the same service and authentication as OneKS.

This reference is intended for developers and integrators. For command-line workflows, see the [OneKS CLI]({{% relref "platform_services/oneks/references/oneks_cli.md" %}}). For model registration, prerequisites, and serving workflows, see [OneLLM]({{% relref "platform_services/onellm/overview.md" %}}).

## API Authentication

User authentication is based on [HTTP Basic access authentication](http://tools.ietf.org/html/rfc1945#section-11). The required credentials are the username and password.

```shell
curl -u "username:password" http://oneks.example.server:10780/api/v1/clusters
```

By default, the OneKS API listens at `http://localhost:10780`. Customize this value along with other API service settings in `/etc/one/oneks-server.conf`. For more information, see [OneKS Configuration]({{% relref "platform_services/oneks/management/configuration.md" %}}).

## API Methods

{{< tabpane text=true right=false >}}
{{% tab header="**API versions**:" disabled=true /%}}
{{% tab header="v1"%}}

> **Base URL**: *http://oneks.example.server:10780/api/v1*

{{< swaggerui src="openapi/oneks_v1.json?" >}}

{{% /tab %}}
{{< /tabpane >}}