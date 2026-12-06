# Chapter 4: Credential Access in Active Directory

[← Chapter 3](../03-lateral-movement-ssh-tunneling/) | [Main README](../../README.md) | [Chapter 5 →](../05-persistence-scheduled-tasks-accounts/)

- **Status:** Planned
- **ATT&CK tactics:** Credential Access, Discovery
- **New in the network:** A Windows domain controller and a Windows workstation

## Scenario

The company network gains a Windows domain. The attacker targets domain accounts, which unlock far more than a single Linux server.

## 1. Attack

Planned: Password spraying (T1110.003) and Kerberoasting (T1558.003).

## 2. Detect

Planned: Forward Windows Security logs to Splunk and alert on failed logons (4625) and unusual Kerberos ticket requests (4769).

## 3. Remediate

Planned: Account lockout policy, strong service account passwords, and removing unneeded service accounts.

---

[← Chapter 3](../03-lateral-movement-ssh-tunneling/) | [Main README](../../README.md) | [Chapter 5 →](../05-persistence-scheduled-tasks-accounts/)
