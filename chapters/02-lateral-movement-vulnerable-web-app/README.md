# Chapter 2: Lateral Movement via a Vulnerable Web App

[← Chapter 1](../01-credential-access-ssh-brute-force/) | [Main README](../../README.md) | [Chapter 3 →](../03-lateral-movement-ssh-tunneling/)

- **Status:** Planned
- **ATT&CK tactics:** Lateral Movement, Execution
- **New in the network:** A deliberately vulnerable web app on srv-web01

## Scenario

Chapter 1's fix blocked SSH from the user VLAN, but users still need to reach the web server over HTTP. The attacker turns that allowed path into a way onto the server.

## 1. Attack

Planned: Exploit a vulnerable web app on srv-web01 to run commands on the server (T1210, T1059).

## 2. Detect

Planned: Forward the web server's access logs to Splunk and search for malicious requests.

## 3. Remediate

Planned: Fix the vulnerable code or remove the app, then rerun the exploit.

---

[← Chapter 1](../01-credential-access-ssh-brute-force/) | [Main README](../../README.md) | [Chapter 3 →](../03-lateral-movement-ssh-tunneling/)
