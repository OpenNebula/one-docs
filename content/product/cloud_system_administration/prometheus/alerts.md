---
title: "Alertmanager"

description: "Configure Alertmanager receivers and verify alert delivery from Prometheus."
categories:
pageintoc: ""
tags:
weight: "3"
---

<a id="monitor-alert-alertmanager"></a>

Prometheus evaluates alerting rules and sends firing alerts to Alertmanager. Alertmanager groups the alerts and routes notifications to receivers such as webhooks or email integrations. This guide shows how to configure a receiver, verify delivery, and route alerts in a high-availability (HA) deployment.

The commands below apply to a manual installation. To configure Alertmanager from an inventory, see [Observability with OneDeploy]({{% relref "product/cloud_system_administration/prometheus/onedeploy.md" %}}).

## Configure a Receiver

The opennebula-prometheus package includes Alertmanager. Its default configuration sends notifications to a webhook on port 5001 of the local Front-end. Run a listener there to use that endpoint, or configure the URL of your own receiver.

For a simple webhook setup, save the following configuration in `/etc/one/alertmanager/alertmanager.yml` on the Front-end. Replace the URL if your receiver runs elsewhere.

```yaml
route:
  receiver: webhook
  group_by: [alertname]
  group_wait: 30s
receivers:
  - name: webhook
    webhook_configs:
      - url: http://127.0.0.1:5001/
```

To validate the configuration and start Alertmanager, run the following commands as root on the Front-end.

```shell
amtool check-config /etc/one/alertmanager/alertmanager.yml
systemctl enable --now opennebula-alertmanager.service
```

If Alertmanager was already running when you changed the configuration, restart the service after validation to apply the change.

```shell
systemctl restart opennebula-alertmanager.service
```

If you use an existing Alertmanager deployment, configure the receiver on that deployment and configure Prometheus to send alerts to it.

For other receiver types and routing options, see the [Alertmanager configuration reference](https://prometheus.io/docs/alerting/latest/configuration/).

<a id="monitor-alert-rules"></a>

## Verify Alert Delivery

Use a temporary alert to check delivery from Prometheus through Alertmanager to your receiver. If you use custom routes, verify that they deliver alerts with the test label `severity: info` to the receiver you intend to check.

1. Save the test rule as `/etc/one/prometheus/delivery-test.yml`.

   ```yaml
   groups:
     - name: delivery_test
       rules:
         - alert: OpenNebulaMonitoringHeartbeat
           expr: vector(1)
           labels:
             severity: info
           annotations:
             summary: OpenNebula monitoring delivery test
   ```

2. Add `delivery-test.yml` to `rule_files` in `/etc/one/prometheus/prometheus.yml`. Keep the other entries. To apply the change, run these commands as root on the Front-end.

   ```shell
   promtool check rules /etc/one/prometheus/delivery-test.yml
   promtool check config /etc/one/prometheus/prometheus.yml
   systemctl restart opennebula-prometheus.service
   ```

3. In Prometheus, open **Alerts** and confirm that **OpenNebulaMonitoringHeartbeat** is **Firing**.
4. In the Alertmanager UI on port 9093, find the same alert. If it is missing, check the active Alertmanager endpoints in Prometheus at `/api/v1/alertmanagers`.
5. Verify that your receiver received the notification. With the example webhook, look for an HTTP POST containing `OpenNebulaMonitoringHeartbeat` in the listener logs after the configured group wait. If the alert appears in Alertmanager but delivery fails, check the route, receiver endpoint, and Alertmanager logs.
6. To stop the test, remove the rule file entry you added in step 2, validate the Prometheus configuration, and restart Prometheus.

For packaged and additional rules grouped by subsystem, see the [Alert Catalog]({{% relref "product/cloud_system_administration/prometheus/alert-catalog.md" %}}).

<a id="monitor-alert-alertmanager-ha"></a>

## Configure Alertmanager for High Availability

Run Alertmanager on each Front-end and use the same routing configuration on every instance. If your receiver uses the example loopback URL, run a webhook listener on each Front-end. Configure each Prometheus instance to send alerts to every Alertmanager on port 9093, as shown in [Configure Prometheus for High Availability]({{% relref "product/cloud_system_administration/prometheus/install.md#monitor-alert-ha" %}}).

Alertmanager peers communicate on port 9094 to deduplicate notifications. On each Front-end, create a systemd override that lists the other Front-ends as peers. The table shows the peer addresses for a three-Front-end deployment.

| **Front-end** | **Peer addresses** |
| --- | --- |
| 192.168.150.1 | 192.168.150.2:9094, 192.168.150.3:9094 |
| 192.168.150.2 | 192.168.150.1:9094, 192.168.150.3:9094 |
| 192.168.150.3 | 192.168.150.1:9094, 192.168.150.2:9094 |

For example, run the following commands as root on the second Front-end. On the other Front-ends, adjust the peer addresses before running the commands.

```shell
mkdir -p /etc/systemd/system/opennebula-alertmanager.service.d/
cat >/etc/systemd/system/opennebula-alertmanager.service.d/override.conf <<'EOF'
[Service]
ExecStart=
ExecStart=/usr/bin/alertmanager \
          --config.file=/etc/one/alertmanager/alertmanager.yml \
          --storage.path=/var/lib/alertmanager/data/ \
          --cluster.peer=192.168.150.1:9094 \
          --cluster.peer=192.168.150.3:9094
EOF
systemctl daemon-reload
systemctl restart opennebula-alertmanager.service
systemctl show opennebula-alertmanager.service -p ExecStart
```

You can also create the override with the following command.

```shell
systemctl edit opennebula-alertmanager.service
```

After restarting all three instances, check the cluster status on each Front-end.

```shell
curl -fsS http://localhost:9093/api/v2/status
```

Verify that the cluster status is ready and that the peer list includes all three Front-ends on each instance. For details about notification deduplication, see [High availability](https://prometheus.io/docs/alerting/latest/alertmanager/#high-availability) in the Alertmanager documentation.
