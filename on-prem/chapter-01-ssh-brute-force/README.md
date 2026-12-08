# Chapter 1: SSH Brute Force

[← On-Prem](../)

![Core lab network map](screenshots/core-lab-network-map.png)

**[Attack](attack.md) | [Detect](detect.md) | [Remediate](remediate.md)**

| Node | Role | Address |
|---|---|---|
| R1 | Router: NAT, inter-VLAN, DHCP | 10.10.10.1, 10.10.20.1 |
| SW1 | Switch, 802.1Q trunk to R1 | — |
| kali | Attacker, VLAN 10 | 10.10.10.10 |
| srv-web01 | Ubuntu server, VLAN 20 | 10.10.20.10 |
| splunk-server | Splunk Enterprise | 192.168.122.181 |
