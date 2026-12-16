---
title: "Kubernetes as a Service"
linkTitle: "Kubernetes as a Service"
description: ""
weight: 5
---

Use [OneKS]({{% relref "platform_services/oneks/" %}}) to provide a Kubernetes Cluster with a GPU worker. The NCP operator prepares access to the appliance, the tenant administrator manages the Cluster, and the end user runs GPU workloads with `kubectl`.

| **Role** | **Interface** | **Work** |
| --- | --- | --- |
| NCP operator | Sunstone **Admin** view | Prepare the tenant resources and grant access to the OneKS appliance template and image. |
| Tenant administrator | Sunstone **Cloud view** and `kubectl` | Create the Cluster and GPU worker, install GPU Operator, and provide Kubernetes access. |
| End user | `kubectl` | Submit a GPU workload, read its result, and delete the workload. |

## Before Starting

Connect to the PoC VPN as described in the [Connection Guide]({{% relref "solutions/engineering_blueprints/ai_poc/connecting/" %}}). The **ncp-operator** must complete [Multitenancy]({{% relref "solutions/engineering_blueprints/ai_poc/access_permissions/" %}}) for the OneKS service. This includes the group and administrator, **Cloud view**, public and private networks, VDC resources and quotas.

This guide uses `k8s-tenant` and `k8s-tenant-admin` as example names. Use the names and network settings supplied for your tenant.

The PoC team provides an available GPU, the worker profiles, and access to the **NVIDIA GPU Operator** application. The tenant administrator and end user need `kubectl` on their local machines. Follow the [Kubernetes installation instructions](https://kubernetes.io/docs/tasks/tools/) for your operating system. Use a client version compatible with the Cluster.

For LLM inference through LiteLLM, follow [Token Factory]({{% relref "solutions/engineering_blueprints/ai_poc/ai_inference/" %}}). That service uses OneLLM Ready to install its GPU software stack. This page describes the standalone Kubernetes service.

## NCP Operator

Complete the shared [Kubernetes network preparation]({{% relref "solutions/engineering_blueprints/ai_poc/access_permissions.md#kubernetes-services-oneks-and-onellm" %}}). Locate the supplied OneKS VM template and image, and check that the image is **READY** in a datastore available to the tenant through the VDC.

### Grant the Tenant Appliance Access

Grant the Kubernetes tenant group **USE** on the supplied OneKS appliance template and its images. Confirm that the group also has **USE** on the physical OpenNebula Cluster assigned to the evaluation. [Grant Access to Specific Resources]({{% relref "solutions/engineering_blueprints/ai_poc/access_permissions.md#grant-access-to-specific-resources" %}})

Give the tenant administrator their account details, the assigned network names, the OpenNebula Cluster, and the GPU worker flavour and capacity.

## Tenant Administrator

Sign in with the tenant administrator account in the **Cloud view** prepared for the PoC. Use **Kubernetes -> K8s Clusters**.

### Step 1: Create the Kubernetes Cluster

Use the assigned public and private networks and the Kubernetes version and control-plane resources supplied for your PoC. Wait for the Cluster to reach `RUNNING`. [Create a New K8s Cluster]({{% relref "platform_services/oneks/getting_started/quick_start.md#create-a-new-k8s-cluster" %}})

### Step 2: Add a GPU Worker

Create a GPU node group using the supplied flavour from the **OneLLM Workers** family. The PoC team configures this flavour with PCI passthrough for the assigned GPU. If you also need a CPU-only node group, use the supplied **General Purpose** flavour. [Add Worker Capacity]({{% relref "platform_services/oneks/getting_started/quick_start.md#add-worker-capacity" %}})

Wait for the node group and Cluster to return to `RUNNING`. Verify that Kubernetes can use the assigned GPU in Step 4. If the check fails, ask the NCP operator to confirm the GPU assignment under **PCI** in the worker VM details.

### Step 3: Install NVIDIA GPU Operator

Install the catalog application in the Kubernetes Cluster and wait for it to become **Ready**. The checks below use `gpu-operator` as the target namespace. [NVIDIA GPU Operator catalog entry]({{% relref "platform_services/oneks/catalog/nvidia_gpu_operator.md" %}})

### Step 4: Verify the Cluster and GPU

Retrieve the administrative kubeconfig, save it as `oneks-admin.conf`, and use it to inspect node readiness and GPU capacity. [Retrieve the Kubeconfig]({{% relref "platform_services/oneks/getting_started/quick_start.md#retrieve-the-kubeconfig" %}})

```shell
export KUBECONFIG="$PWD/oneks-admin.conf"
kubectl get nodes
kubectl -n gpu-operator get pods
kubectl get nodes \
  -o 'custom-columns=NAME:.metadata.name,GPU:.status.allocatable.nvidia\.com/gpu'
```

Record the **Ready** control plane and GPU worker, the GPU Operator workload status, and a positive allocatable `nvidia.com/gpu` value on the worker. Validation Pods can finish with **Completed** status.

### Step 5: Provide End-User Access

Prepare the user's Kubernetes identity, namespace, and kubeconfig. Use `oneks-admin.conf` for administrative steps and save the user's separate kubeconfig as `oneks-user.conf`. [Multi-tenant Access to OneKS Managed Kubernetes Clusters]({{% relref "platform_services/oneks/management/multi_tenant.md" %}})

For the VectorAdd test, the user's Kubernetes role needs permission to create, get, list, watch, patch, update and delete Jobs, to get, list and watch Pods and Events, and to read Pod logs in the assigned namespace. Give the user the tenant kubeconfig and namespace, and verify that the Kubernetes API is reachable over the PoC VPN and one GPU resource is available.

## End User

Use the kubeconfig and namespace supplied by the tenant administrator. You do not need Sunstone to run this procedure.

### Step 1: Connect to Kubernetes

Save your kubeconfig as `oneks-user.conf`. In the same directory, run:

```shell
chmod 600 oneks-user.conf
export KUBECONFIG="$PWD/oneks-user.conf"
export WORKLOAD_NAMESPACE="gpu-workloads"
kubectl -n "$WORKLOAD_NAMESPACE" get pods
```

Replace `gpu-workloads` with your assigned namespace. An empty Pod list is valid when you have not submitted any workloads.

### Step 2: Submit the VectorAdd Test

Save the following manifest as `vector-add.yaml`. The Job requests one GPU resource and runs a CUDA vector-addition test.

```yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: cuda-vectoradd
spec:
  backoffLimit: 0
  template:
    spec:
      restartPolicy: Never
      securityContext:
        runAsNonRoot: true
        runAsUser: 1000
        seccompProfile:
          type: RuntimeDefault
      containers:
        - name: cuda-vectoradd
          image: nvcr.io/nvidia/k8s/cuda-sample:vectoradd-cuda12.5.0-ubuntu22.04
          securityContext:
            allowPrivilegeEscalation: false
            capabilities:
              drop: ["ALL"]
          resources:
            limits:
              nvidia.com/gpu: 1
```

Submit the Job and watch its Pod:

```shell
kubectl -n "$WORKLOAD_NAMESPACE" apply -f vector-add.yaml
kubectl -n "$WORKLOAD_NAMESPACE" get pods -l job-name=cuda-vectoradd -w
```

The Pod changes to **Completed**. Example output:

```default
NAME                   READY   STATUS              RESTARTS   AGE
cuda-vectoradd-kkxll    0/1     ContainerCreating   0          5s
cuda-vectoradd-kkxll    0/1     Completed           0          8s
```

Press **Ctrl-C** to stop watching, then read the log:

```shell
kubectl -n "$WORKLOAD_NAMESPACE" logs job/cuda-vectoradd
```

The successful test reports:

```default
[Vector addition of 50000 elements]
Copy input data from the host memory to the CUDA device
CUDA kernel launch with 196 blocks of 256 threads
Copy output data from the CUDA device to the host memory
Test PASSED
Done
```

**Test PASSED** confirms that the workload ran its CUDA computation on the GPU and checked the result.

If the Job does not complete, inspect its Pod and events:

```shell
kubectl -n "$WORKLOAD_NAMESPACE" get pods -l job-name=cuda-vectoradd
kubectl -n "$WORKLOAD_NAMESPACE" describe pods -l job-name=cuda-vectoradd
```

A Pending Pod can indicate that no GPU resource is free. Give the tenant administrator the Pod status and events if you need help.

### Step 3: Delete the Test Workload

```shell
kubectl -n "$WORKLOAD_NAMESPACE" delete -f vector-add.yaml
```

This removes the test Job and its Pod and releases the GPU resource for another workload.

## Next Steps

The tenant administrator can manage node groups and applications in OneKS. End users can submit other workloads within their assigned Kubernetes permissions and available resources.

For LLM model deployment and consumption through LiteLLM, use the separate [Token Factory]({{% relref "solutions/engineering_blueprints/ai_poc/ai_inference/" %}}).

## PoC Success Criteria

Completing this guide covers these PoC success criteria:

* [AI-SC7]({{% relref "solutions/engineering_blueprints/ee_poc/poc_success_criteria/#managed-kubernetes" %}}): Deploy a GPU-enabled Kubernetes Cluster.
* [AI-SC8]({{% relref "solutions/engineering_blueprints/ee_poc/poc_success_criteria/#managed-kubernetes" %}}): Schedule a Kubernetes GPU workload.
* [AI-SC9]({{% relref "solutions/engineering_blueprints/ee_poc/poc_success_criteria/#managed-kubernetes" %}}): Validate NVIDIA GPU Operator integration.
