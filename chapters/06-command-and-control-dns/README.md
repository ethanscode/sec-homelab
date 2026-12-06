# Chapter 6: Command and Control over DNS

[← Chapter 5](../05-persistence-scheduled-tasks-accounts/) | [Main README](../../README.md) | [Chapter 7 →](../07-exfiltration-incident-response/)

- **Status:** Planned
- **ATT&CK tactics:** Command and Control
- **New in the network:** Snort IDS on a SPAN port

## Scenario

The attacker needs a quiet channel back to their own server, so they hide it in DNS, which almost every network allows out.

## 1. Attack

Planned: DNS tunneling for command and control (T1071.004).

## 2. Detect

Planned: Snort alerts plus Splunk searches for unusually long or frequent DNS queries. Snort also closes the reconnaissance gap from Chapter 1.

## 3. Remediate

Planned: Force all DNS through an internal resolver and block direct outbound DNS.

---

[← Chapter 5](../05-persistence-scheduled-tasks-accounts/) | [Main README](../../README.md) | [Chapter 7 →](../07-exfiltration-incident-response/)
