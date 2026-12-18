---
title: "Quick Start"
linkTitle: "Quick Start"
date: "2026-12-10"
type: docs
weight: 3
---

This guide connects an existing OneLLM Model Deployment to LiteLLM. Complete [Requirements]({{% relref "platform_services/onellm/integrations/litellm/requirements.md" %}}) first. Installation is covered in the [LiteLLM catalog entry]({{% relref "platform_services/oneks/catalog/litellm.md" %}}).

## Step 1: Record the Deployment Settings

In Sunstone, open **OneLLM -> Deployments** and select a deployment in `RUNNING` state. To find the OneLLM endpoint, see [Accessing a Model Deployment]({{% relref "platform_services/onellm/management/model_deployments_management.md#accessing-a-model-deployment" %}}).

## Step 2: Sign In to LiteLLM

Open `http://<LITELLM_ADDRESS>:4000/ui/` and sign in as a LiteLLM administrator. Use the service address and initial administrator credential described in the [catalog entry]({{% relref "platform_services/oneks/catalog/litellm.md#usage-and-configuration" %}}).


{{< alert title="Note" type="primary" >}}
To retrieve the `<LITELLM_ADDRESS>` you can use the following kubectl command:

```shell
kubectl get pods,services -n litellm
```

`litellm` is the default namespace used for the LiteLLM catalog installation, if you chose a different namespace during the installation of LiteLLM, substite `litellm` in the above command with that name. 

This should give an output like this:

```default
NAME              TYPE           CLUSTER-IP      EXTERNAL-IP   PORT(S)          AGE
service/litellm   LoadBalancer   10.43.241.143   10.0.1.118    4000:31820/TCP   12m
```

Substitute the value for `EXTERNAL-IP` for `<LITELLM_ADDRESS>` in the URL `http://<LITELLM_ADDRESS>:4000/ui/` to reach the LiteLLM interface. 
{{< /alert >}}


For the initial login with default UI settings, the username is `admin` and the password is the generated master key. If the installation has separate UI credentials, use those credentials. See the [LiteLLM Admin UI guide](https://docs.litellm.ai/docs/proxy/ui).

{{< alert title="Note" type="primary" >}}
For the default `admin` user the password can be retrieved as follows:

```shell
kubectl -n litellm get secret litellm-masterkey -o jsonpath='{.data.master-key}' | base64 --decode
```
{{< /alert >}}


## Step 3: Add the Model Manually

Open **Models + Endpoints** and select **Add Model**:

{{< image path="/images/onellm/litellm/models_endpoints.png"
alt="LiteLLM Models and Endpoints page with the Add Model tab" align="center" width="90%" mb="20px" >}}

Choose **Custom Openai** as the provider. Configure these values according to your OneLLM endpoint. As an example, the following settings expose `onellm-118` as the public model name `gemma4` in LiteLLM:

| **Setting** | **Example or value** |
| --- | --- |
| Provider | **Custom Openai**, for the OpenAI-compatible chat API |
| LiteLLM Model Name(s) | `onellm-118` |
| Model Mappings -> Public Model Name | `gemma4`, mapped to `onellm-118` |
| Mode | **Chat - /chat/completions** |
| API Base (`api_base`) | The OneLLM **Endpoint** URL with `/v1` appended once, preserving any existing path |
| API Key (`api_key`) | `dummy` for the default endpoint without authentication, or the backend API key if one is configured |

Enter the backend model ID directly in the UI field; the provider is selected separately. Consumers request the public name configured under **Model Mappings**.

{{< image path="/images/onellm/litellm/add_model.png"
alt="Custom Openai model registration mapping gemma4 to onellm-118 with the API Base ending in v1" align="center" width="90%" mb="20px" >}}

Set API Base to the OneLLM **Endpoint** URL with `/v1` appended once; LiteLLM adds `/chat/completions` when it sends a chat request. See the [LiteLLM OpenAI-compatible provider guide](https://docs.litellm.ai/docs/providers/openai_compatible).

Click **Add Model**, then open **Deployed Models** and confirm that the new entry is listed. Repeat this step for each deployment you want to expose. These entries are maintained manually.

{{< image path="/images/onellm/litellm/deployed_models.png"
alt="Manually registered gemma4 entry with onellm-118 as its backend model" align="center" width="90%" mb="20px" >}}

## Step 4: Test the Model

Open **Playground -> Chat** using your administrator session:

1. Select `gemma4` in the model selector.
2. Select `chat/completions` as the endpoint.
3. Send a short prompt, such as `What is OpenNebula?`.
4. Confirm that an answer appears. The **Trace** panel shows the requested public name and the provider model used for the request.

{{< image path="/images/onellm/litellm/playground.png"
alt="Successful LiteLLM Playground response for gemma4 with routing to provider model onellm-118" align="center" width="90%" mb="20px" >}}

A generated answer confirms that LiteLLM can route a request to the OneLLM deployment. The test uses your administrator session; consumer access is configured separately.

## Next Steps

Follow [Operations]({{% relref "platform_services/onellm/integrations/litellm/operations.md" %}}) to invite consumers, create virtual API keys, and configure limits and fallbacks. If a request fails, see [Troubleshooting]({{% relref "platform_services/onellm/integrations/litellm/troubleshooting.md" %}}).
