# DIL outage test: store and forward

[← Hybrid Cloud](../../) | [Edge app](../../edge-app/)

This test cut the link between the main site and the edge site, then checked that no data was lost.

### 1. Baseline

![Topology with HQ and edge logs side by side](screenshots/01-baseline-link-up_marked.png)

The edge sends one reading every 5 s and HQ receives each one. The totals match (124).

### 2. Link cut

![Topology with the R1–R3 DIL link marked as cut](screenshots/line_down_marked.png)

![R1 shutting e0/2 while the edge switches to link=DOWN](screenshots/02-link-cut_marked.png)

R1 shuts e0/2. OSPF drops R3, HQ goes quiet, and the edge starts queuing.

### 3. Outage

![Edge queue climbing from 7 to 22](screenshots/03-outage-queue-climbing_marked.png)

Readings pile up on the edge's own disk (7 → 22). Retries back off to every 30 s. The errors change from timeouts to "host unreachable" once R3's OSPF timer expires.

### 4. Link restored

![OSPF back to FULL and 34 readings arriving at HQ](screenshots/04-link-restored_marked.png)

OSPF returns to FULL. On its next retry, the edge sends all 34 queued readings at once. The 20 s wait comes from the app's backoff, not from the network.

## Results

| Measure | Result |
| --- | --- |
| Link down | about 2 min 35 s |
| Backlog delivered | 34 readings in one batch |
| Readings lost | 0 |
| Duplicates | 0 |
