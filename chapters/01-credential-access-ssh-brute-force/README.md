# Chapter 1: Credential Access via SSH Brute Force

[Main README](../../README.md) | [Chapter 2 →](../02-lateral-movement-vulnerable-web-app/)

- **Status:** In progress
- **New in the network:** nothing, this chapter uses the [core lab](../../README.md#core-lab)
- **ATT&CK tactics:** Discovery, Credential Access
- **Tools:** Nmap, Hydra, Splunk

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

## 2. Detect

### Step 9: Count failed logins by source IP

```spl
index=main host=srv-web01 "Failed password"
| rex "from (?<src_ip>\S+) port"
| stats count by src_ip
```

Switching to the defender, I searched auth.log for failed SSH logins. `rex` pulls out the source IP and `stats` counts failures per IP: 19 failed attempts, all from 10.10.10.10.

![Failed logins by source IP](screenshots/09-splunk-failed-logins.png)

### Step 10: Check for a successful login

```spl
index=main host=srv-web01 "Accepted password"
| rex "for (?<user>\S+) from (?<src_ip>\S+)"
| table _time user src_ip
```

Failures alone are only an attempt, so I checked whether the same IP ever got in. It did: `cisco` logged in from 10.10.10.10, which makes this a confirmed compromise.

![Successful login from the attacker](screenshots/10-splunk-accepted-login.png)

### Step 11: Build a dashboard

I saved both searches as panels on a "SOC Overview - Core Lab" dashboard, so failed and successful SSH logins are visible at a glance without rerunning searches.

![Splunk SOC dashboard](screenshots/11-splunk-dashboard.png)

### Step 12: Alert on brute force

```spl
index=main host=srv-web01 "Failed password"
| rex "from (?<src_ip>\S+) port"
| stats count by src_ip
| where count > 10
```

| Setting | Value |
|---|---|
| Type | Scheduled |
| Schedule | Every minute (cron `* * * * *`) |
| Time range | Last 1 minute |
| Trigger | Number of results greater than 0 |
| Action | Add to Triggered Alerts |

A dashboard needs someone watching it, so I turned the failed-login search into an alert that runs every minute. When I reran the attack, the "ssh brute force detection" alert fired with 10.10.10.10 as the source.

![Triggered alert](screenshots/12-splunk-triggered-alert.png)

### Analyst triage

If this alert fired in a production SOC, I would handle it as follows:

1. **Severity: High.** Failed logins followed by a success from the same IP mean the attacker probably has access.
2. **Scope.** Check what the cisco account did after logging in (sudo use in auth.log, new users, cron jobs), and whether 10.10.10.10 tried any other hosts.
3. **Contain.** Block 10.10.10.10, end its active SSH sessions, and isolate the workstation it came from.
4. **Eradicate and recover.** Reset or remove the cisco account, then check the server for persistence.

### Detection gaps

- **The reconnaissance was nearly invisible.** The ping sweeps left no trace in Splunk, because nothing logs traffic between the VLANs. The service scan left only a single `Connection closed` line in auth.log, which is easy to miss. An IDS such as Snort on a SPAN port would catch the sweeps and the service scan.
- **The alert only catches noisy attacks.** A threshold of more than 10 failures a minute from one IP misses a slow brute force, or password spraying across many accounts. A longer window or a per-account count would help.
- **The alert misses the success.** A successful login after repeated failures is the most important event here, and it needs its own correlation search.
- **R1's logs carry a NAT'd source address.** Because of double NAT between the lab and Splunk, R1's syslog arrives from 192.168.122.10 rather than the router's own address.
- **Syslog over UDP can lose messages,** since UDP has no delivery guarantee.

## 3. Remediate

**Planned fixes:**

1. An ACL on R1 so the user VLAN can reach only the services it needs on the server VLAN, with SSH allowed only from a management subnet.
2. SSH key-based authentication only on srv-web01 (`PasswordAuthentication no`).
3. Replace the default credentials.

**Result after rerunning the attack:**

[To do: the ACL and SSH changes applied, the Hydra rerun, and what R1 and Splunk logged when the attack was blocked.]

## What I learned

- Inter-VLAN routing with no ACL lets any user machine reach the servers freely, so segmentation without filtering offers little protection.
- `rex` and `stats` turn raw log lines into evidence, and a saved search becomes automated detection once it's scheduled as an alert.
- Attackers trade speed against noise: a 256-address gateway sweep found the server network in seconds while generating very little traffic.

---

[Main README](../../README.md) | [Chapter 2 →](../02-lateral-movement-vulnerable-web-app/)
