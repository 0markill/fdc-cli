---
title: Use cases
description: Set up FDC for home automation, a shared office, an air-gapped financial desk, coding agents, several sites, or a model too big for one machine.
---

Each setup on this page combines features FDC already has. You get the commands to start with, links to the full steps, and the limits to plan around.

| What you want to do | Machines it suits |
| --- | --- |
| [Run a private home assistant](#home-automation) | A Mac, a mini PC, and a gaming PC on one network |
| [Share models across an office](#shared-office-or-small-team) | Spare workstations and a GPU server |
| [Work with financial data offline](#air-gapped-financial-desk) | A GPU server and workstations on a closed network |
| [Run coding agents on your own models](#coding-agents-on-your-own-machines) | A laptop, a desktop GPU, and a spare server |
| [Connect sites and add cloud GPUs](#several-sites-and-cloud-bursts) | Home, office, and cloud machines on separate networks |
| [Run a model too big for one machine](#a-model-too-big-for-one-machine) | Any mix of Macs, NVIDIA GPUs, and CPU servers |

:::note[Steps marked "main branch"]
These use code that landed after v0.4.1, so they aren't in the v0.4.1 download. They are decision models, gateway routes to your own clusters, `kv_creation_tier_placement`, `bounded_draft_kv`, and `branched_eagle3`. `fdc advise`, `performance_enhancements_add`, and the worker config that `fdc join` writes are new since v0.4.1 too. Everything else on this page is in v0.4.1. [Read about the changes since v0.4.1](/fdc-cli/releases/whats-new/#on-the-engines-main-branch)
:::

## Home automation

FDC runs the models on machines in your home. Your automation hub or script reads the sensors, sends requests to FDC over HTTPS, and switches the devices. FDC doesn't connect to the devices itself.

```mermaid
flowchart LR
  accTitle: Home automation with FDC
  accDescr: Sensors and voice clips go to your hub or script. It sends requests to control on your home network, which runs them on a Mac, a mini PC, and a gaming PC. The answer goes back to the hub, which switches the devices.
  inputs[Sensors and<br/>voice clips]
  hub[Your hub or script]
  devices[Lights, heating,<br/>notifications]
  subgraph home[FDC on your home network]
    control[Mini PC<br/>control and CPU worker]
    mac[Mac<br/>worker]
    gpu[Gaming PC<br/>GPU worker]
    control <--> mac
    control <--> gpu
    mac <--> gpu
  end
  inputs --> hub
  hub <-->|request and answer| control
  hub --> devices
  class gpu vram
```

### Connect your machines

Run control on a machine that stays on, and [give it an address on your network](/fdc-cli/networking-and-scale/networks-and-join-keys/#create-a-cell). Create one key for each of the other machines:

```sh
fdc invite create --ttl 3600 --max-uses 1 --role worker
```

On the new machine, join. FDC writes a config for the worker:

```sh
fdc join --key-file ./join-key.txt --role worker
```

[Set its network address](/fdc-cli/networking-and-scale/networks-and-join-keys/#start-a-worker-after-it-joins) in `~/.fdc/hosts/default/worker.toml`, then start it:

```sh
fdc host start --config ~/.fdc/hosts/default/host.toml
```

As you add machines, run `fdc advise`. It measures your cluster and [tells you what to change](/fdc-cli/models/execution-and-tuning/#ask-fdc-what-to-change).

To free a gaming PC before you play, run `fdc host drain WORKER_ID --deadline-millis 30000`, then stop the host. To share only part of its memory, [set a limit](/fdc-cli/networking-and-scale/hosts-and-hardware/#placement-and-limits).

Your hub sends its requests to control's [`api_https`](/fdc-cli/reference/configuration/#control) address with an access token. This one lasts 30 days:

```sh
fdc token create --ttl 2592000
```

### Sort events with a decision model

*Main branch.* A [decision model](/fdc-cli/models/deploying-models/#serve-a-decision-model), also called a System One model, picks from options you write and gives a probability for each one. It doesn't write a reply, so your script has no text to interpret.

```sh
curl -sS --cacert ./control-ca.pem \
  -H "Authorization: Bearer $FDC_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "small-decider",
    "state": {
      "sensor": "back door",
      "event": "opened",
      "time": "02:14",
      "mode": "night"
    },
    "questions": {
      "action": {
        "type": "choice",
        "criteria": {
          "ignore": "Normal for this time and mode",
          "notify": "Unusual, but it can wait",
          "wake": "Someone should check right now"
        }
      }
    }
  }' \
  https://control.example.org:8443/v1/systemone
```

Have your script act only when the top probability is above a limit you choose, and send a notification when it isn't. With an LFM3 decision model, you can also set `abstain_below` so that it can answer "I don't know".

Models make mistakes. Keep smoke alarms, locks, and heating limits on fixed rules that don't depend on one.

### Transcribe voice notes

Use a speech model that comes as two GGUF files: the model, and a projector that turns sound into something the model can read. The projector's name usually starts with `mmproj`. Describe the model in [a deployment manifest](/fdc-cli/models/deploying-models/#write-a-flat-deployment-manifest) as usual, then add these five lines for the projector:

```toml
mmproj_revision = "REPLACE_WITH_PROJECTOR_REVISION"
mmproj_digest_algorithm = "sha256"
mmproj_digest = "REPLACE_WITH_64_HEX_CHARACTERS"
mmproj_byte_length = 1
mmproj_source = "models:mmproj-speech.gguf"
```

Once it's ready, send it a recording:

```sh
curl -sS --cacert ./control-ca.pem \
  -H "Authorization: Bearer $FDC_API_KEY" \
  -F model=voice-notes \
  -F file=@./note.mp3 \
  https://control.example.org:8443/v1/audio/transcriptions
```

The reply is JSON with the transcript in `text`. Your script can pass that text to a decision model or a chat model.

- **Formats.** Workers read WAV, MP3, and FLAC. Convert anything else first, including the M4A files many phones record.
- **Size.** The starter `worker.toml` accepts 64 KiB of input per request, which is only a few seconds of audio. Raise `max_input_bytes` under [`[process]`](/fdc-cli/reference/configuration/#worker) on the speech model's workers. For recordings close to 1 MiB or larger, also raise `max_frame_payload_bytes`, under `[network]` in `control.toml` and `[process]` in `worker.toml`.

### Keep requests at home

FDC doesn't send requests to an outside provider unless you [set one up](/fdc-cli/adapters-and-routing/mixture-of-loras/#external-api-fallback) and turn on `external_route_allowed` in `policy.toml`. Even then, a token from `fdc token create` can't use it. Prompts and replies [stay out of logs](/fdc-cli/workloads-and-security/security-and-auth/#logging-and-release-trust) unless you turn on text capture.

## Shared office or small team

Run one base model across the office's GPU server and spare workstations, and add a small adapter for each team's work. The teams share the base model, so nobody has to run a separate server.

### Give each team a specialist

An adapter is a small file of extra weights trained for one job. FDC doesn't come with any, so train or download the ones you need, then [prepare and register them](/fdc-cli/adapters-and-routing/mix-and-match-specialists/#1-prepare-an-adapter). Give each one a model name:

```sh
fdc adapter activate --base DEPLOYMENT_ID --adapter LEGAL_ID --as legal-review
fdc adapter activate --base DEPLOYMENT_ID --adapter SUPPORT_ID --as support-triage
fdc adapter activate --base DEPLOYMENT_ID --adapter FINANCE_ID --as finance-summary
fdc adapter activate --base DEPLOYMENT_ID --adapter REVIEW_ID --as code-reviewer
```

People use these names like any other model. To apply several adapters to one reply, [activate them as a set](/fdc-cli/adapters-and-routing/mixture-of-loras/#activate-an-adapter-set). Each adapter takes some memory while it's loaded.

### Give people access, and take it away

| Who needs access | What to create | How to end it |
| --- | --- | --- |
| A person's computer | `fdc invite create --ttl 86400 --max-uses 1 --role client` | `fdc devices revoke DEVICE_ID` |
| A workstation that also runs models | `fdc invite create --ttl 86400 --max-uses 1 --role client+worker` | `fdc devices revoke DEVICE_ID`, once for each of its two entries in `fdc devices list` |
| A script or internal app | `fdc token create --ttl 2592000` | `fdc token revoke TOKEN_ID` |

Revoking a device also ends its open requests. It doesn't end access tokens, so revoke those separately.

A token from `fdc token create` can use every model on the cluster. A name like `legal-review` picks a specialist and doesn't limit who can use it. If two teams have to be kept apart, give them separate clusters.

### Let a route pick the specialist

*Main branch.* Apps can send every request to one name, such as `assistant-auto`, and let a [gateway route](/fdc-cli/adapters-and-routing/mix-and-match-specialists/#4-let-a-gateway-pick-the-specialist) choose. The app adds a hint such as `task=contract`, and your rules match it to a specialist. When no rule matches, a [decision model on your own cluster](/fdc-cli/networking-and-scale/federation-and-gateway/#host-the-decision-model-on-your-own-cluster) can choose.

```sh
fdc run --gateway ./gateway-client.toml codex -- codex --model assistant-auto
```

The gateway sees the hints and never the prompt. For sensitive work, add `"private": true` to the body of a request to a route. Both the choice and the answer then stay on your clusters.

### Run reports overnight

[Turn on deadline jobs](/fdc-cli/reference/configuration/#turn-on-deadline-jobs) in `control.toml`, then have a script submit one job for each document:

```sh
fdc job submit --operation-id OPERATION_ID --deployment DEPLOYMENT_ID \
  --created-revision CREATED_REVISION --deadline DEADLINE_UNIX_MS \
  --retain RETAIN_UNTIL_UNIX_MS --input-file ./contract-041.json --private
```

Collect each result with `fdc job result JOB_ID --output-file ./contract-041-result.json` before its retention time ends. [Deadline jobs](/fdc-cli/workloads-and-security/deadline-jobs/) explains each value.

The starter configs suit short chats. For long documents, raise `max_input_bytes` (64 KiB) and `max_output_tokens` (512) in `worker.toml`, and `max_total_tokens` (4,096 for the prompt and reply together) in `policy.toml`. The deployment's `context_length` has to cover them too.

## Air-gapped financial desk

Keep filings, client records, and research notes on a network that can't reach the internet. FDC's servers connect to each other and to the addresses in your configs. FDC doesn't block other traffic, so block outbound connections at your firewall too.

```mermaid
flowchart TB
  accTitle: Triage on an air-gapped financial desk
  accDescr: Everything runs on a closed network. Your script sends each document to control. A decision model scores it, and a specialist model drafts a summary. The script sends unclear documents and drafts to an analyst.
  subgraph closed[Closed network]
    direction TB
    script[Your script<br/>filings, notes, transactions]
    control[Control]
    decide[Decision model<br/>scores the document]
    special[Specialist<br/>drafts a summary]
    analyst[Analyst<br/>unclear cases and drafts]
    script <-->|request and answer| control
    control <--> decide
    control <--> special
    script --> analyst
  end
  class decide,special vram
```

### Bring in FDC and your models

Carry the release files in and [install from them](/fdc-cli/getting-started/installation/#air-gapped-and-self-hosted-installs). `fdc create` and `fdc update` can look for releases on GitHub. Add `--bundle-dir ./fdc-release` to use your signed copy instead.

Workers can read models from a local folder or from an S3-compatible bucket inside your network. Describe the bucket in `worker.toml`:

```toml
[artifact_stores.approved-models]
kind = "s3"
endpoint = "https://s3.example.internal"
bucket = "approved-models"
region = "us-east-1"
path_style = true       # Some stores need this.
access_key_id_file = "secrets/s3-access-key-id"
secret_access_key_file = "secrets/s3-secret-access-key"
ca_bundle_file = "certs/store-ca.pem"   # Your private CA.
```

Then deploy from it:

```sh
fdc deploy --manifest ./model.toml \
  --model s3://approved-models/base.gguf
```

- **Files are checked.** You give the SHA-256 of each model in its [manifest](/fdc-cli/models/deploying-models/#write-a-flat-deployment-manifest), and of each adapter when you [register it](/fdc-cli/adapters-and-routing/adapter-lifecycle/#register-and-inspect-an-adapter). Workers check the file against it and refuse one that doesn't match.
- **Adapters load from a folder.** `fdc adapter register` takes a folder on the worker, not a bucket address, so copy adapter files to each worker first.
- **Connections use your own CA.** `fdc join` saves your cluster's CA on each device. A gateway trusts only the CAs in its [`ca_pem`](/fdc-cli/reference/configuration/#gateway) file.

### Triage documents and pass on the unclear ones

*Main branch.* Ask a [decision model](/fdc-cli/models/deploying-models/#serve-a-decision-model) fixed questions about each passage. This example needs an LFM3 model, because it uses `number` and `abstain_below`:

```sh
curl -sS --cacert ./control-ca.pem \
  -H "Authorization: Bearer $FDC_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "desk-triage",
    "state": {
      "form": "10-Q",
      "text": "One customer made up 41% of revenue. We did not meet our leverage covenant at quarter end and have a waiver through June 30."
    },
    "questions": {
      "queue": {
        "type": "choice",
        "instructions": "Who should review this passage?",
        "criteria": {
          "credit": "Debt covenants, waivers, and defaults",
          "accounting": "Errors or restatements in past results",
          "routine": "Nothing that needs a review",
          "unsure": "I do not know"
        }
      },
      "covenant_breach": {
        "type": "noul",
        "instructions": "Did the company miss a debt covenant?"
      },
      "urgency": {
        "type": "score",
        "criteria": ["no action", "this week", "today"]
      },
      "largest_customer": {
        "type": "number",
        "instructions": "What share of revenue comes from the largest customer?",
        "range": [0, 100],
        "step": 1,
        "unit": "%"
      }
    },
    "abstain_below": 0.7
  }' \
  https://control.example.org:8443/v1/systemone
```

FDC returns the answers, and your script decides what goes to a person:

| Question type | Send it to an analyst when |
| --- | --- |
| `choice` | `abstained` is `true`. Here, no queue reached 70% of the probability shared by the three real options. |
| `noul` | The probability is in a middle band you choose, such as 0.2 to 0.8. `abstain_below` doesn't apply. |
| `score` | `confidence` is below a limit you choose. `abstain_below` doesn't apply. |
| `number` | `interval`, the range from the 10th to the 90th percentile, is wider than you can accept. |

- **Test the limits on your own documents.** The model file sets how the probabilities are scaled, and that may not match your data. Run past cases with known outcomes before you choose a limit.
- **Send passages, not whole filings.** The starter `worker.toml` accepts 64 KiB of input per request.
- **Keep your own record.** FDC doesn't store these answers, so save the ones you need for an audit.
- **Leave the decision to a person.** Use the scores to sort work. Don't use them to approve a trade, a filing, or an account. A `number` is an estimate, so copy exact figures from the document.

### Give each desk its specialists

Serve one base model and [add an adapter](/fdc-cli/adapters-and-routing/mix-and-match-specialists/#1-prepare-an-adapter) for each job:

```sh
fdc adapter activate --base DEPLOYMENT_ID --adapter FILINGS_ID --as filings-extract
fdc adapter activate --base DEPLOYMENT_ID --adapter RISK_ID --as risk-review
fdc adapter activate --base DEPLOYMENT_ID --adapter SQL_ID --as sql-helper
```

*Main branch.* A [gateway route](/fdc-cli/networking-and-scale/federation-and-gateway/#host-the-decision-model-on-your-own-cluster) such as `desk-auto` can choose between them. Your rules go first. When none matches, a decision model on your own cluster chooses:

```toml
[[providers]]
provider_id = "desk-chooser"
kind = "local_deployment"
# The cluster's cell_id in directory.json.
endpoint = "fdc://018f0000-0000-7000-8000-000000000010"
model = "route-decider"     # Tuned on this route's candidates.
purpose = "decision"
locality = "local"
credential_ref = ""
timeout_ms = 2000
enabled = true
abstain_below = 0.6         # Needs an LFM3 decision model.
routing_hint_keys = ["desk", "task"]
```

The decision model sees the values of `desk` and `task`, and the candidates as `c0`, `c1`, and so on. It never gets the prompt or the names of your specialists. The gateway gets every hint your app sends, so keep client names and account numbers out of hints.

Get a token for each request, and name only the models that desk needs. Include the decision model:

```sh
fdc gateway delegate --route desk-auto --private \
  --model filings-extract --model risk-review --model route-decider
```

The token lasts 30 seconds unless you change `delegation_ttl_seconds`. With `--private`, the route skips anything that runs outside your clusters. It also skips every decision provider except an `fdc://` one or one at `127.0.0.1` or `[::1]`.

Give each computer its own single-use join key, so you can cut off one without the others:

```sh
fdc invite create --ttl 86400 --max-uses 1 --role client
fdc devices revoke DEVICE_ID
```

Revoking a device ends its open requests, including a routing decision that's still running. End access tokens separately with `fdc token revoke TOKEN_ID`.

:::caution[Model limits don't separate desks]
`--model` limits one token. The device that asked for it can still call any model on its cluster by name, even if its join key was made with `--library`. If two desks must not use each other's models, give them separate clusters.
:::

### Run batches before the morning cutoff

[Turn on deadline jobs](/fdc-cli/reference/configuration/#turn-on-deadline-jobs), then submit one job for each filing after the desk closes. Save the request as `filing-0412.json`. To use a specialist, list its adapter ID in `lora`, because a job can't use a name from `--as`:

```json
{
  "messages": [
    { "role": "user", "content": "List the covenant changes in this filing: ..." }
  ],
  "lora": [{ "id": "FILINGS_ID", "scale": 1.0 }]
}
```

```sh
fdc job submit --operation-id OPERATION_ID --deployment DEPLOYMENT_ID \
  --created-revision CREATED_REVISION --deadline DEADLINE_UNIX_MS \
  --retain RETAIN_UNTIL_UNIX_MS --input-file ./filing-0412.json --private
```

- **The deadline is firm.** A job that can't finish in time expires without a result. Set the deadline earlier than your real cutoff, so you have time to run it again.
- **Jobs share your workers.** They don't wait for the machines to be idle, so submit them when the desk is quiet.
- **Collect results with the same certificate.** A job belongs to the certificate that submitted it, and client certificates last 24 hours by default. For longer gaps, raise `client_credential_ttl_seconds` in `control.toml` before the device joins.
- **Jobs take chat requests only.** To score a batch with a decision model, have a script call `/v1/systemone` for each document.
- **Do the arithmetic in code.** For an end-of-day reconciliation, match the totals in your own script and ask the model to describe the differences.

For long filings, raise [the starter limits](#run-reports-overnight) first.

### Keep client data out of logs

Prompts and replies stay out of logs, metrics, and standard traces. To keep it that way, leave [`capture_llm_text = false`](/fdc-cli/workloads-and-security/diagnostics-and-observability/#opentelemetry-genai) in `control.toml`. Even with it on, FDC doesn't capture text from jobs or decision models. Job inputs and results are encrypted with the key you set under `[jobs]`.

## Coding agents on your own machines

Run the model on a desktop GPU and a spare server, and keep your laptop for the editor. On the laptop, join as a client and start your tool through FDC:

```sh
fdc join --key-file ./join-key.txt --role client
fdc run codex -- codex --model my-model
```

| Tool | Command |
| --- | --- |
| [Codex](/fdc-cli/integrations/codex/) | `fdc run codex -- codex --model my-model` |
| [Claude Code](/fdc-cli/integrations/claude-code/) | `fdc run claude-code -- claude --model my-model` |
| [OpenCode](/fdc-cli/integrations/opencode/) | `fdc run opencode`, then pick the model in OpenCode |
| [DeepSeek TUI](/fdc-cli/integrations/deepseek-cli/) | `fdc run deepseek-cli`, then pick the model in DeepSeek TUI |
| [Antigravity](/fdc-cli/integrations/antigravity/) | `fdc run antigravity`, to submit background jobs from the IDE |
| [Other MCP clients](/fdc-cli/integrations/mcp-stdio/) | `fdc run mcp-stdio`, to submit background jobs |

Agents send the same instructions and files on every turn, and often repeat code they've just read. These settings help with that:

| What slows you down | What to use |
| --- | --- |
| The agent rereads the same files every turn | [Prompt reuse](/fdc-cli/models/execution-and-tuning/#skip-repeated-prompt-work). `fdc create --model` turns it on. In your own `worker.toml`, set `runtime_prefix_block_tokens`. |
| You run several copies of the model | `strategy = "least_predicted_work"` in `policy.toml`, and the same `prompt_cache_key` in related requests |
| Sessions pause, and their saved prompts are gone when you come back | *Main branch.* [`kv_creation_tier_placement`](/fdc-cli/models/execution-and-tuning/#save-new-prompt-blocks-to-disk-right-away), based on FlatCake, writes new prompt blocks to the SSD as they're made. Expect more SSD wear. |
| Replies stream slowly | [Drafting](/fdc-cli/models/execution-and-tuning/#draft-ahead-and-verify). Start with `strategy = "ngram"`, which needs no second model and works well on code edits. |
| You have an EAGLE-3 head for your model | `strategy = "eagle3"`. On the main branch, [`branched_eagle3`](/fdc-cli/models/execution-and-tuning/#try-several-next-tokens-with-eagle-3) tries several next tokens at once. |
| Drafting stops on long prompts | *Main branch.* [`bounded_draft_kv`](/fdc-cli/models/execution-and-tuning/#draft-on-prompts-longer-than-the-draft-models-context), for a draft model on the same worker |

Drafting only helps when enough guesses are right, so [measure it](/fdc-cli/models/execution-and-tuning/#measure-the-change) on your own work.

## Several sites and cloud bursts

| Your situation | What to use |
| --- | --- |
| One cluster, with machines behind home or office routers | [A relay you run](/fdc-cli/networking-and-scale/self-hosted-relay/) on a small public server. Every machine dials out to it, so you open no ports at home or in the office. |
| Separate clusters, each with its own users | *Main branch.* [A gateway](/fdc-cli/networking-and-scale/federation-and-gateway/) that gives people one address. Each cluster still decides who can use it. |
| More requests than your machines can handle | [Spot workers](/fdc-cli/deployment/spot-and-elastic-scaling/) that join for the busy hours and leave afterwards |

Start the relay and the gateway with:

```sh
fdc relay serve --config ./relay.toml
fdc gateway serve --config ./gateway.toml
```

For cloud workers, create a key your machine image can use. You approve each worker that joins with a reusable key like this one:

```sh
fdc invite create --ttl 86400 --role worker --pool spot-gpu
```

FDC uses the machines that join, and your cloud's autoscaler starts and stops them. Before you depend on it:

- **Keep each copy of a model at one site.** Its layers pass data between machines for every token, and a relayed hop is slow. Run a full copy in the cloud instead of splitting one between home and cloud.
- **Turn on [checkpoints](/fdc-cli/deployment/spot-and-elastic-scaling/#turn-on-checkpoints).** They let another worker finish a reply when a spot machine is taken back. They're off until you set them up.

## A model too big for one machine

| What fits | What FDC does | What to set |
| --- | --- | --- |
| The model fits in the combined memory of your machines | [Splits its layers](/fdc-cli/models/execution-and-tuning/#pool-layers-across-machines) across Macs, NVIDIA GPUs, and CPU servers, by the memory and speed each one reports | Nothing. Add workers and deploy the model. |
| A mixture-of-experts model doesn't fit | Keeps recently used experts in memory and reads the rest from the SSD | `moe_expert_caching` and `uncached_direct_weight_io` |
| A Llama or Qwen3.5 model doesn't fit | Reads every layer from the SSD for each token | `streaming_weight_residency` and `uncached_direct_weight_io` |

Add both names to [`performance_enhancements_add`](/fdc-cli/models/execution-and-tuning/#run-a-model-bigger-than-memory) at the top of `worker.toml`. Your other defaults stay on.

If you can add a machine on the same network, try that before the SSD. A 42 GB model on a 7 GB/s drive takes at least 6 seconds per token, which can suit an overnight job but not a chat. Try your own machines in the [simulator](/fdc-cli/interactive-simulator/) first.

## Next

- [Quickstart](/fdc-cli/getting-started/quickstart/): serve a model on one machine.
- [Hosts and hardware](/fdc-cli/networking-and-scale/hosts-and-hardware/): compare layouts for a home, an office, and the cloud.
- [Security and auth](/fdc-cli/workloads-and-security/security-and-auth/): see how devices join and how access ends.
