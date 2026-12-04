---
title: "Model Deployment Monitoring and Troubleshooting"
linkTitle: "Monitoring and Troubleshooting"
date: "2026-12-03"
description:
type: docs
weight: 3
---

OneLLM follows Model Deployment progress through lifecycle operations and events from the OneKS Cluster monitor. Use the deployment state, recorded error, and lifecycle logs together with Kubernetes resource status to diagnose a failed or stalled deployment.

Model registration has no serving lifecycle: it resolves the source metadata and creates a Model record. The states below apply to Model Deployments.

## Model Deployment States

<div class="row align-items-start g-4 mb-4">
<div class="col-12 col-lg-5">

{{< alert title="Diagram placeholder" type="info" >}}
Model Deployment lifecycle diagram to be added: creation, readiness, runtime failure and recovery, deletion, and failure states.
{{< /alert >}}

</div>
<div class="col-12 col-lg-7">

| **State** | **Description** |
| --- | --- |
| `PENDING` | The deployment record exists and serving-resource deployment has not started yet. |
| `DEPLOYING` | OneLLM is applying the serving resources and waiting for the monitor to confirm inference readiness. |
| `RUNNING` | The monitor has reported inference readiness and supplied the inference URL. |
| `DEPLOYING_FAILURE` | Deployment failed, or the monitor reported a runtime failure after the deployment was running. |
| `DELETING` | OneLLM is removing the serving resources and waiting for monitor confirmation. |
| `DELETING_FAILURE` | Serving-resource deletion failed and requires inspection or recovery. |
| `DONE` | Cleanup completed. OneLLM removes the deployment record as part of completion. |

</div>
</div>

## Lifecycle and Monitoring Rules

| **Situation** | **Behavior** |
| --- | --- |
| Creation | A new record moves from `PENDING` to `DEPLOYING`. Applying the manifest alone does not make it `RUNNING`. |
| Inference readiness | A readiness event completes the deployment wait and records the inference URL. |
| Deployment failure | A failed deployment step or a failure event moves the deployment to `DEPLOYING_FAILURE`. Inspect the error before retrying. |
| Runtime failure | A failure event for a running deployment clears its inference URL and moves it to `DEPLOYING_FAILURE`. |
| Runtime recovery | A new readiness event can restore `RUNNING` and its URL when the runtime has recovered and no lifecycle operation is active. |
| Deletion | A delete request moves the deployment to `DELETING`. OneLLM waits for monitor confirmation before completing cleanup and removing the record. |
| Retry | Retry resumes the failed operation. For a runtime failure with no active operation, it starts a new deployment attempt. |

The monitor must remain able to reach the OneKS service throughout deployment and deletion. A Kubernetes workload may be ready while OneLLM is still waiting for its event. Check both layers before making a manual recovery decision.

See [Model Deployment Lifecycle Management]({{% relref "platform_services/onellm/management/model_deployment_lifecycle_management.md#recovering-a-model-deployment" %}}) for recovery actions and their effects.

## Inspect Status and Lifecycle Logs

{{< tabpane text=true right=false >}}
{{% tab header="**Interfaces**:" disabled=true /%}}

{{% tab header="Sunstone"%}}
Open the deployment in **OneLLM -> Deployments**. Inspect its state, selected Model and Cluster, capacity, and inference URL. Use **Logs** for lifecycle output and **Manifest** to view the saved Kubernetes manifest.

> **Sunstone screenshot placeholder:** Deployment details showing lifecycle state, selected Model and Cluster, capacity, and inference URL.

> **Sunstone screenshot placeholder:** Deployment Logs tab showing lifecycle progress or a failure.
{{% /tab %}}

{{% tab header="CLI"%}}
List the Model Deployments to find the one you want to inspect. Then use its ID with `onellm show deployment` and `onellm logs deployment`. This example uses deployment ID `42`.

```shell
onellm list deployments
 ID OWNER    GROUP    NAME              STATE      MODEL_ID K8SCLUSTER ID REGTIME
 42 oneadmin oneadmin example-inference DEPLOYING        12             7 12/03 10:05:00
```

Inspect the deployment:

```shell
onellm show deployment 42
ONELLM DEPLOYMENT 42 INFORMATION
ID                  : 42
NAME                : example-inference
DESCRIPTION         : Small model for inference testing
USER                : oneadmin
GROUP               : oneadmin
STATE               : DEPLOYING
MODEL ID            : 12
K8S CLUSTER ID      : 7
REGISTRATION TIME   : 12/03 10:05:00
...
```

Follow its lifecycle logs:

```shell
onellm logs deployment 42 --all --follow
Thu Dec 03 10:05:00 2026 [I] [MDP]: Deploying model 12: orchestrator=kserve, engine=vllm
Thu Dec 03 10:05:02 2026 [I] [MDP]: Waiting for inference readiness
```

Omit `--follow` for a single log read. Use `--all` to include the available history.
{{% /tab %}}

{{% tab header="API"%}}
Use the following requests to list Model Deployments, inspect a deployment, and retrieve its lifecycle logs:

```shell
curl -u "$(cat /var/lib/one/.one/one_auth)" \
  http://127.0.0.1:10780/api/v1/model-deployments
```

```shell
curl -u "$(cat /var/lib/one/.one/one_auth)" \
  http://127.0.0.1:10780/api/v1/model-deployments/42
```

```shell
curl -u "$(cat /var/lib/one/.one/one_auth)" \
  http://127.0.0.1:10780/api/v1/model-deployments/42/logs
```

For further details about the API, see the [OneKS REST API Reference]({{% relref "platform_services/oneks/references/oneks_api.md" %}}).
{{% /tab %}}

{{< /tabpane >}}

Lifecycle logs describe OneLLM operations. They do not contain all container output or Kubernetes scheduling events. A deployment log may be unavailable before its log file has been created.

OneLLM shares the OneKS service logs on the Front-end:

```default
/var/log/one/oneks.log
/var/log/one/oneks.error
```

For startup failures, configuration loading errors, or failures affecting several deployments, consult those logs and the `opennebula-ks.service` journal. See [OneKS Troubleshooting Logs]({{% relref "platform_services/oneks/management/monitoring_and_troubleshooting.md#troubleshooting-logs" %}}).

## Registration Fails

Check the source repository and revision, the Front-end's access to Hugging Face, and any required token or gated-repository approval. Registration resolves model metadata from the Front-end before storing the Model. Worker connectivity is a separate requirement used later when downloading the files.

A successful registration does not establish runtime compatibility or sufficient worker capacity. See [Model Sources]({{% relref "platform_services/onellm/references/model_sources.md" %}}) and [Deployment Engines]({{% relref "platform_services/onellm/references/deployment_engines.md" %}}).

## Cluster Is Missing or Rejected

Confirm that the user can access the Cluster and that it satisfies [Basic Configuration]({{% relref "platform_services/onellm/getting_started/basic_configuration.md" %}}):

* The Cluster is `RUNNING` and has its monitor enabled.
* OneLLM Ready installation has completed without a failed application entry.
* At least one `onellm` node group is running, contains worker VMs, and is ready.

The deployment selector helps identify suitable Clusters. Preview and creation validate readiness again, so a Cluster that was selectable earlier may be rejected while its workers or applications are changing.

## Deployment Stays in DEPLOYING or Fails

Start with the recorded error and lifecycle log, then inspect the target Cluster. Retrieve its [kubeconfig]({{% relref "platform_services/oneks/getting_started/quick_start.md#retrieve-the-kubeconfig" %}}) and use Kubernetes tools:

```shell
KUBECONFIG=./kubeconfig kubectl get nodes -o wide
KUBECONFIG=./kubeconfig kubectl -n onellm-system get llminferenceservices
KUBECONFIG=./kubeconfig kubectl -n onellm-system describe llminferenceservice onellm-<DEPLOYMENT_ID>
KUBECONFIG=./kubeconfig kubectl -n onellm-system get pods -o wide
KUBECONFIG=./kubeconfig kubectl -n onellm-system get events --sort-by=.metadata.creationTimestamp
```

Inspect the affected Pod after identifying its name:

```shell
KUBECONFIG=./kubeconfig kubectl -n onellm-system describe pod <POD_NAME>
KUBECONFIG=./kubeconfig kubectl -n onellm-system logs <POD_NAME> -c main
```

| **Symptom** | **Checks** |
| --- | --- |
| Pods remain `Pending` | Check available CPU, RAM, GPUs, node selectors, and volume scheduling. Deployment requests must fit a suitable worker. |
| GPU workload cannot start | Check GPU passthrough to the VM, GPU Operator status, the NVIDIA runtime, and GPU resources advertised by Kubernetes. |
| Model files are unavailable | Check cache status, downloader jobs, source access, token permissions, and free worker storage. |
| Runtime restarts or fails to load the Model | Read container output for memory exhaustion, unsupported model configuration, or invalid engine arguments. |
| Image cannot be pulled | Check worker connectivity to the container registry and the selected runtime image. |
| Kubernetes reports readiness but OneLLM keeps waiting | Check the Cluster monitor and its connection to the OneKS service. For customized YAML, check managed identities and monitoring metadata. |
| Shared cache credentials conflict | Review the existing cache and the credentials used for this Model. OneLLM does not overwrite shared credentials when another deployment reuses a cache. |

For cache and downloader status:

```shell
KUBECONFIG=./kubeconfig kubectl -n onellm-system get localmodelnamespacecaches
KUBECONFIG=./kubeconfig kubectl -n kserve-localmodel-jobs get jobs,pods
```

Select the affected cache or downloader Pod and inspect its description, events, and logs. See [Shared Model Caches]({{% relref "platform_services/onellm/references/customizing_model_deployments.md#shared-model-caches" %}}) for cache lifetime and credential handling.

## Inference URL Is Unreachable

Check the exact URL shown in the deployment details from the intended client network. Inspect the gateway and routes in the target Cluster:

```shell
KUBECONFIG=./kubeconfig kubectl -n onellm-system get gateway onellm-gateway -o yaml
KUBECONFIG=./kubeconfig kubectl -n onellm-system get httproutes
```

Check gateway readiness, route status, name resolution when applicable, and routing or firewall rules between the client and the reported address. A `RUNNING` deployment indicates reported inference readiness; it does not establish connectivity from every external network. OpenNebula management credentials do not configure authentication for the inference endpoint.

## Deployment Stays in DELETING or Fails to Delete

Keep the OneKS monitor and serving controllers available until cleanup completes. Check whether `onellm-<DEPLOYMENT_ID>` still exists and whether it has a deletion timestamp or pending finalizers. Inspect its events and the service logs before retrying.

Do not remove the shared OneLLM application or Cluster before deleting the deployments that use them. A custom manifest must retain the managed serving identity and monitoring metadata described in [Customizing Deployments]({{% relref "platform_services/onellm/references/customizing_model_deployments.md#preserve-managed-identities" %}}).

After resolving the cause, use [Recovering a Model Deployment]({{% relref "platform_services/onellm/management/model_deployment_lifecycle_management.md#recovering-a-model-deployment" %}}). Database-only recovery removes the management record and leaves Kubernetes resources untouched; it does not complete serving-resource cleanup.
