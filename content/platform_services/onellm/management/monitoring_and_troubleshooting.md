---
title: "Monitoring and Troubleshooting"
linkTitle: "Monitoring and Troubleshooting"
date: "2026-12-03"
description:
type: docs
weight: 4
---

OneLLM follows Model Deployment progress through lifecycle operations and events from the OneKS Cluster monitor
## Model Deployment States

<div class="row align-items-start g-4 mb-4">
<div class="col-12 col-lg-6">

{{< image path="/images/onellm/diagrams/onellm_lcm.png" alt="Model Deployment lifecycle and recovery transitions" align="center" width="100%" border="false" roundBorder="false" shadow="false" >}}

</div>
<div class="col-12 col-lg-6">

| **State** | **Description** |
| --- | --- |
| `PENDING` | OneLLM has created the deployment record. |
| `DEPLOYING` | OneLLM is applying the serving resources or waiting for the Cluster monitor to report readiness. |
| `RUNNING` | The monitor has reported readiness and supplied the inference URL. |
| `DEPLOYING_FAILURE` | Deployment failed, or the monitor reported a failure while the workload was running. |
| `DELETING` | OneLLM is removing the serving resources or waiting for the monitor to confirm deletion. |
| `DELETING_FAILURE` | The deletion operation failed. Check the recorded error before retrying. |
| `DONE` | Cleanup is complete. OneLLM removes the deployment record. |

</div>
</div>

## Model Deployment Status and Logs

For service startup errors or failures affecting several deployments, check the [OneKS service logs]({{% relref "platform_services/oneks/management/monitoring_and_troubleshooting.md#troubleshooting-logs" %}}).

{{< tabpane text=true right=false >}}
{{% tab header="**Interfaces**:" disabled=true /%}}

{{% tab header="Sunstone" %}}

From **OneLLM -> Deployments**, open the deployment. In the **Info** tab, check its state, any recorded error, and the inference **Endpoint** when available:

{{< image path="/images/onellm/light/deployment_info.png"
          pathDark="/images/onellm/dark/deployment_info.png"
alt="Model Deployment Info tab showing its state and inference Endpoint" align="center" width="90%" mb="20px" >}}

Then, open the **Logs** tab to inspect lifecycle progress and errors:

{{< image path="/images/onellm/light/deployment_logs.png"
          pathDark="/images/onellm/dark/deployment_logs.png"
alt="Model Deployment Logs tab showing provisioning progress and the transition to RUNNING" align="center" width="90%" mb="20px" >}}

{{% /tab %}}
{{% tab header="CLI" %}}

Find the deployment ID with `onellm list deployments`. Then use `onellm logs deployment` to read its lifecycle logs. This example uses deployment ID `48`:

```shell
onellm logs deployment 48
Fri Dec 04 12:17:49 2026 [I][MDP]: Starting Model Deployment provisioning
Fri Dec 04 12:17:49 2026 [I][MDP]: Deployment 48 changed state from PENDING to DEPLOYING
Fri Dec 04 12:17:49 2026 [I][MDP]: Deploying model 47: orchestrator=kserve, engine=vllm
Fri Dec 04 12:17:49 2026 [I][MDP]: Waiting for inference readiness
Fri Dec 04 12:17:50 2026 [I][MDP]: Deployment 48 changed state from DEPLOYING to RUNNING
```

Add `--all` to read the full log history and `--follow` to keep polling for new entries. Combine them to follow progress from the beginning:

```shell
onellm logs deployment 48 --all --follow
```

{{% /tab %}}
{{% tab header="API" %}}

Use the following request to retrieve the deployment's lifecycle logs. This example uses deployment ID `48`:

```shell
curl -u "$(cat /var/lib/one/.one/one_auth)" \
  http://127.0.0.1:10780/api/v1/model-deployments/48/logs
```

The response contains log entries in `lines` and pagination details in `meta`. Add `?all=true` to retrieve the full log history. For further details about the API, see the [OneLLM REST API Reference]({{% relref "platform_services/onellm/references/onellm_api.md" %}}).

{{% /tab %}}
{{< /tabpane >}}

## Troubleshooting

### Model registration fails

Check the selected source's configuration, model reference, and access requirements. If authentication is required, verify that the supplied credentials grant access to the Model. Registration resolves model metadata from the OpenNebula Front-end, so test connectivity to the source from the Front-end. 

See [Model Sources]({{% relref "platform_services/onellm/references/model_sources.md" %}}) for source-specific settings and requirements.

### The Kubernetes Cluster Does not Appear in the Model Deployment Creation List

Verify that the user can access the Cluster and that it meets these requirements:

* The Cluster is `RUNNING` and its monitor is enabled.
* The **OneLLM Ready** application has finished installing successfully.
* At least one node group of the OneLLM family is running, contains worker VMs, and reports ready.

OneLLM checks these conditions during preview and creation. For more details, see [Basic Configuration section]({{% relref "platform_services/onellm/getting_started/basic_configuration.md" %}}).

### The Deployment Stays in `DEPLOYING` or Enters `DEPLOYING_FAILURE`

If the deployment remains in `DEPLOYING` or enters `DEPLOYING_FAILURE`, retrieve the Cluster's [kubeconfig]({{% relref "platform_services/oneks/getting_started/quick_start.md#retrieve-the-kubeconfig" %}}) and inspect the resources created by the orchestrator. Use the saved **Manifest** to identify their kinds, names, and namespaces. See [Deployment Orchestrators]({{% relref "platform_services/onellm/references/deployment_orchestrators.md" %}}) and [Deployment Engines]({{% relref "platform_services/onellm/references/deployment_engines.md" %}}) for component-specific requirements.

```shell
export KUBECONFIG=./kubeconfig
kubectl get pods --all-namespaces -o wide
kubectl get events --all-namespaces --sort-by=.metadata.creationTimestamp
```

| **Symptom** | **What to check** |
| --- | --- |
| A Pod stays `Pending` | Inspect its scheduling events. Check whether a matching worker has enough CPU, memory, GPUs, and storage. |
| A GPU workload fails to start | Check that the worker VM has the GPU, Kubernetes advertises the required GPU resource, and the drivers and runtime meet the selected engine's requirements. |
| The runtime image cannot be pulled | Check the image name and the worker's access to the container registry. |
| Model files fail to download | Inspect the model retrieval logs and any cache or downloader resources used by the selected orchestrator. Check access to the source, credentials, and available storage. |
| OneLLM reports a shared cache credential conflict | If the deployment uses a shared cache, compare the Model credentials with the existing cache credentials. Review the selected orchestrator's cache reuse rules before changing shared credentials. |
| The inference container restarts | Identify the inference container in the workload and inspect its logs for model-loading errors, memory exhaustion, or invalid engine settings. Check compatibility with the selected engine. Use `kubectl logs --previous` for the previous container instance. |
| The serving resource is ready but OneLLM still shows `DEPLOYING` | Check that the Cluster monitor can reach the OneKS service. If you customized the manifest, verify the serving resource name, namespace, and monitoring metadata. |

### The Inference URL is Unreachable

Test the URL shown in the deployment details **from the network where the application runs**. `RUNNING` reflects readiness reported by the Cluster monitor. Inspect the endpoint and any Service, gateway, or routing resources used by the selected orchestrator. Check DNS, firewall rules, and any authentication requirements configured for the endpoint.
