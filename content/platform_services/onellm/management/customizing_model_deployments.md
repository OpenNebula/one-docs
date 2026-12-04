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

When you supply custom YAML, OneLLM uses it in full. You still need to provide the Model, target Cluster, orchestrator, engine, and resource settings. Keep those settings consistent with the YAML you submit. A manifest can contain multiple YAML documents separated by `---`.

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

For further details about the API, see the [OneKS REST API Reference]({{% relref "platform_services/oneks/references/oneks_api.md" %}}).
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

For further details about the API, see the [OneKS REST API Reference]({{% relref "platform_services/oneks/references/oneks_api.md" %}}).
{{% /tab %}}

{{< /tabpane >}}


## Customize the Workload

For example, to enable debug logging in vLLM, find the `main` container under the `LLMInferenceService`'s `spec.template.containers`. Change the existing `VLLM_LOGGING_LEVEL` entry from `INFO` to `DEBUG`:

```yaml
env:
  - name: VLLM_LOGGING_LEVEL
    value: DEBUG
```

Merge this change into the generated container configuration, keeping the other environment entries, command, and arguments. For GPU memory utilization, use the standard setting described in [Deployment Engines]({{% relref "platform_services/onellm/references/deployment_engines.md#vllm" %}}).

### Preserve Managed Identities

When editing the generated YAML:

* Keep exactly one `LLMInferenceService` named `onellm-$ONEKS_DEPLOYMENT_ID` in `onellm-system`. OneLLM replaces `$ONEKS_DEPLOYMENT_ID` with the assigned ID during creation.
* Preserve the generated model URI, cache and ServiceAccount references, worker selection, gateway reference, and monitoring metadata. OneLLM manages the shared cache credentials separately.
* Manage the cleanup of any additional Kubernetes resources you add. OneLLM's deletion workflow targets the serving resource by its generated name.

Preview checks access to the selected Model and whether the Cluster is eligible. YAML validation checks syntax; Kubernetes admission and workload readiness are evaluated during deployment. After submitting custom YAML, follow the deployment until it reaches `RUNNING`. See [Monitoring and Troubleshooting]({{% relref "platform_services/onellm/management/monitoring_and_troubleshooting.md" %}}) if it fails.

## Shared Model Caches

On a given Cluster, OneLLM identifies a shared cache by the resolved model artifact URI. Deployments using the same URI reuse that cache, including registrations that resolve to the same repository and commit. A different resolved revision uses a different cache identity. Caches are separate on different Clusters.

OneLLM creates the shared cache and its credential resources if they do not exist. It does not replace existing cache credentials as part of another deployment. If supplied credentials differ from the existing cache credentials, deployment fails and asks the operator to resolve the mismatch.

Deleting an individual deployment leaves the shared cache and credentials in place so other deployments can continue to use them. Removing a Model registration also does not purge the cache. Plan cache capacity and retained storage as an operator responsibility; use the OneLLM Ready `localModelCacheSize` setting described in [Basic Configuration]({{% relref "platform_services/onellm/getting_started/basic_configuration.md#install-onellm-ready" %}}).

Before removing the Cluster, delete all Model Deployments that reference it. This dependency check also applies to forced Cluster deletion and database-only Cluster recovery.
