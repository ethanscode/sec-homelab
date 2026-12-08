# Chapter 1: Remediate

[← Chapter 1](README.md) | [Attack](attack.md) | [Detect](detect.md) | [Remediate](remediate.md)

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

[← Chapter 1](README.md) | [Attack](attack.md) | [Detect](detect.md) | [Remediate](remediate.md)
