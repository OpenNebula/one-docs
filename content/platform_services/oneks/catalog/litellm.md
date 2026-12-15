---
title: "LiteLLM"
linkTitle: "LiteLLM"
date: "2026-12-03"
description:
weight: "5"
type: docs
---

**LiteLLM** installs an LLM gateway and administration interface with a managed PostgreSQL database and persistent Longhorn storage. Configure model endpoints after installation to provide a gateway to your inference services, including OneLLM deployments.

| **Attribute** | **Value** |
| --- | --- |
| Application ID | `c2b44a26-62c9-5101-89d8-6687f8a90066` |
| Helm chart | `oci://ghcr.io/berriai/litellm/chart/litellm` |
| Chart version | `1.111.1` |
| Runtime image tag | `v1.111.1` |
| Default release name | `litellm` |
| Default target namespace | `litellm` |
| Create namespace | Enabled |

OneKS installs **LiteLLM PostgreSQL** and **Longhorn** as managed dependencies. PostgreSQL uses a `10Gi` persistent volume with the `longhorn` StorageClass. The database is installed in `litellm-postgresql`; an application hook copies its connection Secret into the LiteLLM namespace.

## Parameters

This application has no application-specific user inputs. During installation, provide the standard release name, target namespace, and namespace-creation option.

## Usage and Configuration

Install the application through [Managing Applications guide]({{% relref "platform_services/oneks/management/k8s_cluster_lifecycle_management.md#managing-applications" %}}) using the catalog ID shown above.

From the OpenNebula Front-end, retrieve the kubeconfig for the target K8s Cluster:

```shell
oneks show cluster <CLUSTER_ID> --kubeconfig > kubeconfig
```

After the application reaches `ready`, inspect the gateway workloads and Service, and the PostgreSQL workloads and persistent volume claim. The following example assumes that the application was installed with `litellm` as the target namespace; its managed PostgreSQL dependency uses `litellm-postgresql`:

```shell
KUBECONFIG=./kubeconfig kubectl get pods,services -n litellm
KUBECONFIG=./kubeconfig kubectl get pods,pvc -n litellm-postgresql
```

Open `http://<EXTERNAL_IP>:4000` in a web browser, using the external address shown for the gateway Service. Access it from a network that can reach that address.

Use the generated master-key Secret for administrative access. Its name is based on the installation's resource name prefix and ends in `-masterkey`; the key is `master-key`. Follow the [LiteLLM Proxy documentation](https://docs.litellm.ai/docs/proxy/quick_start) for configuring providers, model routes, and client access.

For the default release name and namespace, retrieve the master key with:

```shell
KUBECONFIG=./kubeconfig kubectl -n litellm \
  get secret litellm-masterkey -o jsonpath='{.data.master-key}' \
  | base64 --decode
printf '\n'
```

OneKS does not automatically register OneLLM deployments in LiteLLM. Configure their inference URLs and served model names after the deployments reach `RUNNING`. The default OneLLM served name is `onellm-<DEPLOYMENT_ID>`. LiteLLM configuration does not create Model Deployments or allocate inference workers.

Follow the [OneLLM integration guide]({{% relref "platform_services/onellm/integrations/litellm/overview.md" %}}) to register deployments manually, configure the gateway model identifier, and provide consumer access through LiteLLM.

## Persistent Data

LiteLLM stores configuration in its managed PostgreSQL database. Review database backups and persistent-volume handling before uninstalling the application. The PostgreSQL definition configures PVC deletion when its StatefulSet is deleted; application removal should not be treated as a backup or a migration procedure.
