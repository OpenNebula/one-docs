---
title: "OneLLM Quick Start"
cardTitle: "Quick Start"
linkTitle: "Quick Start"
date: "2026-12-03"
description:
type: docs
weight: 3
---

This quick-start guide uses the Sunstone Web UI to register a Model and deploy it on a prepared OneKS Kubernetes Cluster. CLI and API workflows are covered in [Models Management]({{% relref "platform_services/onellm/management/models_management.md" %}}) and [Model Deployments Management]({{% relref "platform_services/onellm/management/model_deployments_management.md" %}}).

Quick-start workflow:

* **Prepare the Environment**: Use a running OneKS Cluster with ready OneLLM Workers, the OneLLM Ready application, monitoring, and user access.
* **Register a Model**: Provide its name, source repository, and revision.
* **Create a Model Deployment**: Select the Model, target K8s Cluster, and inference resources.
* **Wait for the Deployment**: Follow progress until the deployment reaches `RUNNING`.
* **Retrieve the Inference URL**: Open the deployment details and copy its endpoint for use by an inference client.
* **Send an Inference Request**: Send a short prompt and check the Model's response.

{{< alert title="Important" type="warning" >}}
Before beginning, complete [Basic Configuration]({{% relref "platform_services/onellm/getting_started/basic_configuration.md" %}}) to prepare your OneKS Cluster. The following steps assume that this environment is ready and accessible from Sunstone.
{{< /alert >}}

## Register a Model

From the left-hand navigation menu in Sunstone, go to **OneLLM -> Models** and click **Create Model**:

{{< image path="/images/onellm/light/quick_start_models_list.png"
          pathDark="/images/onellm/dark/quick_start_models_list.png"
alt="Empty OneLLM Models list with the Create Model action" align="center" width="90%" mb="20px" >}}

This guide uses **SmolLM2-135M-Instruct**, a compact public model with 135 million parameters, available from [Hugging Face]({{% relref "platform_services/onellm/references/model_sources.md#hugging-face" %}}). In **General**, complete the fields as shown below:

* **Name**: `smollm2-135m-instruct`
* **Publisher** (optional): `HuggingFaceTB`
* **Description** (optional): `A lightweight and instruction-tuned model with 135M parameters.`
* **Source**: Huggingface

{{< image path="/images/onellm/light/quick_start_create_model_general.png"
          pathDark="/images/onellm/dark/quick_start_create_model_general.png"
alt="Create Model General step with the SmolLM2 name, publisher, description, and Huggingface source" align="center" width="90%" mb="20px" >}}

Click **Next** to open **Source Configuration**, then complete the source settings:

* **Model Repository**: `HuggingFaceTB/SmolLM2-135M-Instruct`
* **Repository Revision**: `main`
* **Access Token**: Leave empty; this public repository does not require authentication

OneLLM resolves `main` to a specific commit when registering the Model. Ensure that the target workers have sufficient memory and cache storage for the deployment.

{{< image path="/images/onellm/light/quick_start_create_model_source.png"
          pathDark="/images/onellm/dark/quick_start_create_model_source.png"
alt="Source Configuration with HuggingFaceTB/SmolLM2-135M-Instruct, revision main, and an empty Access Token" align="center" width="90%" mb="20px" >}}

Click **Finish** to register the Model. OneLLM resolves the source metadata and creates the registration. Open the new Model's **Info** tab to inspect its resolved **Revision** and **Size**. The screenshots show Model ID `49`; the assigned ID may differ in another environment:

{{< image path="/images/onellm/light/quick_start_model_info.png"
          pathDark="/images/onellm/dark/quick_start_model_info.png"
alt="Registered smollm2-135m-instruct Model with ID 49, resolved revision, and size" align="center" width="90%" mb="20px" >}}

Registration makes the Model available for deployment. The model files are downloaded to the Cluster when needed for inference. The registered revision is fixed to the resolved commit; later changes to the source branch do not change this Model.

## Create a Model Deployment

Go to **OneLLM -> Deployments** and click **+ Create Deployment**:

{{< image path="/images/onellm/light/quick_start_deployments_list.png"
          pathDark="/images/onellm/dark/quick_start_deployments_list.png"
alt="Empty OneLLM Deployments list with the Create Deployment action" align="center" width="90%" mb="20px" >}}

The wizard guides you through the deployment settings. In **General**, complete the fields as follows:

* **Name**: `smollm2-135m-demo`
* **Description** (optional): Leave empty
* **Model**: Select the registered **smollm2-135m-instruct** Model
* **Engine**: **vllm**
* **Orchestrator**: **kserve**

Once completed, click **Next**:

{{< image path="/images/onellm/light/quick_start_create_deployment_general.png"
          pathDark="/images/onellm/dark/quick_start_create_deployment_general.png"
alt="Create Deployment General step with smollm2-135m-demo, Model 49, vllm, and kserve" align="center" width="90%" mb="20px" >}}

In **Configuration**, complete the fields as follows:

* **K8s Cluster**: Select the OneKS Cluster prepared in [Basic Configuration]({{% relref "platform_services/onellm/getting_started/basic_configuration.md" %}}). The screenshots use **example-ks-cluster**, with ID `20`.
* **Deployment Capacity**:
  * **CPU**: `2`
  * **Memory**: `8`, with **GB** selected as the unit
  * **GPU**: `1` (`0` to run this example without a GPU)

Leave the optional **GPU Memory Utilization** field empty, then click **Next**:

{{< image path="/images/onellm/light/quick_start_create_deployment_configuration.png"
          pathDark="/images/onellm/dark/quick_start_create_deployment_configuration.png"
alt="Deployment Configuration with example-ks-cluster, 2 CPUs, 8 GB of memory, and 0 GPUs" align="center" width="90%" mb="20px" >}}

In **Advanced Configuration**, leave **Enable advanced YAML configuration** disabled to use the generated manifest. Click **Finish** to start the deployment:

{{< image path="/images/onellm/light/quick_start_create_deployment_advanced.png"
          pathDark="/images/onellm/dark/quick_start_create_deployment_advanced.png"
alt="Advanced Configuration with advanced YAML editing disabled and the Finish action" align="center" width="90%" mb="20px" >}}

## Wait for the Deployment

After submission, Sunstone opens the **Deployment Logs** view for **smollm2-135m-demo**. The deployment enters `DEPLOYING` while OneLLM prepares the serving resources and waits for inference readiness. The first deployment of a Model may also need some time to download model files and the runtime image.

{{< image path="/images/onellm/light/quick_start_create_deployment_logs.png"
          pathDark="/images/onellm/dark/quick_start_create_deployment_logs.png"
alt="Deployment Logs view showing provisioning and inference readiness for smollm2-135m-demo" align="center" width="90%" mb="20px" >}}

Wait until the deployment reaches `RUNNING`. **Run in background** returns to the deployments list while creation continues. After completion, click **Close**.

## Retrieve the Inference URL

Open the running **smollm2-135m-demo** deployment in **OneLLM -> Deployments**. In the **Info** tab, locate **Endpoint** in the **Information** panel. The screenshots show deployment ID `50`:

{{< image path="/images/onellm/light/quick_start_deployment_info.png"
          pathDark="/images/onellm/dark/quick_start_deployment_info.png"
alt="Running smollm2-135m-demo deployment with ID 50 and the inference Endpoint copy action" align="center" width="90%" mb="20px" >}}

Use the copy icon next to **Endpoint** to copy the inference URL for an inference client. The generated runtime serves the Model as `onellm-<DEPLOYMENT_ID>`, which is `onellm-50` in this example. The Model and deployment display names are independent of this serving name.

Make sure the inference URL is reachable from the machine or application you will use to send requests to the Model.

## Send an Inference Request

The vLLM runtime used in this example provides an [OpenAI-compatible chat API](https://docs.vllm.ai/en/v0.30.0/serving/online_serving/openai_compatible_server/). From a machine with access to the inference endpoint, send a simple prompt using `curl`.

Replace `<ENDPOINT_URL>` with the URL copied from **Endpoint**, including any path it contains. The `model` value below identifies deployment `50` in the KServe gateway; replace `50` with the actual deployment ID if it differs:

```shell
INFERENCE_URL="<ENDPOINT_URL>"

curl --fail-with-body --silent --show-error \
  "${INFERENCE_URL%/}/v1/chat/completions" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "publishers/onellm-system/models/onellm-50",
    "messages": [
      {"role": "user", "content": "What is 2 + 2?"}
    ],
    "max_tokens": 32,
    "temperature": 0
  }'
```

The response is a JSON document containing the generated answer in `choices[0].message.content`, for example `"2 + 2 = 4."`. The exact wording may vary. Receiving an answer confirms that the client can reach the serving workload and the Model can process inference requests.

## Next Steps

Once you have completed this quick-start guide, you can move on to deploying Models for real use cases. Next, read the [Service Architecture Guide]({{% relref "platform_services/onellm/references/architecture.md" %}}) to familiarize yourself with the OneLLM components and deployment lifecycle. Then consult the following references for more specific operation details:

* [Models Management]({{% relref "platform_services/onellm/management/models_management.md" %}})
* [Model Deployments Management]({{% relref "platform_services/onellm/management/model_deployments_management.md" %}})
* [Customizing Deployments]({{% relref "platform_services/onellm/management/customizing_model_deployments.md" %}})
* [Monitoring and Troubleshooting]({{% relref "platform_services/onellm/management/monitoring_and_troubleshooting.md" %}})
* [Configuration]({{% relref "platform_services/oneks/management/configuration.md" %}})

The deployed Model can also be connected to additional tools for managing access or chatting through a web browser. The [OneKS Application Catalog]({{% relref "platform_services/oneks/catalog/_index.md" %}}) includes the following optional applications:

* [**LiteLLM**]({{% relref "platform_services/onellm/integrations/litellm/quick_start.md" %}}): Follow the integration guide to add the deployed Model to LiteLLM and manage consumer access through its gateway.
* [**Open WebUI**]({{% relref "platform_services/onellm/integrations/open_webui/quick_start.md" %}}): Follow the integration guide to connect the Model's inference endpoint to a web chat interface.
