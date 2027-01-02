---
title: Spot Instances & Elastic Scaling
description: Serve models on AWS EC2 Spot, GCP Spot VMs, Kubernetes spot pools, and your own machines, and keep replies going when a node is reclaimed.
---

Keep one small, stable machine for control. Do the heavy work on spot instances and machines you already own. When the cloud takes a node back, its replies continue on another worker.

## What happens when a node is reclaimed

```mermaid
sequenceDiagram
  accTitle: Spot failover
  accDescr: A spot worker saves encrypted checkpoints while a reply streams. On a reclaim notice it stops taking requests, pauses the reply and saves a last checkpoint. Control starts a new epoch, a healthy worker restores the checkpoint and finishes the reply, and a late packet from the old epoch is rejected.
  participant cloud as Cloud
  participant spot as Spot worker
  participant store as Checkpoint store
  participant control as Control
  participant healthy as Healthy worker
  Note over spot,control: Reply streams at epoch 7
  spot->>store: Encrypted checkpoints
  cloud->>spot: Reclaim notice
  spot->>control: Draining, no new requests
  spot->>spot: Pause the reply
  spot->>store: Last checkpoint
  control->>healthy: Resume at epoch 8
  store->>healthy: Restore the checkpoint
  healthy->>control: Reply continues
  spot--xhealthy: Late packet from epoch 7
  Note over healthy: Fence rejects the old epoch
```

1. **The worker gets its notice.** It stops taking new requests and starts to drain. Short replies finish where they are.
2. **Active replies move.** With [checkpoints on](#turn-on-checkpoints), the worker saves encrypted KV state as each reply streams. A healthy worker restores the latest checkpoint and carries on from there.
3. **The old node stays out.** Every recovery starts a new epoch. Packets that arrive late from the reclaimed node carry the old epoch, and the fence rejects them.

A node that vanishes with no warning skips step 1. Its replies resume from the last checkpoint, so you pay for the few tokens after it again.

Recovery needs somewhere to go. Keep enough spare capacity to hold the model without your largest spot node, or [turn on SSD streaming](/fdc-cli/models/execution-and-tuning/#run-a-model-bigger-than-memory) on a worker that can take over, at the speed its SSD allows, until a replacement joins.

## Plan the cluster

| Part | Where to run it | Why |
| --- | --- | --- |
| Control and etcd | A small on-demand machine, or three for high availability | It holds cluster state, so it has to stay up. |
| Target workers | Spot GPUs in one region | They share layers, so they need fast links to each other. |
| Prefill workers and drafters | The cheapest spot capacity nearby | They speed up the target, which carries on without them. |
| Home and office machines | Wherever they are, through a [relay](/fdc-cli/networking-and-scale/self-hosted-relay/) if they sit behind NAT | You already paid for them. |

## Prepare the worker image

Build one image and use it in every example below. It needs:

- FDC with the host components.
- `/etc/fdc/host.toml` with a `[worker]` section and no `[control]` section, so the node starts only a worker.
- The `worker.toml` it points to. Set `[control]` to `mode = "static"` with your control machine in `endpoints`. Set `[security]` to the `worker-cert.pem`, `worker-key.pem`, and `ca-cert.pem` that `fdc join` saves in `~/.fdc/contexts/default/`. [See the fields](/fdc-cli/networking-and-scale/networks-and-join-keys/#write-the-worker-config-yourself). `fdc join` also writes a starter config to `~/.fdc/hosts/default/`. These examples don't use it, because your image already has one.
- A boot step that writes a unique `worker_id` into `worker.toml` and creates a new key file for `[identity].peer_key_ref` before the host starts. Nodes built from one image would otherwise share an identity.
- An `[ephemeral]` section in `worker.toml`, so the worker watches for its reclaim notice and drains by itself. It's opt-in:

```toml
[ephemeral]
orphan_grace_millis = 300000
termination_action = "systemctl poweroff"

[ephemeral.notice_source]
kind = "file"
path = "/run/fdc-reclaim-notice"
```

All three settings are required, and a misspelled key stops the worker from starting.

- `notice_source` is where the reclaim notice appears. When it does, the worker drains and exits.
- `orphan_grace_millis` covers a worker that has lost its cluster. After this long with no control connection and no work, it runs `termination_action`, so a stranded node stops costing you money.
- `termination_action` is one program and its arguments, split on spaces. It runs without a shell, so put pipes, quotes, or `&&` in a script and name the script here.

| `kind` | Settings | Counts as a notice |
| --- | --- | --- |
| `file` | `path`. A relative path starts from the folder that holds `worker.toml`. | The file exists and isn't empty. |
| `http_probe` | `url` and `timeout_millis` | The URL returns status 200. |
| `sigusr1` | None. Linux and macOS only. | The worker process receives `SIGUSR1`. |

The HTTP probe sends no custom headers, which EC2's IMDSv2 and GCP's metadata server both require. On those clouds, have a small watcher write the notice file.

### GPU drivers and backends on spot instances

FDC doesn't install GPU drivers, so put them in the cloud base image, AMI, or container runtime. That could be an NVIDIA GPU AMI with the driver and CUDA runtime support, a ROCm image for AMD, or an image with the Intel GPU runtime. On Linux, the `cuda12` bundle needs NVIDIA driver `550.54.14` or later. v0.4.3 has no `hip` or `sycl` bundle, so its AMD and Intel nodes need a Vulkan driver. [See the bundles for each target](/fdc-cli/releases/downloads/#backend-bundles).

**Every node has the same GPU type.** Build the exact backend into the worker image, so nodes don't download it at boot. Name the backend instead of using `auto`, which checks the machine that builds the image.

```sh
sh ./install.sh --components host --backends cuda12
```

If the image already has the host package, run `fdc host install-backends --backends cuda12` instead.

**The pool mixes NVIDIA, AMD, Intel, or CPU-only nodes.** You have two options:

- **Build them all in.** List every backend the pool needs, such as `--backends cuda12,vulkan`. They install side by side.
- **Choose at boot.** Run this in your boot step, before `fdc host start`. Each node attaches only the bundles that match its own GPUs and drivers. Point it at the release on your [mirror](/fdc-cli/deployment/hosting-these-docs/#release-mirror) that matches the host in your image.

```sh
fdc host install-backends --backends auto \
  --release-url https://mirror.example.org/releases/download/v0.4.3
```

Either way, each node probes its hardware and reports its real memory and qualified accelerators when it joins. If a GPU is temporarily unreadable, the node retries it. [See how FDC handles mixed GPUs](/fdc-cli/networking-and-scale/hosts-and-hardware/#multi-gpu-and-mixed-hardware).

### Turn on checkpoints

Checkpoints are off until you configure them. To resume on a different machine, save them to an S3-compatible bucket that every worker can reach. Add this to each `worker.toml`:

```toml
[artifact_stores.checkpoints]
kind = "s3"
endpoint = "https://s3.us-east-1.amazonaws.com"
bucket = "my-fdc-checkpoints"
region = "us-east-1"
path_style = false
access_key_id_file = "secrets/s3-access-key-id"
secret_access_key_file = "secrets/s3-secret-access-key"

[state.checkpoint]
enabled = true
residency = "shared_durable"
store_name = "checkpoints"
kek_path = "secrets/checkpoint.key"
pause_headroom_millis = 500
max_blob_bytes = 67108864
```

`kek_path` is a file of 32 random bytes that encrypts every checkpoint. Give all the workers that share the bucket the same file:

```sh
(umask 077; head -c 32 /dev/urandom > checkpoint.key)
```

With `residency = "worker_local_only"`, checkpoints stay on the worker's own disk. Those survive a lost connection, but they leave with the node when it's reclaimed.

The [configuration reference](/fdc-cli/reference/configuration/#worker) covers the rest of both files. The cloud examples below are untested on live accounts, so reclaim a test node before you depend on them.

## Create a join key

Pick the kind of key that matches how your nodes start.

**One key for each node.** A single-use worker key enrolls without waiting for approval, which suits an autoscaler that can request a key for each new instance.

```sh
fdc invite create --ttl 3600 --max-uses 1 --role worker --pool spot-gpu
```

**One key for the whole group.** A reusable key lasts until its TTL runs out, and you approve each worker that uses it. Until you do, the node's `fdc join` output says `(worker approval pending)`.

```sh
fdc invite create --ttl 86400 --role worker --pool spot-gpu
fdc devices list
fdc devices approve DEVICE_ID
```

Store the key in your cloud's secret manager and replace it before the TTL ends. Keep it out of the image.

## AWS EC2 Spot

Use an Auto Scaling group with several instance types, such as `g5` and `g6`, so a shortage of one doesn't stop you scaling. Give the instance profile permission to read the secret.

**User data.** The node joins the network, then starts its worker.

```sh
#!/usr/bin/env bash
set -euo pipefail
export HOME=/root
export PATH="$HOME/.local/bin:$PATH"

(umask 077; aws secretsmanager get-secret-value \
  --secret-id fdc/spot-worker-join-key \
  --query SecretString --output text > /run/fdc-join-key)

fdc join --key-file /run/fdc-join-key --role worker
rm -f /run/fdc-join-key

systemd-run --unit=fdc-worker --setenv=HOME=/root \
  "$(command -v fdc)" host start --config /etc/fdc/host.toml
```

**Interruption watcher.** EC2 gives two minutes of notice. This script polls for it through IMDSv2, then drains the whole host. Run it as a service beside the worker, as the same user.

```sh
#!/usr/bin/env bash
set -euo pipefail
export HOME=/root
export PATH="$HOME/.local/bin:$PATH"
IMDS=http://169.254.169.254/latest

reclaimed() {
  local token
  token="$(curl -fsS -X PUT "$IMDS/api/token" \
    -H 'X-aws-ec2-metadata-token-ttl-seconds: 60')" &&
    curl -fsS -H "X-aws-ec2-metadata-token: $token" \
      "$IMDS/meta-data/spot/instance-action"
}

until reclaimed >/dev/null 2>&1; do sleep 5; done
fdc host stop --config /etc/fdc/host.toml
```

## GCP Spot VMs

Use a managed instance group with a Spot instance template. Give its service account access to the secret.

**Startup script.**

```sh
#!/usr/bin/env bash
set -euo pipefail
export HOME=/root
export PATH="$HOME/.local/bin:$PATH"

(umask 077; gcloud secrets versions access latest \
  --secret=fdc-spot-worker-join-key > /run/fdc-join-key)

fdc join --key-file /run/fdc-join-key --role worker
rm -f /run/fdc-join-key

systemd-run --unit=fdc-worker --setenv=HOME=/root \
  "$(command -v fdc)" host start --config /etc/fdc/host.toml
```

**Shutdown script.** Set it as the `shutdown-script` metadata key. GCP allows about 30 seconds, so a long reply is likely to finish on another worker.

```sh
#!/usr/bin/env bash
export HOME=/root
export PATH="$HOME/.local/bin:$PATH"
fdc host stop --config /etc/fdc/host.toml
```

## Kubernetes spot pools

Run control and etcd on an on-demand pool, and the workers on a spot pool. Put `host.toml` and `worker.toml` in a ConfigMap called `fdc-worker-config`.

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
      nodeSelector:
        cloud.google.com/gke-spot: "true"
        # On EKS: eks.amazonaws.com/capacityType: SPOT
      containers:
        - name: worker
          image: registry.example.org/fdc-worker:latest
          command: ["sh", "-c"]
          args:
            - |
              mkdir -p /var/lib/fdc && cp /etc/fdc/*.toml /var/lib/fdc/ &&
              fdc join --role worker &&
              exec fdc host start --config /var/lib/fdc/host.toml
          env:
            - name: FDC_JOIN_KEY
              valueFrom:
                secretKeyRef:
                  name: fdc-worker-join-key
                  key: join-key
          lifecycle:
            preStop:
              exec:
                command: ["fdc", "host", "stop", "--config", "/var/lib/fdc/host.toml"]
          volumeMounts:
            - name: config
              mountPath: /etc/fdc
              readOnly: true
          resources:
            requests:
              cpu: "4"
              memory: 16Gi
      volumes:
        - name: config
          configMap:
            name: fdc-worker-config
```

The ConfigMap is shared and read-only, and the host writes its management socket beside `host.toml`. That's why each Pod starts and stops from its own copy in `/var/lib/fdc`. Run your boot step right after the copy to set that Pod's `worker_id` and peer key. Relative paths in `worker.toml` start from the copy's folder. Each new Pod also joins as a new device. With a reusable key, approve it with `fdc devices approve`.

Replace the image with your own. Add a toleration if your spot pool has a taint, and a GPU limit if its nodes have GPUs.

`terminationGracePeriodSeconds` covers rollouts and scale-downs in full. When the cloud reclaims the node itself, its own notice is the limit: about two minutes on EC2 and 30 seconds on GCP.

To connect clusters or serve clients from outside, add the [relay and gateway manifests](/fdc-cli/deployment/kubernetes/).

## Home machines with cloud spot

Run a [self-hosted relay](/fdc-cli/networking-and-scale/self-hosted-relay/) on a small public VPS. Home machines and cloud workers both dial out to it, so you open no ports at home. Traffic stays encrypted end to end, and the relay only ever sees ciphertext.

To check it, set `admin_socket` to a local socket path in `relay.toml` and restart the relay. Then run this on the relay machine, as the user that runs the relay:

```sh
FDC_RELAY_CONFIG=/path/to/relay.toml fdc relay status
```

Without `admin_socket`, the relay still works, but status reports `configured_unreachable`.

A relayed hop takes two trips across the internet. Keep the layers of one model on one side, and give the other side its own replica group or prefill work.

## Scale as traffic changes

**Busier? Add nodes.** Raise the size of the Auto Scaling group, instance group, or Deployment. Each node reports its real memory and accelerators when it joins. FDC then uses it to hold more layers or to run another replica group. More replicas serve more requests at once, while more memory in a group lets it run a bigger model.

**Quieter? Drain nodes.** Scale the group down and let the shutdown hook move active replies. To take out one worker by hand:

```sh
fdc host drain WORKER_ID --deadline-millis 30000
```

**Idle? Sleep the deployment.** `SleepDeployment` in the control API gives the model's memory back, and `WakeDeployment` loads it again. The first request after a wake waits for that load.

**Spiky batch work? Queue it.** [Deadline jobs](/fdc-cli/workloads-and-security/deadline-jobs/) run when capacity frees up. Add `--allow-external-fallback` to let your policy send a job to an external API when the cluster can't finish it in time.

**Sharing a machine? Cap it.** This example keeps FDC to 16 GiB of memory and 100 GiB of disk. On a machine that joined the network, `--config` names the host file it started from:

```sh
fdc host limits --config /etc/fdc/host.toml \
  --max-memory-bytes 17179869184 --max-storage-bytes 107374182400
```

## Put cheap nodes to work

Each of these uses spare machines to speed up replies. All are opt-in, and each link shows the settings to add.

| Spare capacity | Use it for | What you get | What governs it |
| --- | --- | --- | --- |
| Small GPUs and CPU nodes | [Elastic leased drafters](/fdc-cli/models/execution-and-tuning/#draft-ahead-and-verify) | Several tokens from one pass of the target | Acceptance rate and round trip to the target |
| Mid-size GPUs | [Prefill and decode split](/fdc-cli/models/execution-and-tuning/#split-prompt-reading-from-replies) | Long prompts stop interrupting active replies | Bandwidth for the KV handoff |
| A few matched GPUs in one zone | [Ring context parallelism](/fdc-cli/models/execution-and-tuning/#split-prompt-reading-from-replies) | A sooner first token on very long prompts | Bandwidth around the ring |
| More replica groups | [Cache-affine routing](/fdc-cli/models/execution-and-tuning/#skip-repeated-prompt-work) | Repeat prompts go to the copy that has already read them | How much of each prompt repeats |

Keep all of them in the same region as the target.
