---
title: "Creating and Configuring Tenants"
linkTitle: "Multitenancy"
description: ""
weight: 3
---

This guide shows how to create tenants for three services in OpenNebula: **GPU as a Service**, **Kubernetes as a Service** and **Token Factory**. Kubernetes as a Service uses OneKS. Token Factory uses OneLLM, LiteLLM, and Open WebUI.

As **ncp-operator**, create each tenant's group and administrator, assign the service view, associate infrastructure resources through a VDC, and set quotas.

Start with the procedure for **GPU as a Service**, which creates `vm-tenant` from scratch. The [Tenants for OneKS and OneLLM](#tenants-for-oneks-and-onellm) section then gives the settings for the other two services.

The GPU as a Service example creates the following objects:

| **Object** | **Name or setting** | **Purpose** |
| --- | --- | --- |
| Group | `vm-tenant` | Groups the tenant's users and resources. |
| Group administrator | `vm-tenant-admin` | Manages the tenant's users and resources. |
| Sunstone view | **Cloud view** | Gives the tenant the interface for VM management. |
| Virtual network | `vm-public` | Connects the tenant's VMs. |
| Virtual Data Center (VDC) | `vm-tenant-vdc` | Gives the tenant access to selected Hosts, datastores and networks. |
| Group quota | **PCI Devices**: `1` | Limits the tenant's VMs to one non-network PCI device, such as a GPU. |

## Before Starting

Connect to the PoC VPN as described in the [Connection Guide]({{% relref "solutions/engineering_blueprints/ai_poc/connecting/" %}}). Sign into Sunstone as **ncp-operator** with **Admin** view.

The account must have permission to create groups, users, Virtual Networks and VDCs, assign resources, set group quotas and create ACL rules. The PoC team prepares the **Cloud view** for VM and Kubernetes management and the **AI Operator view** for Token Factory.

## Step 1: Create the Tenant Group and Administrator

1. Open **System -> Groups** and click **Create Group**.
2. Set the group name to `vm-tenant`.
3. Enable **Create an administrator user**.
4. Set the administrator username to `vm-tenant-admin`.
5. Select **core** authentication, then enter and confirm a password.
6. Click **Next** to open **Permissions**. Continue with Step 2 in the same wizard.

The wizard creates the user with `vm-tenant` as its primary group and makes it the administrator of that group.

{{< image
  path="/images/poc/ai_poc/multitenancy/group-admin.png"
  alt="Create a tenant group and its administrator" align="center" width="90%" mb="20px"
>}}

## Step 2: Assign Permissions and the Service View

In **Permissions**:

1. Under **Permissions - Create**, select **VMs** and clear the other options.
2. Leave the **Permissions - View** options cleared for this example.
3. Click **Next** to open **Views**.

The creation permission lets the tenant instantiate VMs. **Permissions - View** controls access to resources owned by other members of the group. The group administrator can manage the tenant's resources.

{{< image
  path="/images/poc/ai_poc/multitenancy/vm-permissions.png"
  alt="VM creation permission for the VM service" align="center" width="90%" mb="20px"
>}}

In **Views**, configure both group members and the administrator:

1. Under **Views - Groups**, set **Default view** to **Cloud view**. Enable **Cloud view** and disable the other views.
2. Under **Views - Admin**, set **Default view** to **Cloud view**. Enable **Cloud view** and disable the other views.
3. Continue to **System**, keep the default settings, and click **Finish**.

The view selects the Sunstone interface. The permissions determine which operations the user can perform. When [configuring access to Sunstone views]({{% relref "product/cloud_system_administration/multitenancy/fireedge_sunstone_views.md#fireedge-suns-views-configuring-access" %}}), set both view sections so the tenant administrator and group members use the assigned interface.

## Step 3: Create the Tenant Virtual Network

The PoC team supplies the network settings for the evaluation. Before you create a network, get its name, OpenNebula Cluster, driver, and host connection settings. For each IPv4 range, get the first address, size, and subnet mask. For public networks, also get the gateway and DNS servers. For a Kubernetes public network that will host LoadBalancer Services, get the Ethernet lease count.

As **ncp-operator**, open **Networks -> Virtual Networks -> Create Virtual Network**. Use the values supplied for your PoC. The screenshots in this step show a GPU VM public network example.

**General.** Enter the supplied **Name** and select the assigned **Cluster**. The example uses `vm-public` and `#0 default`. Click **Next** to open **Advanced options**.

{{< image
  path="/images/poc/ai_poc/multitenancy/network-general.png"
  alt="General settings for the example vm-public network on Cluster 0" align="center" width="90%" mb="20px"
>}}

**Configuration.** Select the [Virtual Network driver]({{% relref "product/cluster_configuration/networking_system/manage_vnets/" %}}) supplied for your PoC. For the **Bridged** example, leave **Use private host networking or a user-defined bridge** off, enter the supplied **Physical device**, enable **Custom name for bridge**, and enter the supplied **Bridge**. The screenshot uses `enp33s0f2np2` and `br0`. If the PoC uses a VLAN, use the driver and VLAN settings supplied for that network.

{{< image
  path="/images/poc/ai_poc/multitenancy/network-bridge.png"
  alt="Bridged public network example with physical device enp33s0f2np2 and custom bridge br0" align="center" width="90%" mb="20px"
>}}

**Addresses.** Click **Add Address Range** and select **IPv4**. Enter the supplied **First IPv4 address** and **Size**, then click **Accept**. In the GPU VM example, the first address is `10.16.6.120` and the size is `20`. This range supplies IP addresses for the tenant's VMs.

{{< image
  path="/images/poc/ai_poc/multitenancy/network-address-range.png"
  alt="GPU VM example IPv4 range starting at 10.16.6.120 with 20 addresses" align="center" width="90%" mb="20px"
>}}

**Context.** Enter the supplied **Network mask**, **Gateway**, and **DNS**. The example shows `255.255.255.0`, `10.16.6.1`, and `8.8.8.8`.

{{< image
  path="/images/poc/ai_poc/multitenancy/network-context.png"
  alt="Public network Context tab with the example mask, gateway, and DNS filled in" align="center" width="90%" mb="20px"
>}}

Click **Finish**, then open the saved network and check the settings and IPv4 range. For GPU as a Service, follow [Step 4](#step-4-assign-infrastructure-through-a-vdc) to add this network to the tenant VDC. For OneKS or OneLLM, continue with [Prepare the Public Network](#prepare-the-public-network) to check the LoadBalancer ranges, then prepare the private network.

## Step 4: Assign Infrastructure Through a VDC

A [VDC]({{% relref "product/cloud_system_administration/multitenancy/manage_vdcs/" %}}) associates the tenant group with the Hosts, datastores, and Virtual Networks that it can use. OpenNebula creates the infrastructure ACLs from the VDC assignments. Follow [Grant Access to Specific Resources](#grant-access-to-specific-resources) to share operator-owned appliance templates and images separately.

1. Open **System -> VDCs** and start the creation wizard.
2. Set the VDC name to `vm-tenant-vdc`.
3. In **Groups**, select `vm-tenant`.
4. In **Resources**, select the zone and the individual resources for this tenant:

   * Hosts with the required CPU, memory and an available GPU for PCI passthrough.
   * Compatible image and system datastores for the VM disks.
   * The public Virtual Network created in Step 3, called `vm-public` in the GPU VM example. For OneKS and OneLLM, add the public and private networks described below.

5. Save the VDC.

Use the Hosts and datastores supplied for your PoC.

Select individual Hosts, datastores and networks to control the allocation. Selecting an entire OpenNebula Cluster also gives access to that Cluster's networks and datastores.

{{< image
  path="/images/poc/ai_poc/multitenancy/vdc-group.png"
  alt="Associate the tenant group with its VDC" align="center" width="90%" mb="20px"
>}}

{{< image
  path="/images/poc/ai_poc/multitenancy/vdc-host-storage.png"
  alt="Select the VDC datastores and hosts" align="center" width="90%" mb="20px"
>}}

{{< image
  path="/images/poc/ai_poc/multitenancy/vdc-network.png"
  alt="Select the tenant virtual network for the VDC" align="center" width="90%" mb="20px"
>}}

Open the saved VDC and confirm that it contains `vm-tenant` and the selected resources.

{{< image
  path="/images/poc/ai_poc/multitenancy/vdc-saved.png"
  alt="Saved tenant VDC with its allocated resource counts" align="center" width="90%" mb="20px"
>}}

{{< image
  path="/images/poc/ai_poc/multitenancy/vdc-saved-group.png"
  alt="Tenant group associated with its saved VDC" align="center" width="90%" mb="20px"
>}}

The VDC grants access to infrastructure. It does not reserve a physical GPU.

## Step 5: Set the Tenant Quotas

Set a group quota to limit the GPU allocation across the tenant's VMs:

1. Open **System -> Groups** and select `vm-tenant`.
2. Open **Quota** and select **VM Quota**.
3. Under **Cluster ID**, select **@Global**.
4. Select **PCI Devices** as the identifier.
5. Set the value to `1` and click **Apply**.

This sets `PCI_DEV = 1` across the group's VMs. When the only non-network PCI devices requested are GPUs, the tenant can allocate one GPU. The quota counts device entries; it does not select a GPU model or limit GPU memory.

{{< image
  path="/images/poc/ai_poc/multitenancy/pci-quota.png"
  alt="Set the tenant group global PCI Devices quota to one" align="center" width="90%" mb="20px"
>}}

You can also set [usage quotas]({{% relref "product/cloud_system_administration/capacity_planning/quotas/" %}}) for CPU, memory and the number of VMs in **VM Quota**.

The `vm-tenant` setup is complete. Continue with [GPU as a Service]({{% relref "solutions/engineering_blueprints/ai_poc/gpu_vm/" %}}) to prepare the VM template and grant the tenant access to it.

## Tenants for OneKS and OneLLM

Follow Steps 1 to 5 with the names and views in the table. Use the Kubernetes network and quota instructions below for Steps 3 to 5.

| **Service** | **Tenant group** | **Group administrator** | **Sunstone view** | **VDC** |
| --- | --- | --- | --- | --- |
| Kubernetes as a Service | `k8s-tenant` | `k8s-tenant-admin` | **Cloud view** | `k8s-tenant-vdc` |
| Token Factory | `llm-tenant` | `llm-tenant-admin` | **AI Operator view** | `llm-tenant-vdc` |

### Permissions and Views

In Step 2, under **Permissions - Create**, select **VMs**, **Image**, **Template**, **Virtual router**, **Security group** and **Platform Resources**. Clear the other creation options. Keep the **Permissions - View** options cleared for this example.

OneKS creates images, VM templates, virtual routers and VMs for the Kubernetes infrastructure. **Platform Resources** includes the documents used for Clusters, node groups, models and deployments. VM creation permission is required for both services.

{{< image
  path="/images/poc/ai_poc/multitenancy/kubernetes-permissions.png"
  alt="Allow creation of the resources required by OneKS" align="center" width="90%" mb="20px"
>}}

Set the service view as the default and enabled view in both **Views - Groups** and **Views - Admin**. Disable the other views. For Kubernetes as a Service, select **Cloud view**. For Token Factory, select **AI Operator view** to manage Kubernetes and OneLLM model deployments.

### Kubernetes Services: OneKS and OneLLM

Use the settings supplied for the [public and private Virtual Networks]({{% relref "platform_services/oneks/getting_started/basic_configuration.md#public-and-private-virtual-networks" %}}) of each Kubernetes Cluster. The public network provides external connectivity. The private network connects the Cluster router, control-plane VMs, and worker VMs.

#### Prepare the Public Network

As **ncp-operator**, create the public Virtual Network using the settings supplied for the Kubernetes Cluster. Add the IPv4 range first so that it has ID `0`. [Step 3](#step-3-create-the-tenant-virtual-network) shows how to enter the network name, host connection settings, IPv4 range, and Context values. The Kubernetes screenshots show a separate example called `k8s-public`, with an IPv4 range starting at `10.16.6.140` and a size of `20`.

Before handing the network over to the tenant, the **ncp-operator** must create an Ethernet (`ETHER`) address range at ID `1` for Kubernetes `LoadBalancer` Services. For Token Factory, apply this requirement to the public network of each Cluster that hosts the inference gateway, LiteLLM, or Open WebUI.

| **Range type** | **Required ID** | **Purpose and capacity** |
| --- | --- | --- |
| IPv4 (`IP4`) | `0` | Supplies the service IP address. Leave one free IP address per LoadBalancer Service in addition to the addresses needed for cluster access. |
| Ethernet (`ETHER`) | `1` | Supplies a MAC address lease for the LoadBalancer's Virtual Router. Leave a free MAC lease for each LoadBalancer that needs a router. |

After adding the IPv4 range, open the public network and select **Address Ranges -> Add Address Range**. Set **Address range type** to **Ethernet / DHCP** and enter the supplied lease count in **Size**. For the setup shown, leave **Shared** off and **First MAC address** blank. Click **Accept**. The screenshot shows a size of `10`.

{{< image
  path="/images/poc/ai_poc/multitenancy/kubernetes-ether-create.png"
  alt="Ethernet address range example with size 10, Shared off, and First MAC address blank" align="center" width="90%" mb="20px"
>}}

Check the saved network against the [OneKS LoadBalancer network requirements]({{% relref "platform_services/oneks/management/configuration.md#public-virtual-network-for-loadbalancer-services" %}}). Confirm that **Address Ranges** shows IPv4 at ID `0` and Ethernet at ID `1`, with enough free leases in each range. Ask the PoC team to correct any mismatch before deploying the Services.

{{< image
  path="/images/poc/ai_poc/multitenancy/kubernetes-public-ranges.png"
  alt="Example k8s-public network with 20 IPv4 leases at ID 0 and 10 Ethernet leases at ID 1" align="center" width="90%" mb="20px"
>}}

The **Info** tab shows permissions for the public network. In this example, **Admin** is enabled for the owner of `k8s-public`.

{{< image
  path="/images/poc/ai_poc/multitenancy/kubernetes-public-network-permissions.png"
  alt="Public network k8s-public showing Admin permission enabled for its owner, ncp-operator" align="center" width="90%" mb="20px"
>}}

The Kubernetes Cloud Provider account also needs **ADMIN** permission on the LoadBalancer reservation network.

#### Prepare the Private Network

Open **Networks -> Virtual Networks -> Create Virtual Network**. In **General**, enter the supplied private network name and select the same OpenNebula Cluster as the public network. Click **Next**.

**Configuration.** Select the supplied driver. For the **Bridged** example, enable **Use private host networking or a user-defined bridge** and **Custom name for bridge**, then enter the supplied **Bridge**. The screenshot uses `natbr0`. The private network must connect all hosts where the Cluster VMs can run.

{{< image
  path="/images/poc/ai_poc/multitenancy/kubernetes-private-bridge.png"
  alt="Bridged private network example using the user-defined bridge natbr0" align="center" width="90%" mb="20px"
>}}

**Addresses.** Add an **IPv4** range and enter the supplied **First IPv4 address** and **Size**. The range must have enough addresses for the Cluster router, control plane, and workers. Check that the assigned subnet does not overlap the public network or the Kubernetes Pod and Service networks. The example starts at `192.168.160.1` and has `254` addresses.

{{< image
  path="/images/poc/ai_poc/multitenancy/kubernetes-private-address-range.png"
  alt="Example private IPv4 range starting at 192.168.160.1 with 254 addresses" align="center" width="90%" mb="20px"
>}}

**Context.** Enter the supplied **Network mask** and leave **Gateway** and **DNS** blank for this PoC setup. With the [OneKS private network configuration]({{% relref "platform_services/oneks/getting_started/basic_configuration.md#public-and-private-virtual-networks" %}}), the control plane and workers use the Virtual Router's private IP as their gateway. The screenshot shows a mask of `255.255.255.0`.

{{< image
  path="/images/poc/ai_poc/multitenancy/kubernetes-private-context.png"
  alt="Private network Context tab with the example mask filled in and Gateway and DNS blank" align="center" width="90%" mb="20px"
>}}

Click **Finish** and confirm the network has the assigned private IPv4 range. Follow [Step 4](#step-4-assign-infrastructure-through-a-vdc) to add both networks to the tenant VDC. Give the tenant administrator the names of the public and private networks and the OpenNebula Cluster to select in the OneKS wizard.

### Resource Access and Quotas

In Step 4, select Hosts and datastores with capacity for the Kubernetes control planes, workers and router VMs. For OneLLM, include capacity for both the LiteLLM service Cluster and the inference Cluster.

Use [Grant Access to Specific Resources](#grant-access-to-specific-resources) to give the tenant group **USE** on the assigned OpenNebula Cluster. This lets the tenant select that Cluster in the OneKS wizard. Assign the Cluster's eligible Hosts, datastores, and networks through the VDC.

In Step 5, size the CPU, memory and VM quotas for all the Kubernetes VMs required by the service. The PCI quota applies to GPUs attached to workers. A worker can use one GPU for several model deployments when GPU sharing is configured.

## Grant Access to Specific Resources

As **ncp-operator**, use the tenant group created for the selected service. Record the IDs of the VM template and the images referenced by its disks. For OneKS and Token Factory, also record the ID of the physical OpenNebula Cluster assigned to the tenant.

| **Service** | **Resource type** | **Rule to create** |
| --- | --- | --- |
| GPU as a Service | **Virtual Machine Template**, **Image** | Grant **USE** on the prepared vLLM template and each image it references. |
| Kubernetes as a Service or Token Factory | **Virtual Machine Template**, **Image** | Grant **USE** on the supplied OneKS appliance template and each image it references. |
| Kubernetes as a Service or Token Factory | **Cluster** | Grant **USE** on the assigned OpenNebula Cluster that the tenant selects in the OneKS wizard. |

Create a separate rule for each resource ID:

1. In Sunstone's **Admin** view, open **System -> ACLs -> Create ACL** and choose **From Form**.
2. In **Users**, choose **A group** and select the tenant group that receives access.
3. In **Resources**, select the resource type from the table. In **Resource identifier**, set **Scope** to **Identifier** and enter the resource's numeric ID.
4. In **Rights**, select **USE**. In **Zone**, select the zone that contains the resource.
5. Check the tenant group, resource type and ID, right, and zone in **Summary**. Click **Finish**, then confirm the rule appears in the ACL list.

In the wizard, **A group** identifies who receives access. The **Identifier** scope selects the specific object that the group can use. The screenshots illustrate two different PoC resources. Use the group and IDs assigned to your PoC.

{{< image
  path="/images/poc/ai_poc/kubernetes_as_a_service/acl-template-identifier.png"
  alt="Sunstone ACL wizard with Identifier scope selected and an example template ID entered" align="center" width="90%" mb="20px"
>}}

{{< image
  path="/images/poc/ai_poc/gpu_as_a_service/acl-template-summary.png"
  alt="Sunstone ACL summary confirming USE access for the VM tenant group on a specific template" align="center" width="90%" mb="20px"
>}}

Keep the appliance objects owned by the operator. If the evaluation requires exclusive access, review the objects' group and other permissions and [check existing ACLs in Sunstone]({{% relref "product/cloud_system_administration/multitenancy/chmod.md#managing-acls-via-sunstone" %}}), because grants are cumulative.

Before handing over, check access in the tenant administrator's service view. For GPU as a Service, confirm the template is available to instantiate and check that its disk images are **READY**. For Kubernetes as a Service or Token Factory, confirm that the assigned Cluster and networks appear in the OneKS creation wizard. The tenant's first VM or Cluster deployment confirms that its permissions, image access, and VDC resources work together.

## Next Steps

Give the tenant administrator the Sunstone address, username and password, and the names of the assigned networks. Then continue with the service guide:

* [GPU as a Service]({{% relref "solutions/engineering_blueprints/ai_poc/gpu_vm/" %}}): as **ncp-operator**, import the appliance, configure its GPU VM template, and grant `vm-tenant` access. The tenant administrator then creates the VM.
* [Kubernetes as a Service]({{% relref "solutions/engineering_blueprints/ai_poc/gpu_k8s/" %}}): grant `k8s-tenant` access to the OneKS appliance. The tenant administrator then creates the Kubernetes Cluster.
* [Token Factory]({{% relref "solutions/engineering_blueprints/ai_poc/ai_inference/" %}}): grant `llm-tenant` access to the OneKS appliance. The tenant administrator then creates the service and inference Clusters.

## PoC Success Criteria

This guide covers the configuration steps for these PoC success criteria:

* [SC16]({{% relref "solutions/engineering_blueprints/ee_poc/poc_success_criteria/#platform-administration" %}}): Create additional users.
* [SC17]({{% relref "solutions/engineering_blueprints/ee_poc/poc_success_criteria/#platform-administration" %}}): Create additional groups.
* [SC19]({{% relref "solutions/engineering_blueprints/ee_poc/poc_success_criteria/#platform-administration" %}}): Create a VDC and assign it to a group.
* [SC20]({{% relref "solutions/engineering_blueprints/ee_poc/poc_success_criteria/#platform-administration" %}}): Create and assign quotas to groups.
