---
title: "Manage Service Certificates"
linkTitle: "Service Certificates"
date: "2026-12-17"
description: "Issue, renew, and replace TLS certificates signed by the OpenNebula Zone certificate authority."
weight: "7"
---

Each OpenNebula Zone has a certificate authority (CA) that signs TLS server certificates. With `onecert`, you can give clients one CA certificate to trust across multiple services and Hosts. The [Veeam integration]({{% relref "product/cluster_configuration/backup_system/veeam.md" %}}) uses it for oVirtAPI and OneBEX by default.

## Establish Trust in the Zone CA

When the Zone has no CA, `oned` creates a 4096-bit RSA CA at startup. In a high-availability (HA) deployment, the leader creates it and Raft replicates it to the other Front-ends. The CA is valid for 20 years. Plan to replace it before it expires. You do not need to run `onecert init` during installation.

Any authenticated user can export the public CA certificate. Run these commands on a trusted Front-end and compare the SHA-256 fingerprint with the copy you distribute to clients.

```shell
onecert ca > zone-ca.pem
openssl x509 -in zone-ca.pem -noout -subject -dates -fingerprint -sha256
```

Import `zone-ca.pem` into the trust store of each client that connects to these services. In a federation, repeat this step for each Zone the client uses.

{{< alert title="Protect the CA private key" type="warning" >}}
The Zone database stores the CA private key unencrypted. Restrict access to the database, its replicas, and backups. Anyone with the key can sign certificates that your clients trust.
{{< /alert >}}

## Issue a Local Certificate

Run `onecert` as the `oneadmin` system user on the server that will use the certificate. Signing requires an OpenNebula account in the `oneadmin` group. For example, to serve a local application named `reports` at `reports.example.com`, replace the example service name and address with your own.

```shell
onecert issue reports --host reports.example.com
onecert check reports
```

Configure the application to use `/var/lib/one/pki/reports.crt` and `/var/lib/one/pki/reports.key`, then reload it. The private key has mode `0600`. Make sure the service can read it. `onecert` sends a certificate signing request (CSR) to `oned` and keeps the private key on the server. An RSA CA uses 3072-bit RSA service keys by default. An EC CA uses ECDSA P-256 service keys.

The certificate covers the local fully qualified domain name (FQDN), hostname, extra names and IP addresses supplied with `--host`, resolved addresses, `localhost`, and `127.0.0.1`. Include any alias or virtual IP address that clients use. Use a comma-separated list for multiple entries.

Certificates are valid for 90 days. Repeating `issue` keeps a matching certificate unless fewer than 30 days remain, a requested name or address is missing, the key or certificate is missing or invalid, or the signing CA has changed. If `oned` is unreachable, `onecert` can keep an unexpired certificate with a matching key. Use `--force` to require a new certificate.

## Renew Local Certificates

Local issuance creates `/var/lib/one/pki/renewal/<service>.conf`. The record stores extra names and an optional executable hook. To register a hook, supply the absolute path of a script that reloads your application and that `oneadmin` can execute.

```shell
onecert issue reports --hook /usr/local/bin/reload-reports
```

The `issue` command records the hook even if the certificate is still valid. It does not run the hook. During renewal, `onecert renew` runs the hook after replacing the certificate. If the hook fails, the next renewal retries it even if the certificate is still valid.

The `opennebula-ovirtapi` service starts `opennebula-pki.timer`. For other deployments, enable the daily timer as root on each server that holds local certificates.

```shell
systemctl enable --now opennebula-pki.timer
systemctl list-timers opennebula-pki.timer
```

The timer runs `onecert renew` as `oneadmin`. **All local renewal records on a server use the same default endpoint.** Make sure it reaches the Zone that issued the certificates. Check `/var/lib/one/.one/one_endpoint` and any `ONE_XMLRPC` override in the renewal service. For a separate oVirtAPI server, follow the [endpoint checks]({{% relref "product/cluster_configuration/backup_system/veeam.md#ovirtapi-certificates" %}}).

To troubleshoot, run `onecert check` as `oneadmin` and inspect `journalctl -u opennebula-pki.service`. After correcting the problem, run `onecert renew` and check again. Verify the certificate presented by the running service separately. To stop automatic renewal for a service, remove its renewal record. Issuing locally again recreates the record.

## Issue a Certificate on a Host

From the Front-end, use `--target` with a Host that `oneadmin` can reach over SSH without a password. For example, to issue the OneBEX certificate of a Host in advance, run the following command with your Host name.

```shell
onecert issue onebex --target kvm01.example.com
```

The Front-end generates the key and CSR and copies the signed certificate and key to `/var/lib/one/pki/` on the Host. The Host name supplied with `--target` replaces the local hostname and FQDN when building the list of names. Use `--host` for additional names.

Remote issuance creates no local renewal record. Repeat the command with the same names to check for renewal. The [OneBEX backup workflow]({{% relref "product/cluster_configuration/backup_system/veeam.md#41-configure-tls-on-the-hosts" %}}) does this before each interactive backup. OneBEX loads the certificate when it starts.

## Replace the Zone CA

{{< alert title="Plan a maintenance window" type="warning" >}}
Replacing the CA clears the issuance log and changes the trust anchor for every service in the Zone. Clients that trust only the old CA will reject new certificates. Replacing the CA does not remove the old CA from client trust stores.
{{< /alert >}}

1. Run `onecert list` and inventory the services, Hosts, and clients that need updating. Save the list before replacing the CA.
2. As the OpenNebula user `oneadmin`, run `onecert init --force` for a new RSA CA or `onecert init --force --key-type ec` for an ECDSA P-256 CA. Run this once per Zone.
3. Export and verify the new CA certificate with `onecert ca`. Update client trust stores, including Veeam.
4. Run `onecert renew` on every server with local renewal records. Reload services that have no hook. Repeat remote issuance for each Host and reload the service, or let OneBEX refresh its certificate before the next backup.
5. Check the certificates served to clients and remove the old CA from their trust stores after the transition.

See the [`onecert` command reference](https://docs.opennebula.io/doc/{{< version >}}/cli/onecert.1.html) and [Zone CA API]({{% relref "product/integration_references/system_interfaces/api.md#zone-certificate-authority" %}}) for options and permissions.
