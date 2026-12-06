# Chapter 5: Persistence via Scheduled Tasks and Rogue Accounts

[← Chapter 4](../04-credential-access-active-directory/) | [Main README](../../README.md) | [Chapter 6 →](../06-command-and-control-dns/)

- **Status:** Planned
- **ATT&CK tactics:** Persistence, Privilege Escalation
- **New in the network:** Sysmon on the Windows hosts

## Scenario

The attacker has access and wants to keep it, even if the passwords they stole get changed.

## 1. Attack

Planned: Create a scheduled task (T1053.005) and a new local account (T1136.001).

## 2. Detect

Planned: Alert on task creation (4698), account creation (4720) and Sysmon process events.

## 3. Remediate

Planned: Remove the persistence, then add monitoring for changes to privileged groups.

---

[← Chapter 4](../04-credential-access-active-directory/) | [Main README](../../README.md) | [Chapter 6 →](../06-command-and-control-dns/)
