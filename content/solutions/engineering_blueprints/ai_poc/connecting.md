---

title: "Connecting to the PoC Infrastructure via VPN"
linkTitle: "VPN Connection"
description: ""
weight: 2

---

Use this guide to connect to the hosted PoC infrastructure through the VPN. Then sign into Sunstone as **ncp-operator** to create tenants for GPU as a Service, Kubernetes as a Service or Token Factory.

## Before Starting

This guide is part of the AI Factory PoC service provided by OpenNebula. If you are not already a participant, [contact the OpenNebula sales team](https://opennebula.io/contact/) to arrange it.

You connect with an OpenVPN profile file plus a personal username and password; setup takes about 5 minutes on any OS. Your PoC contact will send you the VPN credentials and the credentials for the OpenNebula **ncp-operator** account.

### What You Receive From Us

* A configuration profile file ending in `.ovpn` (contains your personal certificate)  
* Your **username**  
* Your **password**, sent through a separate channel from the file
* The Sunstone URL and the PoC networks reachable through the VPN
* The OpenNebula **ncp-operator** username and password for Sunstone

After connecting to the VPN, use **ncp-operator** to sign into Sunstone. Follow [Creating and Configuring Tenants]({{% relref "solutions/engineering_blueprints/ai_poc/access_permissions/" %}}) to create the tenant groups and their administrator accounts.

### What You Need

* An OpenVPN-compatible client (instructions per OS below)  
* A network that permits the VPN connection specified in your profile. Ask your PoC contact for the VPN protocol and port if your IT team needs them.
* Access to a Unix-like terminal (WSL on Windows) that can run commands like `curl`, `jq` or `ping`.

### What the VPN Gives You

The VPN provides access to the networks supplied for your PoC. With split tunneling, only traffic to those networks uses the VPN. Other internet traffic uses your regular connection.

## Windows

Use **OpenVPN Connect**; no route changes are needed.

1. Download and install OpenVPN Connect from [openvpn.net/client](https://openvpn.net/client/).  
2. Open the app and choose **Import Profile -> Upload File**.  
3. Drag your `.ovpn` file into the window, or click **Browse** and select it.  
4. Enter your **username** and click **Connect**.  
5. Enter your **password** when prompted. Optionally tick **Save password**.  
6. The status turns **Connected**. Go to *Verify the connection* below.

OpenVPN Connect keeps only one profile active at a time. Connecting to this profile disconnects any other OpenVPN profile you have open.

## macOS

Use **OpenVPN Connect** or **Tunnelblick**; both work without route changes.

**Option A: OpenVPN Connect**

1. Download and install OpenVPN Connect from [openvpn.net/client](https://openvpn.net/client/).  
2. Open the app and choose **Import Profile -> Upload File**, then drag in your `.ovpn` file.  
3. Enter your **username**, click **Connect**, then enter your **password**.  
4. The status turns **Connected**. Go to *Verify the connection* below.

**Option B: Tunnelblick (free)**

1. Download and install Tunnelblick from [tunnelblick.net](https://tunnelblick.net/).  
2. Double-click your `.ovpn` file and choose **Only Me** when asked who should use it.  
3. Click the Tunnelblick icon in the menu bar **-> Connect** with the profile name.  
4. Enter your **username** and **password**.  
5. In **VPN Details -> Settings**, keep **Route all IPv4 traffic through the VPN** unchecked (the default).

If you use **Viscosity**, keep **Send all traffic over VPN connection** unchecked in *Edit Connection -> Networking*.

## Linux

On NetworkManager you must tick one routing option, otherwise you lose internet access while connected. The openvpn command line needs no changes.

### Option A: NetworkManager (Ubuntu, Fedora and Most Desktops)

1. Install the OpenVPN plugin:  
   * Ubuntu/Debian: `sudo apt install network-manager-openvpn-gnome`
   * Fedora: `sudo dnf install NetworkManager-openvpn-gnome`
2. Open **Settings -> Network -> VPN -> +** **-> Import from file…** and select your `.ovpn` file.  
3. Enter your **username** and **password** in the Identity tab.  
4. Open the **IPv4** tab **-> Routes** and tick **Use this connection only for resources on its network**. Do the same in the **IPv6** tab.  
5. Click **Add** (or **Apply**), then switch the VPN on.

Same setup from the terminal (replace `<name>` with the connection name the import prints, and `<username>` with yours):

```shell
nmcli connection import type openvpn file your-profile.ovpn  
nmcli connection modify '<name>' vpn.user-name '<username>' ipv4.never-default yes ipv6.never-default yes
nmcli connection up '<name>' --ask
```
### Option B: OpenVPN Command Line

```shell
sudo apt install openvpn # Fedora: sudo dnf install openvpn  
sudo openvpn --config your-profile.ovpn  
```

Enter your username and password when prompted. Keep the terminal open while you work; press **Ctrl+C** to disconnect.

## Verify the Connection

Open the Sunstone URL provided by your PoC contact and confirm that the login screen appears. Check that you can still access the internet through your normal connection.

If Sunstone does not open, use the routing table to check that the networks supplied for your PoC are reachable through the VPN interface.

| **OS** | **Command** |
| --- | --- |
| Windows (PowerShell) | `route print -4` |
| macOS | `netstat -rn -f inet` |
| Linux | `ip route` |

{{< image
  pathDark="/images/quickstart/dark/sunstone_login_page.png"
  path="/images/quickstart/light/sunstone_login_page.png"
  alt="Sunstone login" align="center" width="50%" mb="20px"
>}}

If you can see this login prompt, continue with [Creating and Configuring Tenants]({{% relref "solutions/engineering_blueprints/ai_poc/access_permissions/" %}}).

## Troubleshooting

Most issues come from the local network or from another VPN running at the same time.

| **Symptom** | **Likely cause** | **What to do** |
| :---- | :---- | :---- |
| Connected, but no internet on Linux | NetworkManager sends all traffic through the VPN | Tick *Use this connection only for resources on its network* (IPv4 and IPv6), or run nmcli connection modify \<name\> ipv4.never-default yes ipv6.never-default yes, then reconnect |
| "Authentication failed" | Wrong username or password, or another person's profile | Check upper/lower case. Each profile only works with its own username |
| Connection times out, never connects | Your network blocks the VPN connection | Ask your IT team to allow the protocol and port supplied by your PoC contact, or try another network |
| Connected, but PoC IPs don't answer | Another VPN provides a competing route, or your local network overlaps a PoC network | Compare your routes with the networks supplied for your PoC. Contact your PoC contact if they overlap |
| Other OpenVPN profile disconnects | OpenVPN Connect runs one profile at a time | Expected. Switch profiles as needed |

If none of this helps, contact your OpenNebula PoC contact, sending us your OS, the client you use with a screenshot or the last lines of the client log.

## Security and Support

Your profile is personal: keep it private and don't share it, even with colleagues.

* Each person gets their own profile, username and password. Ask us for an extra one instead of sharing.  
* The `.ovpn` file contains your private key. Don't post it in chats, tickets or shared drives.  
* If you think your file or password was exposed, tell us and we will revoke it and issue a new one.  
* Access ends when the PoC ends; your profile stops working after that.

