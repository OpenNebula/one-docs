---
title: "Operations"
linkTitle: "Operations"
date: "2026-12-10"
type: docs
weight: 4
---

Complete the [Quick Start]({{% relref "platform_services/onellm/integrations/litellm/quick_start.md" %}}) before you provide access to consumers. Use the public model name configured in LiteLLM for your OneLLM deployment.

For more information, see the [official LiteLLM documentation](https://docs.litellm.ai/).

## Invite a Consumer

As a LiteLLM administrator, open **Internal Users** and click **Invite User**:

1. Enter the consumer's email address.
2. Select **Internal User (Create/Delete/View)** (`internal_user`) as the global proxy role. This role permits personal key creation.
3. Leave **Team** unselected for this personal-key procedure.
4. Leave **Send invitation email** disabled to share the invitation link yourself.
5. Click **Invite User** and give the generated invitation link to the consumer.

{{< image path="/images/poc/ai_poc/token_factory/litellm-invite-user.png"
alt="Invite a LiteLLM internal user with personal key creation permissions" align="center" width="90%" mb="20px" >}}

The consumer opens the invitation link, sets a password, and signs in with the invited email address. The OpenNebula account and the LiteLLM account are independent.

After the consumer completes onboarding:

1. Open the user in **Internal Users**.
2. Select **Details -> Edit Settings**.
3. Under **Personal Models**, select the public model name configured for the deployment and save.

{{< image path="/images/poc/ai_poc/token_factory/litellm-user-model-limits.png"
alt="Assign gemma4 under Personal Models in the LiteLLM user settings" align="center" width="90%" mb="20px" >}}

Complete the assignment before the consumer creates a key. Creating a virtual API key does not grant access to an unassigned model.

## Create a Personal Virtual API Key

As the consumer, open **Models + Endpoints**, select the **Personal** scope, and check that the assigned public model name is listed. Then open **Virtual Keys** and click **Create New Key**:

1. Keep **Owned By** set to **You** and leave **Team** unselected.
2. Enter a key name, such as `my-application`.
3. Select **AI APIs** as the key type.
4. In **Models**, select the assigned public model names needed by the application.
5. Create the key and copy the revealed value.

{{< image path="/images/poc/ai_poc/token_factory/litellm-user-key-settings.png"
alt="Create a personal LiteLLM virtual API key with access to gemma4" align="center" width="90%" mb="20px" >}}

Store the key privately. The full value is shown at creation time; the key list masks it afterwards. A key's model list can be narrower than the account's permissions. If the administrator grants another model later, check the key's allowed models too.

## Send an Inference Request

### With Playground

As the consumer, open **Playground -> Chat**, select the public model name and the `chat/completions` endpoint, and send a short prompt using the signed-in session.

{{< image path="/images/poc/ai_poc/token_factory/litellm-user-playground.png"
alt="Generate an answer from gemma4 in the LiteLLM Playground" align="center" width="90%" mb="20px" >}}

To test a specific key, use the API procedure below with that key. The [LiteLLM Playground guide](https://docs.litellm.ai/docs/proxy/model_compare_ui) describes additional UI options.

### With the API

Use the LiteLLM service address without `/ui/`, your personal virtual API key, and the public model name. The following command requires Bash and curl with `--fail-with-body` support. Replace `gemma4` with your configured public model name:

```bash
export LITELLM_BASE_URL='http://<LITELLM_ADDRESS>:4000'
set +x
read -r -s -p 'Your virtual API key: ' LITELLM_API_KEY
printf '\n'

curl --fail-with-body "$LITELLM_BASE_URL/v1/chat/completions" \
  -H "Authorization: Bearer $LITELLM_API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{
    "model": "gemma4",
    "messages": [
      {"role": "user", "content": "What is OpenNebula?"}
    ],
    "max_tokens": 256,
    "temperature": 0
  }'

unset LITELLM_API_KEY
```

A successful response contains the answer in `choices[0].message.content`. This request goes to LiteLLM; the requested public model name is mapped to the OneLLM model identifier configured during registration.

## Configure Request and Token Limits

**RPM** means requests per minute. **TPM** means tokens per minute.

As an administrator, open **Internal Users**, select the consumer, and go to **Details -> Edit Settings**. Set **RPM Limit** and **TPM Limit**, then save. For example, use `2` RPM and `10000` TPM for a small evaluation. Leave a limit empty to keep it unlimited.

User limits apply across the user's personal keys. To limit one application separately, open its key in **Virtual Keys** and set its RPM and TPM limits in the optional settings. Key limits apply alongside user and team limits. See the [LiteLLM rate-limit guide](https://docs.litellm.ai/docs/proxy/users) for the available scopes.

## Configure a Fallback

A fallback directs requests to another model when the primary backend fails.

1. Prepare another OneLLM deployment and wait for `RUNNING`.
2. [Add it manually]({{% relref "platform_services/onellm/integrations/litellm/quick_start.md#step-3-add-the-model-manually" %}}) to LiteLLM with the public name `fallback`. Use that deployment's own endpoint and backend identifier.
3. Assign `fallback` to the consumer's **Personal Models** and the virtual key's **Models** list.
4. Open **Settings -> Router Settings -> Fallbacks** and click **Add Fallbacks**.
5. Select your public model name as **Primary Model** and add `fallback` to the **Fallback Chain**.
6. Click **Save All Configurations**.

{{< image path="/images/poc/ai_poc/token_factory/litellm-fallback-configuration.png"
alt="Configure fallback as the first model in the fallback chain for gemma4" align="center" width="90%" mb="20px" >}}

Both deployments must fit the available worker capacity. Configuring a LiteLLM fallback does not create or start an additional OneLLM deployment.

For a key-specific fallback, open the key's **Optional Settings -> Router Settings -> Fallbacks**. Key settings take precedence over team settings, which take precedence over global defaults. See the [LiteLLM key and team router-settings guide](https://docs.litellm.ai/docs/proxy/keys_teams_router_settings).

## Review Usage

As a consumer, open **Usage** and select a time range that includes your requests. In **Overview**, select **Tokens** or **Requests**. Use **Model Activity** to inspect a specific model. Records can take a short time to appear after a request completes.

{{< image path="/images/poc/ai_poc/token_factory/litellm-user-usage.png"
alt="Review token and request usage in the LiteLLM consumer account" align="center" width="90%" mb="20px" >}}

## Update or Remove a Model Route

Model routes are maintained manually:

* If a deployment's endpoint changes, update the LiteLLM entry's API Base and test it again.
* If you replace a deployment, update the backend identifier and endpoint. The replacement has its own deployment ID even when its display name is the same.
* When you delete a deployment in OneLLM, remove its entry from LiteLLM. Update any fallback chains that use it.
* When you remove consumer access, update the user's model permissions and revoke keys that are no longer needed.

Deleting a LiteLLM entry does not delete the OneLLM Model Deployment. OpenNebula resource permissions and LiteLLM consumer permissions are managed separately.

## Next Steps

For connection and access problems, see [Troubleshooting]({{% relref "platform_services/onellm/integrations/litellm/troubleshooting.md" %}}).
