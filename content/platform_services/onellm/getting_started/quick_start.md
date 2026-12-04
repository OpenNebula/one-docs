---
title: "OneLLM Quick Start"
linkTitle: "Quick Start"
date: "2026-12-03"
description:
type: docs
weight: 3
---

This quick-start guide uses the Sunstone Web UI to register a Model and deploy it on a prepared OneKS Kubernetes Cluster. CLI and API workflows are covered in [Models Management]({{% relref "platform_services/onellm/management/models_management.md" %}}) and [Model Deployments Management]({{% relref "platform_services/onellm/management/model_deployments_management.md" %}}).

Quick-start workflow:

* **Prepare the Environment**: Use a running Cluster with ready OneLLM Workers, the OneLLM Ready application, monitoring, and user access.
* **Register a Model**: Provide its name, source repository, and revision.
* **Create a Model Deployment**: Select the Model, target Cluster, and inference resources.
* **Wait for the Deployment**: Follow progress until the deployment reaches `RUNNING`.
* **Retrieve the Inference URL**: Open the deployment details and copy its endpoint for use by an inference client.

{{< alert title="Important" type="warning" >}}
Before beginning, complete [Basic Configuration]({{% relref "platform_services/onellm/getting_started/basic_configuration.md" %}}) to prepare your OneKS Cluster. The following steps assume that this environment is ready and accessible from Sunstone.
{{< /alert >}}

{{< alert title="Note" type="info" >}}
The Front-end needs network access to the selected model source for registration. Cluster workers need access to the model source and container registries to download model files and runtime images.
{{< /alert >}}

## Register a Model

From the left-hand navigation menu in Sunstone, go to **OneLLM -> Models** and select **Create Model**.

{{< alert title="Sunstone screenshot placeholder" type="info" >}}
OneLLM Models list with the Create Model action.
{{< /alert >}}

This guide uses [SmolLM2-135M-Instruct](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct), a compact public model with 135 million parameters, available from Hugging Face. Enter `smollm2-135m-instruct` as the Model name and select **Hugging Face** as the source. Publisher and description are optional.

{{< alert title="Sunstone screenshot placeholder" type="info" >}}
Create Model wizard showing the name, publisher, description, and source selection.
{{< /alert >}}

Complete the source settings with these values:

* **Model Repository**: `HuggingFaceTB/SmolLM2-135M-Instruct`.
* **Repository Revision**: `main`.
* **Access Token**: Leave empty; this public repository does not require authentication.

OneLLM resolves `main` to a specific commit when registering the Model. Ensure that the target workers have sufficient memory and cache storage for the deployment.

{{< alert title="Sunstone screenshot placeholder" type="info" >}}
Hugging Face source fields with repository HuggingFaceTB/SmolLM2-135M-Instruct, revision main, and an empty access token.
{{< /alert >}}

Submit the form. OneLLM resolves the source metadata and creates the Model registration. Open the new Model to inspect its resolved revision and size.

{{< alert title="Sunstone screenshot placeholder" type="info" >}}
Registered Model details showing its source, resolved revision, and size.
{{< /alert >}}

Registration makes the Model available for deployment. The model files are downloaded to the Cluster when needed for inference. The registered revision is fixed to the resolved commit; later changes to the source branch do not change this Model.

## Create a Model Deployment

Go to **OneLLM -> Deployments** and select **Create Deployment**.

The wizard guides you through the deployment settings:

* **General**: Deployment name, optional description, registered Model, inference engine, and orchestrator.
* **Configuration**: Target Kubernetes Cluster and CPU, memory, and GPU resources.
* **Advanced Configuration**: Optional editing of the generated Kubernetes manifest. Keep this disabled for the Quick Start.

In **General**, enter a deployment name and select the Model you registered. Choose **vLLM** as the inference engine and **KServe** as the orchestrator.

{{< alert title="Sunstone screenshot placeholder" type="info" >}}
Create Deployment General step with the registered Model, vLLM engine, and KServe orchestrator selected.
{{< /alert >}}

In **Configuration**, select the prepared OneKS Cluster and set CPU and memory resources. Set GPU to `0` to run this example without a GPU.

{{< alert title="Sunstone screenshot placeholder" type="info" >}}
Create Deployment Configuration step showing the Cluster selector and CPU, memory, and GPU fields.
{{< /alert >}}

Keep advanced YAML configuration disabled and submit the form to start deployment.

## Wait for the Deployment

Follow progress in the deployment's **Logs** view. The deployment enters `DEPLOYING` while OneLLM prepares the serving resources and waits for inference readiness. The first deployment of a Model may also need to download model files and the runtime image.

{{< alert title="Sunstone screenshot placeholder" type="info" >}}
Deployment Logs view showing provisioning progress while the deployment is in DEPLOYING state.
{{< /alert >}}

Wait until the deployment reaches `RUNNING`. For the state descriptions and diagnostic steps, see [Monitoring and Troubleshooting]({{% relref "platform_services/onellm/management/monitoring_and_troubleshooting.md" %}}).

## Retrieve the Inference URL

Open the running deployment in **OneLLM -> Deployments**. Its details show the selected Model and Cluster, resource settings, lifecycle state, and inference URL.

{{< alert title="Sunstone screenshot placeholder" type="info" >}}
Deployment details in RUNNING state with the inference URL visible.
{{< /alert >}}

Copy the inference URL and use it in your inference client. The generated runtime serves the Model as `onellm-<DEPLOYMENT_ID>`; the Model and deployment display names are independent of this serving name.

Make sure the inference URL is reachable from the machine or application you will use to send requests to the Model.

## Next Steps

After completing this guide, use [Models Management]({{% relref "platform_services/onellm/management/models_management.md" %}}) to manage and share registered Models, and [Model Deployments Management]({{% relref "platform_services/onellm/management/model_deployments_management.md" %}}) to manage access, recover operations, or delete deployments.

For deployment settings beyond the standard form, see [Customizing Deployments]({{% relref "platform_services/onellm/references/customizing_model_deployments.md" %}}).
