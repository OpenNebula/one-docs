---
title: "GPU as a Service"
linkTitle: "GPU as a Service"
description: ""
weight: 4
---

Use this guide to provide a GPU-enabled virtual machine with the vLLM appliance. The NCP operator prepares the service, the tenant administrator deploys and manages the VM, and the end user sends requests through the API or web chat.

| **Role** | **Interface** | **Work** |
| --- | --- | --- |
| NCP operator | Sunstone **Admin** view | Import the appliance, configure its GPU template, and grant tenant access. |
| Tenant administrator | Sunstone **Cloud view** | Create and manage the GPU VM, select a model, and provide the service addresses. |
| End user | vLLM API or web chat | Send inference requests to the deployed model. |

## Before Starting

Connect to the PoC VPN as described in the [Connection Guide]({{% relref "solutions/engineering_blueprints/ai_poc/connecting/" %}}). The **ncp-operator** must complete [Multitenancy]({{% relref "solutions/engineering_blueprints/ai_poc/access_permissions/" %}}) for the VM service. This creates the group, administrator, network, VDC and quotas.

This guide uses `vm-tenant` and `vm-tenant-admin` as example names. Use the names configured for your tenant.

The assigned Host must have a GPU available for PCI passthrough. Have the compatible image/system datastores and tenant network ready. Use the GPU type and VM capacity supplied for your PoC.

## NCP Operator

Sign into Sunstone as **ncp-operator**. This account needs permission to import Marketplace appliances, edit VM templates, and create ACL rules.

### Import the vLLM Appliance

In Sunstone, import the vLLM appliance variant that matches the assigned Host's hypervisor and architecture. Enable **Export associated VM templates/images** and select the image datastore assigned to the tenant's VDC. Wait for the image to reach **READY**. Record the template ID from **Templates -> VM Templates** and the IDs of the images attached to its disks. You need those IDs when you grant access. [Marketplace Appliances in Sunstone]({{% relref "product/apps-marketplace/managing_marketplaces/marketapps.md#using-sunstone-to-manage-marketplace-appliances" %}})

{{< image
  path="/images/poc/ai_poc/gpu_as_a_service/appliance-import.png"
  alt="Import the vLLM appliance with its associated VM template" align="center" width="90%" mb="20px"
>}}

### Configure the GPU VM Template

1. Open **Infrastructure -> Hosts**, select the assigned GPU Host and open **PCI**. Record the available GPU's vendor, device and class identifiers.
2. Return to **Templates -> VM Templates**, select `vllm` and open its update form.
3. Set the CPU, memory and disk capacity required by the model that the tenant will run.
4. Under **Advanced options -> PCI Devices**, click **Attach PCI device**.
5. Keep **Specific device** disabled. Select the assigned GPU under **Device name**. Confirm that **Device**, **Vendor** and **Class** match the Host's GPU, then click **Continue**. The scheduler can then select an available matching GPU on an assigned Host.
6. Under **Network**, attach a NIC and select the tenant virtual network. Complete the remaining steps in the NIC wizard.
7. Keep the appliance's contextualization inputs and save the template.

{{< image
  path="/images/poc/ai_poc/gpu_as_a_service/template-gpu.png"
  alt="Select the GPU vendor, device and class for the VM template" align="center" width="90%" mb="20px"
>}}

{{< image
  path="/images/poc/ai_poc/gpu_as_a_service/template-network.png"
  alt="Select the tenant network for the template NIC" align="center" width="90%" mb="20px"
>}}

See [Generic PCI Devices]({{% relref "product/cluster_configuration/pci_passthrough_sriov/generic_devices/#selecting-a-pci-device-in-sunstone" %}}) for the template controls and [NVIDIA GPU Passthrough]({{% relref "product/cluster_configuration/pci_passthrough_sriov/nvidia_gpu_passthrough/" %}}) for Host requirements. Host passthrough configuration must already be complete.

### Grant the Tenant Access

Grant the VM tenant group **USE** on the prepared vLLM template and on each image referenced by its disks. Check that the tenant can open the template in **Cloud view**. Give the tenant administrator the Sunstone address, account details, and the template name. [Grant Access to Specific Resources]({{% relref "solutions/engineering_blueprints/ai_poc/access_permissions.md#grant-access-to-specific-resources" %}})

## Tenant Administrator

Sign into Sunstone as **vm-tenant-admin**. The **Cloud view** provides access to VM templates and VM management.

### Add Your SSH Public Key

Add your SSH public key to the tenant administrator's profile **before you instantiate the VM**. The appliance uses this key to give you SSH access for administration and troubleshooting.

1. Open the user menu at the bottom left and select **Profile Settings**.
2. Select **Security** and find the **SSH key** section.
3. Click the edit icon beside **SSH public key**.
4. Paste your public key from the laptop, for example the contents of `~/.ssh/id_ed25519.pub`.
5. Press **Enter** to save it and confirm that the public key is displayed.

Keep the matching private key on your laptop. Use it to connect to the VM over SSH after deployment.

{{< image
  path="/images/poc/ai_poc/gpu_as_a_service/tenant-ssh-key.png"
  alt="Add the tenant administrator SSH public key under Profile Settings and Security before VM creation" align="center" width="90%" mb="20px"
>}}

### Create the GPU VM

1. In **Cloud view**, use the VM creation action and select the shared `vllm` template. [Instantiating Templates]({{% relref "product/virtual_machines_operation/virtual_machines/vm_templates.md#instantiating-templates" %}})
2. Enter a VM name, for example `vllm_engine`.
3. Check the selected capacity against the model requirements and the tenant quota.
4. Continue to **User inputs**.
5. Set the API port, for example `8000`, and enable **Deploy a web application to interact with the model** if you need the browser chat.
6. Set the Hugging Face model ID. The example uses the appliance's default `Qwen/Qwen2.5-1.5B-Instruct`.
7. Supply a Hugging Face authentication token only if the selected model requires one.
8. Complete the wizard and wait for the VM to reach **RUNNING**.

{{< image
  path="/images/poc/ai_poc/gpu_as_a_service/vm-create.png"
  alt="Set the GPU VM name and capacity" align="center" width="90%" mb="20px"
>}}

{{< image
  path="/images/poc/ai_poc/gpu_as_a_service/model-inputs.png"
  alt="Set the vLLM model, API port and web application inputs" align="center" width="90%" mb="20px"
>}}

The model must fit the GPU memory, VM memory and disk capacity assigned to the service. Model download and initialization can continue after the VM reaches **RUNNING**. For appliance setup details and startup output, see [Deploying the vLLM Appliance]({{% relref "solutions/ai_factory_blueprints/direct_ai_execution/llm_inference_certification.md#deploying-the-vllm-appliance" %}}).

### Check the VM and Provide the Service Addresses

1. Open the new VM in **Cloud view**.
2. Confirm that it is **RUNNING** and record its IP address.
3. Connect from your laptop with the private key that matches the public key in your profile. For the example profile key, replace `<VLLM_VM_IP>` with the VM address and run:

   ```bash
   ssh -i "$HOME/.ssh/id_ed25519" "root@<VLLM_VM_IP>" nvidia-smi
   ```

   Confirm that the command lists the assigned GPU and its memory. If the GPU is not detected, ask the NCP operator to check the passthrough configuration before continuing.
4. Give the end user the API base URL and model ID. If you enabled the web application, also give the end user its address.

For the example ports, the addresses are:

* API base URL: `http://<VLLM_VM_IP>:8000/v1`.
* Web chat, if enabled: `http://<VLLM_VM_IP>:5000`.

Use the ports configured for the appliance. Complete the end-user checks below before handing over a ready service.

{{< image
  path="/images/poc/ai_poc/gpu_as_a_service/vm-running.png"
  alt="Running GPU VM owned by the tenant administrator" align="center" width="90%" mb="20px"
>}}

### Manage the VM

To stop the VM, select **Poweroff** in the VM actions and wait for **POWEROFF**. To start it again, select **Resume** and wait for **RUNNING**. Record the two state transitions. After the model initializes again, repeat the available-model and inference-request checks below. [VM Operations]({{% relref "product/virtual_machines_operation/virtual_machines/vm_instances.md#basic-virtual-machine-operations" %}})

When the service is no longer required, select the VM's **Delete** action and choose **Terminate**. Wait for termination to complete. If your PoC has one GPU, terminate this VM before assigning that GPU to another VM or a Kubernetes worker.

## End User

Get the API base URL and model ID from the tenant administrator. Connect to the PoC VPN and use `curl` for API requests. If the administrator supplies a web chat address, you can also use a browser.

### Check the Available Model

Set `VLLM_API_URL` to the API base URL supplied by the tenant administrator, including the configured port and `/v1`, for example `http://<VLLM_VM_IP>:8000/v1`:

```bash
export VLLM_API_URL="<API_BASE_URL>"
curl -fsS "$VLLM_API_URL/models"
```

Wait until the service responds and the `data` list contains the model. A connection error can occur while the appliance is starting. Ask the tenant administrator to check the service if initialization does not complete.

A model entry contains its ID, for example:

```json
{
  "object": "list",
  "data": [
    {"id": "Qwen/Qwen2.5-1.5B-Instruct", "object": "model"}
  ]
}
```

### Send an Inference Request

Use the model ID returned by `/v1/models`. This example uses `Qwen/Qwen2.5-1.5B-Instruct`:

```bash
curl -fsS "$VLLM_API_URL/chat/completions" \
  -H 'Content-Type: application/json' \
  -d '{
    "model": "Qwen/Qwen2.5-1.5B-Instruct",
    "messages": [{"role": "user", "content": "What is OpenNebula?"}],
    "max_tokens": 128
  }'
```

The response contains the model's answer under `choices[0].message.content`.

### Use the Web Chat

If the web application is enabled, open the supplied chat URL, for example `http://<VLLM_VM_IP>:5000`. Enter a prompt and wait for the answer.

{{< image
  path="/images/poc/ai_poc/gpu_as_a_service/end-user-chat.png"
  alt="An end user receives an answer from the vLLM web chat" align="center" width="90%" mb="20px"
>}}

## Next Steps

Continue to [Kubernetes as a Service]({{% relref "solutions/engineering_blueprints/ai_poc/gpu_k8s/" %}}) for GPU workloads on Kubernetes, or [Token Factory]({{% relref "solutions/engineering_blueprints/ai_poc/ai_inference/" %}}) for shared model access through LiteLLM.

## PoC Success Criteria

* [AI-SC2]({{% relref "solutions/engineering_blueprints/ee_poc/poc_success_criteria/#gpu-instances" %}}): Deploy a VM with GPU resources.
* [SC14]({{% relref "solutions/engineering_blueprints/ee_poc/poc_success_criteria/#virtual-machine-administration" %}}): Use VM power actions.
