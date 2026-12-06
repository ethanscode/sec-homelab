# sec-home-lab

Just a lil' lab environment in Cisco Modeling Labs (CML) to practice with.  
Attacks and networks will start simple and get more sophisticated. 

## Chapters

Each chapter: **Attack** → **Detect** → **Remediate**.

| # | Chapter | Attack | Adds | Status |
|---|---|---|---|---|
| 1 | [SSH Brute Force](chapters/01-credential-access-ssh-brute-force/) | Find server VLAN, brute-force SSH | Core lab | In progress |
| 2 | [Vulnerable Web App](chapters/02-lateral-movement-vulnerable-web-app/) | Exploit web app over allowed HTTP | Vulnerable app on srv-web01 | Planned |
| 3 | [SSH Tunneling](chapters/03-lateral-movement-ssh-tunneling/) | Tunnel to a hidden database | srv-db01 (VLAN 20) | Planned |
| 4 | [Active Directory](chapters/04-credential-access-active-directory/) | Password spraying, Kerberoasting | Windows DC + workstation | Planned |
| 5 | [Persistence](chapters/05-persistence-scheduled-tasks-accounts/) | Scheduled tasks, rogue accounts | Sysmon | Planned |
| 6 | [DNS C2](chapters/06-command-and-control-dns/) | C2 over DNS | Snort on SPAN port | Planned |
| 7 | [Exfiltration + IR](chapters/07-exfiltration-incident-response/) | Steal data, investigate end to end | — | Planned |

Chapters 2–7 may change.

## Core lab

![core lab network map](screenshots/core-lab-network-map.png)

| Node | Role | Address |
|---|---|---|
| R1 | Router: NAT, inter-VLAN, DHCP | 10.10.10.1, 10.10.20.1 |
| SW1 | Switch, 802.1Q trunk to R1 | — |
| kali | Attacker, VLAN 10 | 10.10.10.10 |
| srv-web01 | Ubuntu server, VLAN 20 | 10.10.20.10 |
| splunk-server | Splunk Enterprise | 192.168.122.181 |


- **VLANs:** Users 10.10.10.0/24, Servers 10.10.20.0/24, router on a stick.
- **Logs:** R1 syslog → UDP 5514; srv-web01 forwarder (`auth.log`, `syslog`) → TCP 9997.
- **Platform:** CML 2.11 + Splunk VM on KVM (Arch Linux).


## Safety

Isolated lab I own. Credentials are lab defaults.

