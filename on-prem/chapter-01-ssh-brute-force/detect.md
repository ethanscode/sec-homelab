# Chapter 1: Detect

[← Chapter 1](README.md) | [Attack](attack.md) | [Detect](detect.md) | [Remediate](remediate.md)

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

---

[← Chapter 1](README.md) | [Attack](attack.md) | [Detect](detect.md) | [Remediate](remediate.md)
