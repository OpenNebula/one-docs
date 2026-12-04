---
title: "Customizing Model Deployments"
linkTitle: "Customizing Model Deployments"
date: "2026-12-01"
description:
type: docs
aliases: ["/platform_services/onellm/advanced_configuration/"]
weight: 3
---

Use advanced configuration when you need Kubernetes settings beyond the standard deployment form. Start with the generated manifest so that the custom workload retains the identities and integrations OneLLM needs to manage it.

## Raw Kubernetes YAML

The `manifest` field contains the raw Kubernetes YAML used for a deployment. It can contain several YAML documents separated by `---`. In a YAML creation file it is a multiline string; in an API request it is a JSON string containing the YAML. A standalone manifest file is also supported by the CLI's `--manifest` option.

The structured deployment settings remain required even when you supply raw YAML. OneLLM uses them to identify the Model and target Cluster and to validate the selected engine, orchestrator, and capacity. A supplied manifest is retained instead of being regenerated from those settings. Keep the workload's YAML and structured resource settings consistent so that the deployment details describe what you intend to run.

Customization is optional and happens before creation. To change the serving configuration of an existing deployment, create another deployment with the revised settings and remove the previous one when appropriate.

## How the Manifest Is Generated

OneLLM combines the registered Model, selected orchestrator and inference engine, and deployment capacity into a YAML manifest. KServe supplies the serving and cache resources, routing, and worker selection. vLLM supplies the runtime image, command, arguments, and environment. The CPU or GPU choice also changes the runtime configuration.

The generated KServe manifest contains a `LocalModelNamespaceCache` and an `LLMInferenceService`. Cache credentials are managed separately; the generated serving manifest does not embed the Hugging Face token.

## Edit Before Creation

{{< tabpane text=true right=false >}}
{{% tab header="**Interfaces**:" disabled=true /%}}

{{% tab header="Sunstone"%}}
In the Sunstone deployment wizard, complete **General** and **Configuration**, then open **Advanced Configuration**. Enable **Enable advanced YAML configuration** to request a preview and edit its YAML.

If you change earlier form settings after generating a preview, regenerate the manifest before submitting. Sunstone invalidates an outdated preview. When advanced YAML is disabled, OneLLM generates the manifest from the form settings during creation.

> **Sunstone screenshot placeholder:** Advanced Configuration step with advanced YAML enabled and the generated manifest open for editing.
{{% /tab %}}

{{% tab header="CLI"%}}
Starting from a registered Model and a prepared OneKS Cluster, find their IDs with `onellm list models` and `oneks list clusters`. Then use `onellm create deployment` and complete the interactive form, choosing to edit the generated YAML. This example uses Model ID `12` and Cluster ID `7`.

```shell
onellm create deployment
> Deployment name: example-inference
> Description (optional): Small model for inference testing
> Select a Model:
    0: smollm2-135m-instruct (ID: 12)
    Select an option by number: 0
> Select an engine:
    0: vllm
    Select an option by number: 0
> Select an orchestrator:
    0: kserve
    Select an option by number: 0

DEPLOYMENT LOCATION
> Select a K8s Cluster:
    0: inference-cluster (ID: 7)
    Select an option by number: 0

DEPLOYMENT CAPACITY
There are some parameters that require user input.
  * (cpu) CPU [type: number]
    Enter a number: 4
  * (memory) Memory (Kubernetes quantity, e.g. 16Gi) [type: string]
    16Gi
  * (gpu) GPUs (non-negative integer) [type: number]
    Enter a number: 0

ENGINE
There are some parameters that require user input.
  * (gpu_memory_utilization) Fraction of GPU memory to be used for the model executor, between 0 and 1. [type: number]
    Enter a number (0 to 1):

ADVANCED CONFIGURATION
OneLLM generates the Kubernetes manifest from the settings above.
Edit the generated YAML for advanced or custom configuration? [y/N] y
```

The CLI opens the generated manifest in your editor. Save and close it to submit the deployment. Creation then returns:

```text
ID: 42
```

To prepare a creation document without allocating the deployment, run `onellm create deployment --dry --output prepared-deployment.yaml` and complete the form. The file contains the settings and generated `manifest` string. Preview requires access to the selected Model and an eligible Cluster.

Alternatively, use `--file deployment.json` to provide a JSON document using the request fields described in the [OneKS REST API Reference]({{% relref "platform_services/oneks/references/oneks_api.md" %}}). You can include the edited YAML in its `manifest` string or supply it separately with `--manifest manifest.yaml` alongside `--file`.
{{% /tab %}}

{{% tab header="API"%}}
Use the following request to generate a Kubernetes manifest before creating a Model Deployment:

```shell
curl -u "$(cat /var/lib/one/.one/one_auth)" \
  -X POST \
  http://127.0.0.1:10780/api/v1/model-deployments/preview \
  -H "Content-Type: application/json" \
  -d '{
    "name": "example-inference",
    "model_id": 12,
    "cluster_id": 7,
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
          "cpu": 4,
          "memory": "16Gi",
          "gpu": 0
        }
      }
    }
  }'
```

The response contains the generated YAML in `manifest`. Save the creation settings above as `deployment.json` and the edited YAML as `manifest.yaml`, then combine and submit them:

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

## Customize Runtime Settings

Start with a preview for the exact Model, Cluster, engine, and resource settings you intend to use. Edit only the workload fields you need. For example, to increase vLLM logging detail, locate the `main` container under the `LLMInferenceService`'s `spec.template.containers` and change its existing environment entry:

```yaml
env:
  - name: VLLM_LOGGING_LEVEL
    value: DEBUG
```

This is an excerpt to merge into the generated container configuration. Preserve its other environment entries, command, arguments, and model/cache integration. Review any new runtime arguments together with the generated command, since that command starts `vllm serve` and handles the runtime TLS settings.

For GPU memory utilization, prefer the supported `engine.gpu_memory_utilization` field described in [vLLM]({{% relref "platform_services/onellm/management/model_deployment_lifecycle_management.md#vllm" %}}) when generating the manifest. Replacing the complete YAML is useful for settings outside the standard form, but also makes the supplied workload configuration your responsibility.

## Validation and Preview Limits

Preview requires access to the selected Model and an eligible Cluster, even though it does not allocate a Model Deployment. It returns YAML with `$ONEKS_DEPLOYMENT_ID` placeholders; OneLLM substitutes the allocated ID during creation. Keep those placeholders in the prepared file.

YAML validation checks syntax and rejects object tags. It does not submit the workload to Kubernetes or verify model compatibility, available worker resources, admission policies, image availability, or inference readiness. Further serving-resource and cache checks run when the orchestrator applies the manifest. Follow the new deployment through its lifecycle after submitting customized YAML.

## Preserve Managed Identities

Custom YAML can change container arguments, environment variables, resource requests, and other workload settings. These changes can affect scheduling, model loading, serving behavior, and readiness. OneLLM checks YAML syntax, but that does not establish that the resources will be accepted by Kubernetes or run successfully.

Preserve the following parts of the generated manifest:

* The single `LLMInferenceService`, named `onellm-$ONEKS_DEPLOYMENT_ID` in `onellm-system` before creation. OneLLM substitutes the allocated deployment ID.
* The model URI, cache identity, and cache ServiceAccount relationship for the selected Model.
* The worker-selection and local-model-cache integration, and the shared gateway reference.
* Labels, annotations, and finalizers used for lifecycle monitoring. OneLLM adds its deployment label and monitor finalizer to the serving resource when applying it.

OneLLM requires exactly one `LLMInferenceService` when applying the manifest. If a shared cache definition is present, it must match the selected Model's URI and expected cache name, namespace, and ServiceAccount. The deployment manifest cannot overwrite the shared cache's Secret or ServiceAccount.

{{< alert title="Warning" type="warning" >}}
Changing managed names, namespaces, model identities, routing, or monitoring metadata can prevent readiness reporting or normal deletion. Adding extra Kubernetes resources does not make them part of OneLLM's normal serving-resource cleanup. Keep responsibility for any additional resources with the Cluster operator.
{{< /alert >}}

## View the Saved Manifest

{{< tabpane text=true right=false >}}
{{% tab header="**Interfaces**:" disabled=true /%}}

{{% tab header="Sunstone"%}}
After creation, open **OneLLM -> Deployments**, select the deployment, and open **Manifest**.

> **Sunstone screenshot placeholder:** Deployment Manifest tab showing the saved Kubernetes YAML.
{{% /tab %}}

{{% tab header="CLI"%}}
Find the deployment ID with `onellm list deployments`. Then use `onellm show deployment --manifest` to inspect its saved Kubernetes YAML. This example uses deployment ID `42`.

```shell
onellm show deployment 42 --manifest
...
apiVersion: serving.kserve.io/v1alpha2
kind: LLMInferenceService
metadata:
  name: "onellm-42"
  namespace: onellm-system
...
```

To save the manifest for later inspection, redirect the output to a file:

```shell
onellm show deployment 42 --manifest > manifest.yaml
```
{{% /tab %}}

{{% tab header="API"%}}
Use the following request to retrieve a Model Deployment and its saved manifest:

```shell
curl -u "$(cat /var/lib/one/.one/one_auth)" \
  http://127.0.0.1:10780/api/v1/model-deployments/42
```

The saved manifest is included in the deployment document; this request does not export live Kubernetes status.

For further details about the API, see the [OneKS REST API Reference]({{% relref "platform_services/oneks/references/oneks_api.md" %}}).
{{% /tab %}}

{{< /tabpane >}}

This is the saved deployment manifest, not a live export of every Kubernetes resource or its status. The manifest cannot be changed through a deployment metadata update. Create a new deployment to use a revised configuration.

## Shared Model Caches

On a given Cluster, OneLLM identifies a shared cache by the resolved model artifact URI. Deployments using the same URI reuse that cache, including registrations that resolve to the same repository and commit. A different resolved revision uses a different cache identity. Caches are separate on different Clusters.

OneLLM creates the shared cache and its credential resources if they do not exist. It does not replace existing cache credentials as part of another deployment. If supplied credentials differ from the existing cache credentials, deployment fails and asks the operator to resolve the mismatch.

Deleting an individual deployment leaves the shared cache and credentials in place so other deployments can continue to use them. Removing a Model registration also does not purge the cache. Plan cache capacity and retained storage as an operator responsibility; use the OneLLM Ready `localModelCacheSize` setting described in [Basic Configuration]({{% relref "platform_services/onellm/getting_started/basic_configuration.md#install-onellm-ready" %}}).

Before removing the Cluster, delete all Model Deployments that reference it. This dependency check also applies to forced Cluster deletion and database-only Cluster recovery.
