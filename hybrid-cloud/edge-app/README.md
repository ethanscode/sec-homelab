# Edge store-and-forward collector

[← Hybrid Cloud](../) | [DIL outage test](../random/dil-outage-test/)

A small app for the Hybrid Cloud track. It runs on K3s at the edge site (edge-k3s01, 10.30.10.10) and plays a field system that has to keep working when the DIL link to HQ drops.

- **Collects** a simulated temperature reading every 5 seconds into a SQLite queue on the node's own disk.
- **Forwards** queued readings to HQ in batches. If the link is down, it backs off (5 s, 10 s, 20 s, then every 30 s) and keeps the readings queued.
- **Resyncs** automatically when the link returns, oldest first, until the queue is empty.
- **Shows** a dashboard on port 80 of the node, so edge users can still see their data with no link home.

Until the Azure side exists, HQ is `hq_receiver.py` on srv-web01. It stores each reading once, even if a batch is resent after a dropped reply, so delivery is at-least-once with an idempotent receiver.

| File | What it is |
|---|---|
| `app.py` | The collector. Python standard library only, so the stock `python:3.12-alpine` image runs it with no build or pip install. |
| `edge-app.yaml` | Namespace, 1 GiB local-path volume for the queue, Deployment, Service and Traefik Ingress. |
| `hq_receiver.py` | Stand-in for Azure, run on srv-web01 (port 8000). |

## Deploy

On srv-web01:

```bash
python3 hq_receiver.py
```

On edge-k3s01, from this folder:

```bash
kubectl create namespace edge-app
kubectl -n edge-app create configmap edge-app-code --from-file=app.py
kubectl apply -f edge-app.yaml
kubectl -n edge-app get pods -w
```

## Watch it

```bash
kubectl -n edge-app logs -f deploy/edge-collector
watch -n1 curl -s http://10.30.10.10/api/status
```

Each sync attempt logs one line, for example
`link=DOWN queued=42 synced_total=118`, so the queue climbing during an outage and draining afterwards shows up directly in the logs.

## Update the code

```bash
kubectl -n edge-app create configmap edge-app-code --from-file=app.py --dry-run=client -o yaml | kubectl apply -f -
kubectl -n edge-app rollout restart deploy/edge-collector
```

## DIL design choices

- **Local queue on local disk.** Readings survive outages and pod restarts.
- **`imagePullPolicy: IfNotPresent`.** The image is pulled once, so a restart during an outage doesn't need the link.
- **Local DHCP on R3.** Edge devices keep getting addresses with the link down.
- **Exponential backoff.** A dead link isn't hammered, and a degraded one isn't flooded.

## Security choices

The pod runs as a non-root user with a read-only root filesystem, all Linux capabilities dropped, no privilege escalation and no Kubernetes API token. Azure mode (`SYNC_MODE=azure-blob`) is built in for Phase 3. Its SAS token will come from a Kubernetes Secret, and the app already redacts it from logs and the dashboard.
