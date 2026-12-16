---
title: "Operations"
linkTitle: "Operations"
date: "2026-10-14"
categories:
tags:
type: docs
weight: "4"
aliases:
  - /solutions/integration_blueprints/open_ondemand/configuration/
  - /solutions/integration_blueprints/open_ondemand/operations/
---

## Use the Portal

1. Open the address of `OOD_URL` in a web browser.
2. Accept the certificate warning. The certificate is self-signed.
3. Sign in with the LDAP user name and password.

{{< image path="/images/slurm/open_ondemand/ood_login.png"
alt="Login page of Open OnDemand" align="center" width="80%" mb="20px" >}}

### Tools for Users

| **Menu** | **Tool** | **What users do** |
|------|------|---------------|
| Files | Home Directory | Browse, upload, download and delete files. |
| Jobs | Active Jobs | See their jobs on every Cluster and cancel them. |
| Jobs | Project Manager | Create projects with launchers that submit a job script to a Cluster. |
| Jobs | Job Composer | Create a job from a script or a template and submit it to a Cluster. |
| Clusters | `<name>` Shell Access | Open a terminal on the controller of a Cluster. |
| Clusters | System Status | See the available nodes, processors and GPUs of each Cluster, and the number of running and queued jobs. |

The Job Composer is deprecated in Open OnDemand 4.1. It gets only critical fixes and stays available as a legacy feature until Open OnDemand 5.0. Use the Project Manager for new jobs.

The portal has no remote desktop, because the OneSlurm workers have no VNC server.

{{< image path="/images/slurm/open_ondemand/ood_files.png"
alt="Files app of Open OnDemand with the home of the user" align="center" width="90%" mb="20px" >}}

* A file uploaded in **Files** is on every Cluster at once, because they share `/home`.
* **Open in Terminal** opens a terminal on the first Cluster of the list.

{{< image path="/images/slurm/open_ondemand/ood_shell.png"
alt="Terminal on the controller of a Cluster, with a job submitted with sbatch" align="center" width="90%" mb="20px" >}}

Jobs submitted from the terminal or from the Project Manager appear in **Active Jobs**.

{{< image path="/images/slurm/open_ondemand/ood_active_jobs.png"
alt="Active Jobs with a running job on the cpu Cluster" align="center" width="90%" mb="20px" >}}

### Run a Job with the Project Manager

The following steps submit a job script that is already in a directory of the home directory, for example `/home/<user>/hello/hello.sh`:

1. Open **Jobs -> Project Manager** and click **Create a new project**.
2. Enter a project name and the absolute path of the directory, then click **Save**.
3. Open the project and click **New Launcher**. Enter a name in **Launcher Name** and click **Save**.
4. Click **Edit** on the launcher. Check the **Cluster** and the **Script**, then click **Save form**.
5. Click **Launch**. The job appears in **Active Jobs**, and Slurm writes its output file in the project directory.

{{< image path="/images/slurm/open_ondemand/ood_project_manager.png"
alt="Project of the Project Manager with a launcher and its job" align="center" width="90%" mb="20px" >}}

## Add Users

1. Create the user in the LDAP server of the Clusters.
2. Create the home directory on the NFS export, owned by the user, with mode `700`.

**The portal needs no change.** If the user signs in before the home directory exists, the portal shows **Home directory not found**. Create the home directory, then the user clicks **Restart Web Server** on that page.

## Change the Clusters

You can add or remove Clusters on a running portal.

Before you add a Cluster:

* Check that its controller is running. The portal saves its SSH host key at this step.
* If the Cluster is on another network, attach that network to the VM first.

Then:

1. In Sunstone, open the VM.
2. Go to **Configuration -> Update configuration -> Context -> Context Custom Variables**.
3. Edit `ONEAPP_SLURM_CLUSTERS_LIST`. Use one Cluster per line, or separate them with spaces.
4. Save the change.

The appliance configures the portal again in about three minutes. Removed Clusters disappear from the portal, and new Clusters appear in its menus.

{{< alert title="Note" type="info" >}}
After **Update configuration**, OneGate does not answer the VM until it reboots, so `OOD_URL` and `OOD_ERROR` keep their old values. Read the result in `/var/log/one-appliance/configure.log` in the VM. This is a known issue of the `one-context` package 7.4.0.
{{< /alert >}}

## Security

The ports that the portal uses are in [Requirements]({{% relref "platform_services/slurm/integrations/open_ondemand/requirements#network-ports" %}}).

### LDAP Without TLS

The portal connects to LDAP with `ldap://`, like OneSlurm. **Passwords travel without encryption between the portal and the LDAP server.** Keep the portal, the Clusters and the LDAP server on a private network.

### SSH to the Portal VM

Only `root` can open an SSH session on the portal VM, with the key of the OpenNebula user that created it. LDAP users cannot use SSH or copy files to the portal VM. They use the portal or a Cluster controller.

## Next Steps

If something does not work, refer to [Troubleshooting and Limitations]({{% relref "platform_services/slurm/integrations/open_ondemand/troubleshooting" %}}).
