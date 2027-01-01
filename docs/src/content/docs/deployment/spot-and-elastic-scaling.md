---
title: Spot Instances & Elastic Scaling
description: Run FDC across AWS EC2 Spot, GCP Spot VMs, Kubernetes preemptible node pools, and home hardware — and scale compute safely as demand changes.
---

FDC is built for heterogeneous, churn-prone compute. You do **not** need a matched cluster of expensive on-demand GPUs: keep one small, stable control plane (with durable `etcd`), and attach cheap **spot, preemptible, or spare owned machines** as workers.

## Why spot instances work well with FDC

- **Preemption-safe workers (`[ephemeral]`):** Opt-in ephemeral worker mode lets short-lived nodes join, serve, and vanish cleanly without poisoning placement.
- **No dropped turns on drain/migration:** Encrypted incremental KV checkpoints, pre-copy live migration, and graceful drain hand active requests off to healthy workers before a reclaimed instance terminates.
- **Epoch fencing:** Reconnecting or stale nodes carry an older epoch and are fenced out immediately — they cannot corrupt an in-flight answer.
- **Serverless-style idle scaling:** `SleepDeployment` and `WakeDeployment` release idle memory residency when traffic drops and wake on demand.
- **Async overflow with optional fallback:** Durable deadline jobs queue batch work with explicit deadlines and retention, with optional policy-gated external API fallback when provisioned capacity cannot finish in time.
- **Oversized models without huge VRAM:** Bounded NVMe/SSD streaming lets smaller nodes run models larger than RAM/VRAM (clearly trading throughput for fit — sequential SSD read bandwidth governs cold-layer token latency).

## Architecture pattern

Keep **stateful authority** on a small, stable instance (or HA trio), and run **stateless/ephemeral workers** on spot capacity:

```text
[ Stable Control + etcd ]  <-- mTLS -->  [ Spot GPU / CPU Worker Pool (Target + Prefill) ]
         (small, on-demand)               [ Spot Small-GPU / CPU Workers (Optional Drafters) ]
                                          [ Owned Home / Office Machines (via Relay if NAT) ]
```

Mint a reusable, approval-gated or TTL-bounded worker invite on control:

```sh
fdc invite create --ttl 86400 --role worker --pool spot-gpu
```

Store the resulting join key in your cloud secret manager (never bake it into a public VM image).

## Example 1: AWS EC2 Spot (Auto Scaling Group + graceful drain)

Launch a mixed-instance Auto Scaling Group (`c7i`/`g5`/`g6` spot) with an instance startup script that enrolls the node automatically, plus a termination-notice watcher using **IMDSv2** so FDC drains cleanly inside the 2-minute EC2 Spot interruption window.

**User data (cloud-init / boot script):**

```sh
#!/usr/bin/env bash
set -euo pipefail

curl -fsSL https://raw.githubusercontent.com/0markill/fdc-cli/main/install.sh | sh -s -- --components host
export PATH="$HOME/.local/bin:$PATH"

# Fetch your short-lived or rotated join key from AWS Secrets Manager
aws secretsmanager get-secret-value \
  --secret-id fdc/spot-worker-join-key \
  --query SecretString --output text > /run/fdc-join-key
chmod 600 /run/fdc-join-key

fdc join --key-file /run/fdc-join-key --role worker
rm -f /run/fdc-join-key
```

**Spot interruption drain hook (systemd timer or lightweight background loop):**

```sh
#!/usr/bin/env bash
set -euo pipefail

TOKEN="$(curl -fsS -X PUT "http://169.254.169.254/latest/api/token" \
  -H "X-aws-ec2-metadata-token-ttl-seconds: 60")"

if curl -fsS -H "X-aws-ec2-metadata-token: $TOKEN" \
  "http://169.254.169.254/latest/meta-data/spot/instance-action" >/dev/null 2>&1; then
  # Drain gracefully before EC2 terminates the node (within 2 minutes)
  fdc host stop
fi
```

## Example 2: GCP Spot VMs (Managed Instance Group + shutdown script)

Use a GCP Managed Instance Group running **Spot VMs** with a startup script fetching the join key from Secret Manager and a **shutdown script** that drains FDC gracefully during GCP's preemption notice (~30s window).

**Startup script:**

```sh
#!/usr/bin/env bash
set -euo pipefail

curl -fsSL https://raw.githubusercontent.com/0markill/fdc-cli/main/install.sh | sh -s -- --components host
export PATH="$HOME/.local/bin:$PATH"

gcloud secrets versions access latest --secret=fdc-spot-worker-join-key > /run/fdc-join-key
chmod 600 /run/fdc-join-key
fdc join --key-file /run/fdc-join-key --role worker
rm -f /run/fdc-join-key
```

**Shutdown script (`metadata: shutdown-script`):**

```sh
#!/usr/bin/env bash
set -euo pipefail
export PATH="$HOME/.local/bin:$PATH"
fdc host stop
```

## Example 3: Kubernetes Spot / Preemptible node pools

Run control + `etcd` on an on-demand node pool, and schedule FDC workers onto a tainted spot node pool with enough `terminationGracePeriodSeconds` for graceful drain and checkpoint handoff:

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: fdc-spot-worker
spec:
  replicas: 4
  selector:
    matchLabels:
      app: fdc-spot-worker
  template:
    metadata:
      labels:
        app: fdc-spot-worker
    spec:
      terminationGracePeriodSeconds: 90
      tolerations:
        - key: "node.kubernetes.io/spot"
          operator: "Exists"
          effect: "NoSchedule"
      nodeSelector:
        workload: fdc-spot
      containers:
        - name: worker
          image: ghcr.io/your-org/fdc-worker:latest
          env:
            - name: FDC_JOIN_KEY
              valueFrom:
                secretKeyRef:
                  name: fdc-worker-join-key
                  key: join-key
          lifecycle:
            preStop:
              exec:
                command: ["sh", "-c", "fdc host stop"]
          resources:
            requests:
              cpu: "4"
              memory: "16Gi"
```

Pair this with the relay and gateway manifests in [Kubernetes deployment](/fdc-cli/deployment/kubernetes/) when bridging multiple clusters or serving external clients.

## Example 4: Hybrid home + cloud spot (across NAT)

If your control plane or spare Apple Silicon / desktop GPU sits behind home or office NAT, run a self-hosted [`fdc-relay`](/fdc-cli/networking-and-scale/self-hosted-relay/) on one tiny public VPS (or Kubernetes LoadBalancer). Both home nodes and cloud spot workers dial out to the relay with end-to-end mTLS ciphertext — the relay never sees prompts, outputs, or keys.

```sh
# Check live aggregate relay health (serving / disabled / configured_unreachable)
fdc relay status
```

## How to scale as traffic grows

1. **Add capacity horizontally:** Scale the spot ASG/MIG/Deployment up — each new node joins with `fdc join`, reports real measured memory/accelerators, and becomes eligible for pooling or replica groups. Use `fdc host limits --max-memory-bytes ... --max-storage-bytes ...` when sharing a host with other workloads.
2. **Scale down to zero idle memory:** Use `SleepDeployment` / `WakeDeployment` for low-traffic deployments instead of paying for hot idle VRAM.
3. **Use cheaper extra nodes for speedups (opt-in):**
   - Enable **elastic leased drafters** (`performance_enhancements`) so smaller/cheaper spot workers draft tokens ahead while the larger target verifies in one parallel pass.
   - Enable **Prefill / Decode splitting** and **ring context parallelism** (`performance_enhancements`) to dedicate burst spot nodes to heavy prompts while keeping interactive decode smooth.
   - Enable **cache-affine routing** (`prompt_cache_key`) to keep warm prefix KV hits on the same worker group.
   - Keep **exact prefix reuse** on (it is default-on).
4. **Absorb spikes with deadline jobs:** Route non-interactive batch work through [`fdc job submit`](/fdc-cli/workloads-and-security/deadline-jobs/) with explicit deadlines and optional external API fallback (`--allow-external-fallback`) rather than over-provisioning peak spot GPUs.

## Honest tradeoffs

- **Match opt-in tuning to your workload:** Speculative drafters reduce decode latency when a fast drafter predicts the target accurately over a low-RTT link. P/D split and ring context keep interactive token streaming smooth when large prompts arrive alongside active chats. Enable them under `performance_enhancements = [...]` and tune against your actual model and hardware.
- **Cross-cloud bandwidth & RTT:** Multi-region layer pooling adds network latency per pipeline cut. Prefer keeping layers of one replica group in the same LAN/region, and use separate replica groups or the gateway across regions.
- **SSD streaming pace:** Running an oversized model from NVMe avoids OOM crashes, but token latency tracks sequential disk read speed.
