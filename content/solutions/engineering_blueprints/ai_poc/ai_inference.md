---
title: "Token Factory"
linkTitle: "Token Factory"
description: ""
weight: 6
aliases:
  - /solutions/engineering_blueprints/ai_poc/ai_inference/tenant_admin/
  - /solutions/engineering_blueprints/ai_poc/ai_inference/end_user/
---

Use OneLLM to deploy a model on GPU infrastructure, LiteLLM to test consumer API access and token usage, and Open WebUI to chat directly with the OneLLM model in a browser.

| **Role** | **Work** |
| --- | --- |
| NCP operator | Prepare the tenant, networks, quotas, and OneKS appliance access. |
| Tenant administrator | Prepare the Clusters, deploy the model, and configure LiteLLM and Open WebUI. |
| End user | Send authorized requests through LiteLLM, check token usage, and try the direct browser chat. |

Follow the [VPN connection guide]({{% relref "solutions/engineering_blueprints/ai_poc/connecting.md" %}}) using the details supplied for your PoC. Use the assigned networks and service addresses throughout this evaluation.

## NCP Operator

1. Follow the instructions for [OneKS and OneLLM tenants]({{% relref "solutions/engineering_blueprints/ai_poc/access_permissions.md#tenants-for-oneks-and-onellm" %}}) to prepare the Token Factory tenant. Use **AI Operator view**, the assigned VDC resources, and sufficient quotas for the service and inference Clusters. Use the public IPv4 and Ethernet ranges required for the Kubernetes LoadBalancer Services.
2. Follow the steps to [grant access to specific resources]({{% relref "solutions/engineering_blueprints/ai_poc/access_permissions.md#grant-access-to-specific-resources" %}}) and give the Token Factory tenant group **USE** on the supplied OneKS appliance template, its images, and the assigned OpenNebula Cluster.
3. Give the tenant administrator their account details, assigned networks, available GPU profile, and the model source and revision approved for the evaluation.

## Tenant Administrator

Sign in with the Token Factory administrator account in **AI Operator view**. This evaluation uses a CPU service Cluster for LiteLLM and Open WebUI and a separate GPU inference Cluster for OneLLM. Use the sizing and networks supplied for your PoC. [Install kubectl]({{% relref "platform_services/oneks/getting_started/basic_configuration.md#kubectl-client" %}}) where you will run the verification commands.

### Step 1: Prepare the Clusters

| **Cluster** | **What to configure** | **What to verify before continuing** |
| --- | --- | --- |
| Service Cluster | [Create a K8s Cluster]({{% relref "platform_services/oneks/getting_started/quick_start.md#create-a-new-k8s-cluster" %}}) on the assigned networks and [add a general-purpose CPU worker]({{% relref "platform_services/oneks/getting_started/quick_start.md#add-worker-capacity" %}}) sized for the applications and their storage. | The Cluster and worker are running. |
| Inference Cluster | Follow [OneLLM Basic Configuration]({{% relref "platform_services/onellm/getting_started/basic_configuration.md#prepare-a-kubernetes-cluster-with-oneks" %}}) to create the GPU inference Cluster, add the supplied OneLLM worker profile with the assigned GPU, and [install OneLLM Ready]({{% relref "platform_services/onellm/getting_started/basic_configuration.md#install-onellm-ready-application" %}}). | Use the [configuration checks]({{% relref "platform_services/onellm/getting_started/basic_configuration.md#verify-the-configuration" %}}) to confirm that the Cluster and workers are running, the GPU is available to Kubernetes, and OneLLM Ready has completed installation. |

[Retrieve a kubeconfig]({{% relref "platform_services/oneks/getting_started/quick_start.md#retrieve-the-kubeconfig" %}}) for each Cluster and save the files separately. The GPU check below uses `ONELLM_KUBECONFIG` for the path to the inference Cluster's file.

### Step 2: Deploy and Test the Model in OneLLM

Follow the [OneLLM Quick Start]({{% relref "platform_services/onellm/getting_started/quick_start.md#register-a-model" %}}) to register the agreed model and deploy it on the inference Cluster. Select the model revision and GPU resources supplied for your PoC. Wait for `RUNNING`, record the deployment ID and its **Endpoint**, and send a direct inference request. Continue after the model returns a response.

Record the model ID accepted by the OneLLM endpoint. The short form is `onellm-<id>`, where `<id>` is the deployment ID. The [LiteLLM model names guide]({{% relref "platform_services/onellm/integrations/litellm/overview.md#model-names" %}}) explains how the OneLLM model ID relates to the public name you configure in LiteLLM.

### Step 3: Register the Model in LiteLLM

1. Use the [LiteLLM catalog entry]({{% relref "platform_services/oneks/catalog/litellm.md#usage-and-configuration" %}}) to install LiteLLM in the service Cluster and obtain the administrator credential. Wait until the application is ready and its LoadBalancer address is reachable.
2. Follow the [LiteLLM Quick Start]({{% relref "platform_services/onellm/integrations/litellm/quick_start.md" %}}) to register the running OneLLM deployment manually. Use its **Endpoint** with `/v1` appended once, preserve the endpoint path, and map the OneLLM model ID to a public LiteLLM name. Confirm that the entry is listed and test it in the administrator Playground.
3. [Invite the consumer]({{% relref "platform_services/onellm/integrations/litellm/operations.md#invite-a-consumer" %}}) and assign the public model name before they create a personal API key. Give them the LiteLLM UI and API addresses, their invitation, and their assigned model name.

### Step 4: Connect Open WebUI to OneLLM

Use the [Open WebUI catalog entry]({{% relref "platform_services/oneks/catalog/open_webui.md#usage-and-configuration" %}}) to install Open WebUI in the service Cluster and open its assigned service address. Follow the [Open WebUI Quick Start]({{% relref "platform_services/onellm/integrations/open_webui/quick_start.md" %}}) to connect using the OneLLM **Endpoint** and **Chat Completions**. Confirm that the OneLLM model appears in the selector and answers a prompt. Give the evaluator the Open WebUI address and the sign-in details agreed for the PoC.

### Step 5: Check GPU-backed Inference

Use [the OneLLM deployment status and logs]({{% relref "platform_services/onellm/management/monitoring_and_troubleshooting.md#model-deployment-status-and-logs" %}}) to find the Kubernetes node that runs the model's serving Pod. Use its node name to identify the NVIDIA driver Pod on the same worker.

```bash
kubectl --kubeconfig "$ONELLM_KUBECONFIG" -n gpu-operator get pods -o wide
```

In the default OneLLM GPU Operator installation, use the driver Pod's name in place of `<NVIDIA_DRIVER_POD>`:

```bash
kubectl --kubeconfig "$ONELLM_KUBECONFIG" -n gpu-operator \
  exec '<NVIDIA_DRIVER_POD>' -c nvidia-driver-ctr -- \
  nvidia-smi --query-gpu=name,memory.total,memory.used,utilization.gpu --format=csv
```

Run the check while the end user sends prompts and record GPU memory use and utilization on the worker serving the model.

## End User

### Test API Access and Token Usage in LiteLLM

1. Accept the invitation and sign in to LiteLLM. Confirm that your assigned public model name is available and [create a personal virtual API key]({{% relref "platform_services/onellm/integrations/litellm/operations.md#create-a-personal-virtual-api-key" %}}) that can request it.
2. [Send an inference request]({{% relref "platform_services/onellm/integrations/litellm/operations.md#send-an-inference-request" %}}) to the LiteLLM API with your personal key and assigned public model name. Record the successful response. You can also try the Playground from the same guide.
3. [Review token usage]({{% relref "platform_services/onellm/integrations/litellm/operations.md#review-usage" %}}) to find the input and output token records for your request. Record the model, time range, and token counts so the result can be attributed to your consumer account.

### Chat with the OneLLM Model in Open WebUI

Open the supplied Open WebUI address and use the sign-in details provided for the evaluation. Select the connected OneLLM model, [send a prompt]({{% relref "platform_services/onellm/integrations/open_webui/quick_start.md#step-4-send-a-prompt" %}}), and record the response.

## Additional Evaluation Checks

**Consumer model access.** Ask the tenant administrator to prepare a second running model deployment, register it in LiteLLM, and assign each consumer a different public model name. With each consumer's own key, confirm that a request for their assigned model succeeds and a request for the other registered model is denied. Record both HTTP statuses for each account. This verifies LiteLLM model permissions. See the final criteria for the separate OpenNebula tenant and direct endpoint checks.

**Limits and fallback.** If included in your evaluation, [configure the agreed request and token limits]({{% relref "platform_services/onellm/integrations/litellm/operations.md#configure-request-and-token-limits" %}}) or [configure a fallback]({{% relref "platform_services/onellm/integrations/litellm/operations.md#configure-a-fallback" %}}) using another ready deployment. Both deployments must fit the available GPU capacity.

## Troubleshooting and Cleanup

- If a LoadBalancer address stays pending, ask the NCP operator to [check the public network ranges]({{% relref "solutions/engineering_blueprints/ai_poc/access_permissions.md#prepare-the-public-network" %}}) for available IPv4 and Ethernet leases.
- Use the [OneLLM troubleshooting guide]({{% relref "platform_services/onellm/management/monitoring_and_troubleshooting.md" %}}) if the deployment or direct request fails. If the direct request succeeds, use the [LiteLLM troubleshooting guide]({{% relref "platform_services/onellm/integrations/litellm/troubleshooting.md" %}}) or the [Open WebUI troubleshooting guide]({{% relref "platform_services/onellm/integrations/open_webui/troubleshooting.md" %}}) to check the connection.
- When the evaluation is complete, [remove the LiteLLM route]({{% relref "platform_services/onellm/integrations/litellm/operations.md#update-or-remove-a-model-route" %}}) and [remove the Open WebUI connection]({{% relref "platform_services/onellm/integrations/open_webui/operations.md#update-or-remove-a-connection" %}}) if they are no longer needed. Then [delete the OneLLM deployment]({{% relref "platform_services/onellm/management/model_deployments_management.md#deleting-a-model-deployment" %}}) in Sunstone.

## PoC Success Criteria

Use the [Token Factory success criteria]({{% relref "solutions/engineering_blueprints/ee_poc/poc_success_criteria/#token-factory" %}}) to record the evaluation results:

* [AI-SC13]({{% relref "solutions/engineering_blueprints/ee_poc/poc_success_criteria/#token-factory" %}}): Deploy an LLM Inference Service. Confirm that the OneLLM deployment reaches **RUNNING**.
* [AI-SC14]({{% relref "solutions/engineering_blueprints/ee_poc/poc_success_criteria/#token-factory" %}}): Access the Inference API. Send an authorized request with a personal key and confirm a successful response.
* [AI-SC15]({{% relref "solutions/engineering_blueprints/ee_poc/poc_success_criteria/#token-factory" %}}): Validate Tenant Isolation for Inference Services. The allowed-model and denied-model checks verify LiteLLM consumer permissions. Complete the separate OpenNebula tenant/resource and direct-backend isolation checks before marking the full criterion complete.
* [AI-SC16]({{% relref "solutions/engineering_blueprints/ee_poc/poc_success_criteria/#token-factory" %}}): Validate GPU-backed Inference. Observe the inference GPU while requests are active.
* [AI-SC17]({{% relref "solutions/engineering_blueprints/ee_poc/poc_success_criteria/#token-factory" %}}): Measure Token Usage. Check each consumer's token records in LiteLLM.
* [AI-SC18]({{% relref "solutions/engineering_blueprints/ee_poc/poc_success_criteria/#token-factory" %}}): Monitor the Inference Service. Inspect request metrics in Grafana and GPU activity on the inference worker.
