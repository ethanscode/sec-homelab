# Chapter 3: Lateral Movement via SSH Tunneling

[← Chapter 2](../02-lateral-movement-vulnerable-web-app/) | [Main README](../../README.md) | [Chapter 4 →](../04-credential-access-active-directory/)

- **Status:** Planned
- **ATT&CK tactics:** Lateral Movement, Command and Control
- **New in the network:** srv-db01, a database server in VLAN 20

## Scenario

The attacker now controls srv-web01, which is allowed to talk to the new database server. They tunnel through it to reach a service that's blocked from the user VLAN.

## 1. Attack

Planned: Use SSH port forwarding through srv-web01 to reach srv-db01 (T1572).

## 2. Detect

Planned: Look for unexpected connections from srv-web01 to srv-db01 and for port forwarding in the server logs.

## 3. Remediate

Planned: Disable SSH forwarding on the servers and restrict which hosts can reach the database.

---

[← Chapter 2](../02-lateral-movement-vulnerable-web-app/) | [Main README](../../README.md) | [Chapter 4 →](../04-credential-access-active-directory/)
