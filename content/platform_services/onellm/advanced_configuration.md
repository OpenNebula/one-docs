---
title: "Advanced Configuration"
linkTitle: "Advanced Configuration"
date: "2026-12-01"
description: "Customize generated manifests and understand shared model cache behavior."
type: docs
weight: 5
---

Use advanced configuration when you need Kubernetes settings beyond the standard deployment form. Start with the generated manifest so that the custom workload retains the identities and integrations OneLLM needs to manage it.

## How the Manifest Is Generated

OneLLM combines the registered Model, selected orchestrator and inference engine, and deployment capacity into a YAML manifest. KServe supplies the serving and cache resources, routing, and worker selection. vLLM supplies the runtime image, command, arguments, and environment. The CPU or GPU choice also changes the runtime configuration.

The generated KServe manifest contains a `LocalModelNamespaceCache` and an `LLMInferenceService`. Cache credentials are managed separately; the generated serving manifest does not embed the Hugging Face token.

## Edit Before Creation

In the Sunstone deployment wizard, complete **General** and **Configuration**, then open **Advanced Configuration**. Enable **Enable advanced YAML configuration** to request a preview and edit its YAML.

If you change earlier form settings after generating a preview, regenerate the manifest before submitting. Sunstone invalidates an outdated preview. When advanced YAML is disabled, OneLLM generates the manifest from the form settings during creation.

The CLI's interactive creation workflow also offers to open the generated manifest in an editor before submission.

For file-based creation, use `--dry` to prepare a complete creation document without allocating a deployment:

```shell
onellm create deployment --file deployment.yaml --dry --output prepared-deployment.yaml
```

The output contains the structured deployment settings and a `manifest` YAML string. Edit that string and submit the resulting document with `onellm create deployment --file prepared-deployment.yaml`. Preview still requires an accessible Model and an eligible Cluster.

Alternatively, keep the deployment settings and the Kubernetes manifest in separate files:

```shell
onellm create deployment --file deployment.yaml --manifest manifest.yaml
```

The `--manifest` option requires `--file`. Supply the custom manifest either inside the creation document or in the separate manifest file. A supplied manifest is used for deployment instead of regenerating its workload settings from the structured fields.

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

After creation, open **OneLLM -> Deployments**, select the deployment, and open **Manifest**. To export the saved YAML from the CLI, run:

```shell
onellm show deployment <DEPLOYMENT_ID> --manifest > manifest.yaml
```

This is the saved deployment manifest, not a live export of every Kubernetes resource or its status. The manifest cannot be changed through a deployment metadata update. Create a new deployment to use a revised configuration.

## Shared Model Caches

On a given Cluster, OneLLM identifies a shared cache by the resolved model artifact URI. Deployments using the same URI reuse that cache, including registrations that resolve to the same repository and commit. A different resolved revision uses a different cache identity. Caches are separate on different Clusters.

OneLLM creates the shared cache and its credential resources if they do not exist. It does not replace existing cache credentials as part of another deployment. If supplied credentials differ from the existing cache credentials, deployment fails and asks the operator to resolve the mismatch.

Deleting an individual deployment leaves the shared cache and credentials in place so other deployments can continue to use them. Removing a Model registration also does not purge the cache. Plan cache capacity and retained storage as an operator responsibility; use the OneLLM Ready `localModelCacheSize` setting described in [Prerequisites and Setup]({{% relref "platform_services/onellm/setup.md#install-onellm-ready" %}}).

Before removing the Cluster, delete all Model Deployments that reference it. This dependency check also applies to forced Cluster deletion and database-only Cluster recovery.
