# Chapter 1: Attack

[← Chapter 1](README.md) | [Attack](attack.md) | [Detect](detect.md) | [Remediate](remediate.md)

## Scenario

Assumed breach: the attacker already controls a machine on the user VLAN, such as a phished workstation, and knows nothing else about the network. The goal is to find something valuable and get into it.

## 1. Attack

### Step 1: Start the lab

I started the core lab in CML: Kali on the user VLAN, srv-web01 on the server VLAN, and R1 routing between them. As the attacker, I pretend I can't see this map.

![CML lab canvas](screenshots/01-cml-canvas.png)

### Step 2: Do network recon in Kali

```bash
ip a
ip route
```

First I checked where I'd landed. DHCP gave me 10.10.10.10/24, and my default gateway is 10.10.10.1.

<img src="screenshots/02-kali-ip-a-route.png" alt="ip a and ip route on Kali" width="65%">

### Step 3: Sweep my own subnet

```bash
sudo nmap -sn 10.10.10.0/24
```

I ping-swept my own subnet to see who else lives here. Only the gateway and I answered, so nothing worth attacking is on this subnet.

<img src="screenshots/03-nmap-sweep-users.png" alt="Ping sweep of the user subnet" width="37%">

### Step 4: Look for other networks

```bash
sudo nmap -sn 10.10.0-255.1
```

Gateways usually sit on .1, so I probed the .1 address of every 10.10.x.0/24 network. 256 pings took seconds and turned up a second gateway at 10.10.20.1, which is much quieter than sweeping all 65,536 addresses.

<img src="screenshots/04-nmap-gateway-sweep.png" alt="Gateway sweep across 10.10.x.1" width="40%">

### Step 5: Sweep the new subnet

```bash
sudo nmap -sn 10.10.20.0/24
```

I swept the newly found 10.10.20.0/24 network and found one host, srv-web01 at 10.10.20.10.

<img src="screenshots/05-nmap-sweep-servers.png" alt="Ping sweep of the server subnet" width="37%">

### Step 6: Find out what the server runs

```bash
sudo nmap -sV 10.10.20.10
```

I ran a service scan to see what I could attack. Port 22 was open, running OpenSSH 9.6p1 (Ubuntu 3ubuntu13.20), and nothing on R1 blocked me from reaching it.

<img src="screenshots/06-nmap-service-scan.png" alt="Nmap service scan of srv-web01" width="54%">

### Step 7: Check what my scans left behind

I checked Splunk to see how loud I'd been. The ping sweeps left no trace, but the service scan's SSH probe shows up in auth.log as `Connection closed by 10.10.10.10 port 55662`. That's a partial detection gap: the evidence exists, but nothing would flag it.

![Pre-auth trace of the scan in Splunk](screenshots/07-splunk-preauth-traces.png)

### Step 8: Brute-force SSH

```bash
printf "root\nadmin\nubuntu\ncisco\n" > usernames.txt
printf "123456\npassword\nadmin\nletmein\ncisco\n" > passwords.txt
hydra -L usernames.txt -P passwords.txt ssh://10.10.20.10 -t 4 -V
```

I ran Hydra with short lists of common usernames and passwords. It found `cisco:cisco`, the default for this server image. A real attacker who spotted Cisco gear would add vendor defaults to their lists, and SecLists has lists for exactly that.

<img src="screenshots/08-hydra-brute-force.png" alt="Hydra brute force finds cisco:cisco" width="57%">

### ATT&CK mapping

| Stage | Technique | ID |
|---|---|---|
| Ping sweeps | Remote System Discovery | T1018 |
| Service scan | Network Service Discovery | T1046 |
| Hydra password guessing | Brute Force: Password Guessing | T1110.001 |
| Login with default credentials | Valid Accounts: Default Accounts | T1078.001 |
| Access over SSH | Remote Services: SSH | T1021.004 |

---

[← Chapter 1](README.md) | [Attack](attack.md) | [Detect](detect.md) | [Remediate](remediate.md)
