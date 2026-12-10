---
title: "Customizing Deployments"
linkTitle: "Customizing Deployments"
date: "2026-12-01"
description:
type: docs
aliases:
  - "/platform_services/onellm/advanced_configuration/"
  - "/platform_services/onellm/references/customizing_model_deployments/"
weight: 3
---

OneLLM generates a Kubernetes manifest from the selected Model, orchestrator, inference engine, and resource settings. Edit the generated YAML during creation to customize Model Deployment settings beyond the options available in the standard form.

{{< alert title="Warning" type="warning" >}}
Changing internal resource names, namespaces, or labels may prevent OneLLM from managing the Model Deployment correctly. The generated manifest contains identities and references that the selected orchestrator and Cluster monitor use to locate the serving resources and track their lifecycle. Changing them can cause deployment errors, prevent readiness or deletion from being reported, or leave Kubernetes resources behind when the deployment is deleted.
{{< /alert >}}

{{< alert title="Note" type="info" >}}
If the selected orchestrator uses shared model caches, preserve the generated cache and credential references when editing the manifest. These resources are managed separately from the serving workload. For KServe cache reuse and credential handling, see [Shared Model Caches]({{% relref "platform_services/onellm/references/deployment_orchestrators.md#shared-model-caches" %}}).
{{< /alert >}}

## Edit the Manifest Before Creation

{{< tabpane text=true right=false >}}
{{% tab header="**Interfaces**:" disabled=true /%}}

{{% tab header="Sunstone"%}}
In the deployment wizard, complete **General** and **Configuration**, then open **Advanced Configuration**. Turn on **Enable advanced YAML configuration** to generate the manifest, and edit the YAML in **Manifest**:

{{< image path="/images/onellm/light/edit_deployment_manifest.png"
          pathDark="/images/onellm/dark/edit_deployment_manifest.png"
alt="Advanced Configuration step with the generated deployment manifest open for editing" align="center" width="90%" mb="20px" >}}

Click **Finish** to create the deployment with the edited YAML.

{{% /tab %}}

{{% tab header="CLI"%}}

Use `onellm create deployment` and complete the prompts as described in [Create a Model Deployment]({{% relref "platform_services/onellm/management/model_deployments_management.md#create-a-model-deployment" %}}):

```shell
onellm create deployment
```

At the **Advanced Configuration** prompt, answer `y` to edit the generated YAML:

```text
ADVANCED CONFIGURATION
OneLLM generates the Kubernetes manifest from the settings above.
Edit the generated YAML for advanced or custom configuration? [y/N] y
```

The CLI opens the manifest in your editor. Save and close it to submit the deployment.

To prepare a deployment and submit it later, use `--dry` to save the creation settings and generated YAML in one file:

```shell
onellm create deployment --dry --output deployment.yaml
```

Edit the `manifest` field in `deployment.yaml`, then submit the file:

```shell
onellm create deployment --file deployment.yaml
```

If you keep the Kubernetes YAML in a separate file, supply it with `--manifest`. It takes precedence over the `manifest` field in the creation file:

```shell
onellm create deployment --file deployment.yaml --manifest manifest.yaml
```
{{% /tab %}}

{{% tab header="API"%}}

Save the deployment settings in `deployment.json`. This example uses Model ID `47` and Cluster ID `23`; replace them with the IDs from your environment:

```json
{
  "name": "model-deployment-example",
  "model_id": 47,
  "cluster_id": 23,
  "orchestrator": {
    "type": "kserve"
  },
  "engine": {
    "type": "vllm"
  },
  "roles": {
    "main": {
      "replicas": 1,
      "resources": {
        "cpu": 2,
        "memory": "8Gi",
        "gpu": 1
      }
    }
  }
}
```

Send these settings without a `manifest` field to the preview endpoint. The following command saves the returned YAML as `manifest.yaml`:

```shell
curl -u "$(cat /var/lib/one/.one/one_auth)" \
  -X POST http://127.0.0.1:10780/api/v1/model-deployments/preview \
  -H "Content-Type: application/json" \
  --data-binary @deployment.json \
  | jq -r '.manifest' > manifest.yaml
```

Edit `manifest.yaml`, then combine it with the same deployment settings and submit the result. `jq --rawfile` encodes the YAML as the required `manifest` string:

```shell
jq --rawfile manifest manifest.yaml '. + {manifest: $manifest}' deployment.json > prepared-deployment.json
curl -u "$(cat /var/lib/one/.one/one_auth)" \
  -X POST http://127.0.0.1:10780/api/v1/model-deployments \
  -H "Content-Type: application/json" \
  --data-binary @prepared-deployment.json
```

For further details about the API, see the [OneLLM REST API Reference]({{% relref "platform_services/onellm/references/onellm_api.md" %}}).
{{% /tab %}}

{{< /tabpane >}}

## View the Saved Manifest

The saved YAML records the submitted configuration. Check Kubernetes for live resource status. To change the manifest, create a new Model Deployment with the revised YAML.

{{< tabpane text=true right=false >}}
{{% tab header="**Interfaces**:" disabled=true /%}}

{{% tab header="Sunstone"%}}
From **OneLLM -> Deployments**, open the deployment and select the **Manifest** tab:

{{< image path="/images/onellm/light/deployment_manifest.png"
          pathDark="/images/onellm/dark/deployment_manifest.png"
alt="Model Deployment Manifest tab showing the saved Kubernetes YAML" align="center" width="90%" mb="20px" >}}
{{% /tab %}}

{{% tab header="CLI"%}}

Find the deployment ID with `onellm list deployments`, then use `onellm show deployment --manifest` to display the saved YAML. This example uses deployment ID `48`:

```shell
onellm show deployment 48 --manifest
```

To export it to a file, redirect the output:

```shell
onellm show deployment 48 --manifest > manifest.yaml
```
{{% /tab %}}

{{% tab header="API"%}}

Retrieve the deployment document to inspect its saved manifest. This example uses deployment ID `48`:

```shell
curl -u "$(cat /var/lib/one/.one/one_auth)" \
  http://127.0.0.1:10780/api/v1/model-deployments/48
```

The YAML is stored in `DOCUMENT.TEMPLATE.MODEL_DEPLOYMENT_BODY.manifest`. To export it to a file:

```shell
curl -u "$(cat /var/lib/one/.one/one_auth)" \
  http://127.0.0.1:10780/api/v1/model-deployments/48 \
  | jq -r '.DOCUMENT.TEMPLATE.MODEL_DEPLOYMENT_BODY.manifest' > manifest.yaml
```

For further details about the API, see the [OneLLM REST API Reference]({{% relref "platform_services/onellm/references/onellm_api.md" %}}).
{{% /tab %}}

{{< /tabpane >}}
