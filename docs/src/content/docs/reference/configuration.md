---
title: Configuration
description: Copy a complete, commented example for every FDC config file, and see what each field does.
---

Each file below is complete. Copy it, change the names, paths, and IDs, and keep the rest until you have a reason to tune it.

| File | `schema_version` | What you set here |
| --- | --- | --- |
| [`host.toml`](#host) | 1 | Which roles start on this machine, and how much memory each one gets |
| [`control.toml`](#control) | 2 | The service that admits requests and picks workers |
| [`worker.toml`](#worker) | 2 | The process that runs models |
| [`deployment.toml`](#deployment) | 1 | The first model control serves |
| [`policy.toml`](#policy) | 1 | Time limits, privacy rules, and which workers take which requests |
| [`fdcctl.toml`](#operator-cli) or a context's `client.toml` | 1, or 2 with `[discovery]` | Where the operator CLI connects |
| [`gateway.toml`](#gateway) | None | One address for several specialists or clusters |
| [`gateway-client.toml`](#gateway-client) | None | How `fdc run --gateway` reaches a gateway |
| [`relay.toml`](#relay) | None | A meeting point for machines behind NAT |
| `integration.toml` | 1 | How FDC launches a client. See the [plugin manifest guide](/fdc-cli/integrations/custom-plugins/). |

`fdc create --model` writes the host, control, worker, deployment, and policy files for you, with certificates, in `~/.fdc/hosts/<context>/`. When a machine joins as a worker, `fdc join` writes its host and worker files there too. To connect machines on a LAN, use [`fdc create --lan` and `fdc join --lan`](/fdc-cli/networking-and-scale/networks-and-join-keys/), which need no edits to these files. Write your own when you need something different.

**How to read the examples**

- A line you can see is required, unless its comment says optional.
- A line that starts with `# name = value` is optional. Remove the `#` to use it. The comment gives the default.
- Units are in the name: `_millis`, `_seconds`, `_bytes`, `_mbps`.
- A misspelled field stops the role from starting, so typos show up right away.
- Relative paths start from the folder that holds the file. In `gateway.toml` and `relay.toml` they start from the folder you run the command in, so use absolute paths there.

The host, control, worker, deployment, policy, and operator CLI examples fit together on one machine. Save them in one `config/` folder. They use development mode, which only accepts connections from the same machine. [Switch to mTLS](#switch-control-to-mtls-and-let-devices-join) before you add another one.

## Host

`host.toml` starts the roles on one machine. Include `[control]`, `[worker]`, or both.

```toml
schema_version = 1
# runtime_dir = "run"            # Optional. Folder for the host's own runtime files.

# Optional. Starts etcd for you. Leave it out if etcd already runs elsewhere.
# [etcd]
# config = "etcd.yaml"           # Required in this table. An etcd config file.
# memory_bytes = 1073741824      # Optional. 1 GiB.
# binary = "/usr/local/bin/etcd" # Optional. Must be an absolute path.

[control]
config = "control.toml"          # A path inside this folder.
memory_bytes = 2147483648        # 2 GiB for the whole process. Required when both roles run here.
restart_delay_millis = 1000      # Wait this long after a crash. Doubles each time.
restart_max_delay_millis = 30000 # The longest wait. At least restart_delay_millis.

[worker]
config = "worker.toml"
memory_bytes = 6442450944        # 6 GiB. Leave room above the worker's max_memory_bytes.
```

Check it without starting anything:

```sh
fdc apply ./config/host.toml --dry-run
```

## Control

`control.toml` runs the service that admits requests, tracks workers, and stores state in etcd.

```toml
schema_version = 2

# Optional. Leave both out to get the engine's defaults. See Performance below.
# performance_enhancements_add = ["pd_disaggregation"]            # Defaults, plus these.
# performance_enhancements_remove = ["pipelined_prompt_forecast"]  # Defaults, without these.

# speech_split_enabled = true  # Optional. Lets a speech model and its vocoder run on different
                               # workers. Default true.

# A UUIDv7. Give every control server its own.
control_node_id = "018f0000-0000-7000-8000-000000000001"

# Where control listens on this machine. Every port must be different.
[listen]
openai_http = "127.0.0.1:8080"      # OpenAI and Anthropic APIs.
native_grpc = "127.0.0.1:7443"      # Workers and the operator CLI.
grpc_web = "127.0.0.1:7444"         # Browser clients.
settlement_grpc = "127.0.0.1:7445"  # Other control servers.
max_concurrent_streams = 64         # Streams per connection.
# max_tls_handshakes = 64           # Optional. Handshakes in progress at once.

# The same four services, as other machines reach them.
[advertise]
openai_http = "http://127.0.0.1:8080"
native_grpc = "http://127.0.0.1:7443"
grpc_web = "http://127.0.0.1:7444"
settlement_grpc = "http://127.0.0.1:7445"
# mdns_service = "_fdc-control._tcp.local"  # Optional. Lets devices on the LAN find control.
# mdns_interfaces = ["en0"]                 # Optional. Announce on these network interfaces only.

# The data connections between control and workers.
[network]
# transport is "quic" or "tcp". Port 0 picks a free port.
transports = [{ transport = "quic", listen = "127.0.0.1:0" }]
max_bidi_streams = 5                       # 1 to 1024.
stream_receive_window_bytes = 327680       # Raise the windows for long, fast links.
connection_receive_window_bytes = 1638400  # At least stream_receive_window_bytes.
send_window_bytes = 1638400
io_timeout_millis = 5000                   # 100 to 60000.
max_frame_payload_bytes = 1048576          # 1 KiB to 16 MiB.
result_queue_capacity = 32                 # 1 to 4096 results waiting for a client.
result_high_water = 24                     # Slow down here. At most result_queue_capacity.
slow_client_timeout_millis = 5000          # Drop a client that stops reading. 100 to 60000.
control_queue_capacity = 16                # 1 to 1024.
route_failure_cooldown_millis = 5000       # Rest a failed path. 100 to 300000.
route_success_hysteresis_millis = 30000    # Stay on a working path. 100 to 300000.
# "direct" (default), "prefer_direct", "relay", or "strict_relay".
route_policy = "direct"
# The next three are required for every route_policy except "direct", which refuses them.
# relay_ingress_mbps = 100
# relay_egress_mbps = 100
# relay_max_connections = 8
# congestion_controller = "bbr"            # Optional. "cubic", "new_reno", or "bbr".
# initial_congestion_window_bytes = 131072 # Optional. Needs congestion_controller.
# initial_rtt_micros = 20000               # Optional. Helps on long links.
# segmentation_offload = true              # Optional. Lets the system split packets.
# max_request_body_bytes = 16777216        # Optional. At most 16 MiB.
# data_redial_backoff_millis = 250         # Optional. First wait before reconnecting. Default 250.
# data_redial_max_backoff_millis = 5000    # Optional. Longest wait. Default 5000.

# Required with a QUIC transport. Keep these values unless you have measured better ones.
[network.quic_memory]
receive_queue_bytes = 37596
retained_sent_packets = 935
retained_sent_heap_bytes = 382661
datagram_receive_buffer_bytes = 65536
datagram_send_buffer_bytes = 65536
max_incoming = 64                          # New connections waiting at once.
incoming_buffer_bytes = 65536
incoming_buffer_total_bytes = 1048576

[etcd]
endpoints = ["http://127.0.0.1:2379"]      # 1 to 32. List every member.
prefix = "/fdc/production"                 # Starts with / and has no / at the end.
connect_timeout_millis = 5000              # 100 to 60000.
request_timeout_millis = 5000              # 100 to 60000.

[sessions]
lease_ttl_seconds = 120                    # How long a silent worker keeps its place.
reconnect_grace_seconds = 20               # Less than lease_ttl_seconds.
preparation_failure_cooldown_millis = 30000        # 1 to 3600000.
preparation_crash_backoff_initial_millis = 10000   # Doubles after each crash.
preparation_crash_backoff_max_millis = 300000
# max_active_workers = 100                 # Optional.
# discovery_peers = 8                      # Optional. Default 8, at most 1024.

# What control loads the first time it starts. Paths stay inside this folder.
[bootstrap]
policy_file = "policy.toml"
deployment_file = "deployment.toml"

[logging]
filter = "info"                            # A level, or per module: "info,fdc_control=debug".
format = "text"                            # "text" or "json".

# Required, even with telemetry off.
[observability]
enabled = false
metrics_enabled = false
traces_enabled = false
logs_enabled = false
capture_llm_text = false                   # true puts prompts and replies in traces.
trace_destinations = []
transport = "grpc"                         # "grpc" or "http_protobuf".
# otlp_endpoint = "http://127.0.0.1:4317"  # Needed once you enable telemetry.
environment = "local"                      # These four labels name your telemetry.
cluster_id = "fdc-local"
control_group = "primary"
host_id = "local-control"
queue_capacity = 2048
export_batch_size = 512
export_timeout_millis = 5000
metric_export_interval_millis = 10000

[security]
mode = "development"                       # "development" (this machine only) or "mtls".

# Optional. Cap what one request can ask for. Each limit is off when you leave it out.
# [sampling]
# max_stop_strings = 16
# max_logprobs = 20
# max_logit_bias = 1024
# max_sampler_order = 32
# max_dry_breakers = 32
# max_infill_candidates = 1000
```

The blocks below are optional. Add the ones you need to the end of the file.

### Switch control to mTLS and let devices join

`fdc invite create` and `fdc join` need this. On a LAN, `fdc create --lan` sets it up for you, with listeners on `[::]` for IPv6 and IPv4, or `0.0.0.0` where one listener can't serve both. Control advertises only the address families that all its listeners cover.

To do it by hand, replace the `[listen]`, `[advertise]`, and `[security]` tables with these, and add `[enrollment]`. Use `https` addresses in `[etcd].endpoints` too, because mTLS mode refuses plain HTTP.

```toml
[listen]
openai_http = "0.0.0.0:8080"
native_grpc = "0.0.0.0:7443"
grpc_web = "0.0.0.0:7444"
settlement_grpc = "0.0.0.0:7445"
bootstrap_grpc = "0.0.0.0:7447"     # Where new devices join.
api_https = "0.0.0.0:8443"          # The API for enrolled clients and access tokens.
max_concurrent_streams = 64

[advertise]
openai_http = "https://control.example.org:8080"
native_grpc = "https://control.example.org:7443"
grpc_web = "https://control.example.org:7444"
settlement_grpc = "https://control.example.org:7445"

[security]
mode = "mtls"
certificate_ref = "file:certs/control.pem"     # file: and a path. Absolute paths work too.
private_key_ref = "file:certs/control-key.pem"
trust_bundle_ref = "file:certs/ca.pem"

[enrollment]
enabled = true
# The next three hold the PEM text itself. Keep this file private, mode 0600.
# The CA that signs devices. Its organization must be exactly "fdc:enrollment".
issuer_cert_pem = """
-----BEGIN CERTIFICATE-----
REPLACE WITH THE CA CERTIFICATE THAT SIGNS DEVICES
-----END CERTIFICATE-----
"""
issuer_key_pem = """
-----BEGIN PRIVATE KEY-----
REPLACE WITH THAT CA'S PRIVATE KEY
-----END PRIVATE KEY-----
"""
# A different CA: the one that signed control's own certificate.
trust_root_pem = """
-----BEGIN CERTIFICATE-----
REPLACE WITH THE CA CERTIFICATE DEVICES SHOULD TRUST
-----END CERTIFICATE-----
"""
bootstrap_endpoint = "https://control.example.org:7447"   # Goes into every join key. No path.
api_endpoints = ["https://control.example.org:8443"]
control_endpoints = ["https://control.example.org:7443"]
server_name = "control.example.org"      # A name in control's certificate.
client_credential_ttl_seconds = 86400    # 24 hours. At most the CA's own lifetime.
worker_credential_ttl_seconds = 86400
# max_invite_ttl_seconds = 604800        # Optional. Longest --ttl for a join key.
# max_token_ttl_seconds = 2592000        # Optional. Longest --ttl for an access token.
# max_invite_uses = 100                  # Optional. Most uses for one join key.
```

Make the CA that signs devices like this, then paste both files in:

```sh
(umask 077; openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 \
  -pkeyopt ec_param_enc:named_curve -nodes -days 3650 -subj "/O=fdc:enrollment/CN=FDC enrollment CA" \
  -keyout enrollment-ca-key.pem -out enrollment-ca.pem)
```

### Enable gateway delegations and federation on control

Add `[gateway]` to `control.toml` when a [standalone gateway](/fdc-cli/networking-and-scale/federation-and-gateway/) sends requests to this cluster. Control has to run with `mode = "mtls"` under `[security]` and `enabled = true` under `[enrollment]`.

```toml
[gateway]
# The same two key files gateway.toml uses. Anyone who holds them can sign
# tokens this cluster accepts, so share them only with clusters you trust.
ingress_key_file = "secrets/ingress.key"
delegation_key_file = "secrets/delegation.key"
cluster_id = "fdc-production"            # The same value as in gateway.toml.
delegation_ttl_seconds = 30              # The longest a token from this control lasts.

# Optional. Clusters whose people may run requests here. Before it runs one, this
# control asks that person's home cluster to approve it.
# [gateway.home_cells."018f0000-0000-7000-8000-000000000010"]
# endpoint = "https://home-control.example.org:7445"   # The home control's settlement_grpc address.
# server_name = "home-control.example.org"
# certificate_ref = "file:certs/control.pem"
# private_key_ref = "file:certs/control-key.pem"
# trust_bundle_ref = "file:certs/ca.pem"

# Optional. Clusters where your own people may run requests. Each entry is a cell ID
# and the SHA-256 fingerprint, as 64 hex digits, of that control's certificate.
# [gateway.execution_cells]
# "018f0000-0000-7000-8000-000000000020" = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
```

### Send work to an external provider

Add one `[[external_providers]]` block for each provider. Nothing leaves your cluster until your [policy](#allow-an-external-provider) allows it.

```toml
[[external_providers]]
id = "example-ai"                        # The name your policy uses.
endpoint = "https://api.example.com/v1"  # HTTPS. FDC adds /chat/completions and the rest.
api_key_file = "secrets/example-ai.key"  # Or api_key_env = "EXAMPLE_AI_KEY". Set exactly one.
# ca_bundle_file = "certs/example-ai.pem" # Optional. For a private CA.
models = { "my-model" = "provider-model-name" }  # Your name = the provider's name.

# What the provider promises. Your policy checks these, so copy them from your contract.
zero_retention = false
no_training = true

# What its API can do. At least one of chat, responses, or completions must be true.
supports_chat = true
supports_responses = false
supports_completions = false             # Optional. Default false.
supports_streaming = true
supports_tools = true
supports_json_schema = true
supports_grammar = false                 # Optional. Default false.
supports_seed = false
supports_logprobs = false

# max_total_tokens = 128000              # Optional. Prompt and reply together.
max_concurrency = 8
connect_timeout_millis = 5000
read_timeout_millis = 60000
max_response_bytes = 8388608             # 8 MiB.
max_event_bytes = 1048576                # One streamed event.
max_error_bytes = 65536
health_probe_interval_millis = 30000
health_probe_timeout_millis = 5000
failure_threshold = 3                    # Stop using it after this many failures in a row.
cooldown_millis = 30000                  # Then wait this long.
```

### Turn on deadline jobs

[Deadline jobs](/fdc-cli/workloads-and-security/deadline-jobs/) need somewhere to keep encrypted inputs and results.

```toml
[jobs]
store_backend = "dir"                    # "dir", "s3", or "http".
dir = "jobs"                             # For "dir". A folder inside this one.

# Two IDs of 64 hex characters. Make each with: openssl rand -hex 32
store_namespace_hex = "1111111111111111111111111111111111111111111111111111111111111111"
evidence_domain_id_hex = "2222222222222222222222222222222222222222222222222222222222222222"

# Keys that encrypt stored jobs: 32 bytes, raw, hex, or base64.
# To rotate, add a key, point active_key_id at it, and keep the old one for existing jobs.
active_key_id = "key-1"
keys = { "key-1" = "file:secrets/jobs.key" }

max_active_jobs = 100
max_input_bytes = 1048576                # 1 MiB for one job.
max_output_bytes = 4194304               # 4 MiB for one job.
max_total_stored_bytes = 1073741824      # 1 GiB for all jobs. Must hold at least one full job.
max_retained_metadata_bytes = 16777216   # In etcd. Allow about 16 KiB for each active job.
max_retention_millis = 604800000         # 7 days.
clock_uncertainty_millis = 250           # How far apart your machines' clocks can be.

# For store_backend = "s3", remove dir and set these.
# endpoint = "https://s3.us-east-1.amazonaws.com"
# bucket = "my-fdc-jobs"
# region = "us-east-1"
# prefix = "jobs"                        # Optional.
# access_key_id_ref = "file:secrets/s3-access-key-id"
# secret_access_key_ref = "file:secrets/s3-secret-access-key"

# For store_backend = "http", remove dir and set url.
# url = "https://objects.example.org/fdc"

# Optional for "s3" and "http".
# ca_bundle_file = "certs/store-ca.pem"
# connect_timeout_millis = 10000         # Default 10000. 100 to 120000.
# read_timeout_millis = 10000            # Default 10000. 100 to 120000.
```

### Draft ahead with speculative decoding

This table sets how [drafting](/fdc-cli/models/execution-and-tuning/#draft-ahead-and-verify) guesses tokens and when it stops. The table does nothing by itself. Also add `speculative_decoding` to [`performance_enhancements_add`](#performance) in both `control.toml` and `worker.toml`.

Every field is required, except the ones marked optional. Values ending in `_milli` are thousandths, so `250` means 25%.

```toml
[speculative]
strategy = "ngram"                       # "ngram", "suffix", "mtp", "eagle3", or "draft_model".
proposal_sampling = "argmax"             # "argmax" or "sampled".

# The shape of one draft.
min_draft_tokens = 1
max_draft_tokens = 4
max_depth = 4
max_width = 2                            # Branches at each step.
max_nodes = 8                            # Tokens across every branch.
max_inflight_windows = 2
max_piggybacked_proposals = 2

# Stop drafting when guesses miss, and try again later.
min_acceptance_rate_milli = 250
initial_acceptance_rate_milli = 500
acceptance_ewma_weight_milli = 300       # Weight of the newest result.
disable_hysteresis_rounds = 2
reenable_cooldown_rounds = 2
reenable_hysteresis_rounds = 2

# Skip drafting when the target is busy or the drafter is far away.
max_batch_occupancy = 8
max_context_tokens = 4096
max_rtt_micros = 5000
tree_branch_threshold_rtt_micros = 1000  # Branch only at or above this round trip. 0 always allows it.

# How FDC weighs the cost of a draft. 1000 is neutral.
rtt_amortization_factor_milli = 1000
rollback_cost_multiplier_milli = 1000
weight_read_penalty_milli = 1000
net_benefit_margin_nanos = 0

# Exact repeatability for requests that ask for it.
reproducible_verify_enabled = false
verify_window_tokens = 4
canonical_fixed_shape = false
max_concurrent_reproducible_verifications = 1

# Optional. For strategy = "draft_model": the target's digest = its drafters' digests.
# [speculative.draft_models]
# "sha256:TARGET_SHA256" = ["sha256:DRAFT_SHA256"]
```

For `strategy = "eagle3"`, tell each worker which EAGLE-3 head belongs to which model. This goes in `worker.toml`, with one entry per model:

```toml
[[eagle3_draft]]
path = "heads/eagle3-a.gguf"             # Relative to this file's folder.
sha256 = "HEAD_SHA256"                   # The head file, as 64 hex digits.
target_artifact_digest = "sha256:TARGET_SHA256"   # The model it drafts for.
# device_ids = ["CUDA0"]                 # Optional. Where the head runs.
```

Two worker features change how drafting runs. Both are off until you name them in the worker's [`performance_enhancements_add`](#performance), next to `speculative_decoding`:

- `bounded_draft_kv` works with `strategy = "draft_model"`. It has no settings of its own. FDC works out how much to keep from the draft model's context length.
- `branched_eagle3` works with `strategy = "eagle3"`. In `[speculative]`, set `max_width` and `max_nodes` above 1 and `tree_branch_threshold_rtt_micros = 0`. In the worker's `[process]` table, set `runtime_pool_tokens`.

[Draft ahead and verify](/fdc-cli/models/execution-and-tuning/#draft-ahead-and-verify) explains when each one helps.

### Trial a feature on live traffic

An execution trial copies one worker's share of a model to another worker that has the feature you want to try. It sends a few matching requests through the copy, compares them with the rest, and keeps the copy only if it wins. Add one `[[execution_trials.candidates]]` block for each thing to try. FDC runs them in order.

```toml
[[execution_trials.candidates]]
performance_enhancements = ["owned_group_handoffs"]     # What to try.
# cpu_variants = false                                  # Optional. Only workers with this on or off.
# Optional. Start once this phase takes this long. Phases: queue_wait, compute_wait,
# group_lock, group_send, input_wait, mixed_delta_copy, entry_credit.
# start_when = { phase = "group_send", minimum_nanos = 1000000 }

[execution_trials.candidates.trial]
# Which requests count.
adapter_ids = []                         # [] means requests with no adapter.
policy_revision_ids = ["018f0000-0000-7000-8000-000000000002"]   # From policy.toml.
require_reproducible = false
prompt_tokens_min = 1
prompt_tokens_max = 2048
output_tokens_min = 1
output_tokens_max = 512
entry_occupancy_min = 0                  # Requests already running on the first worker.
entry_occupancy_max = 4

# What counts as a win.
baseline_mode = "incumbent"              # Optional. "disabled" (default) or "incumbent".
policy_metric = "complete_answer"        # "ttft", "complete_answer", "itl", or "goodput".
minimum_improvement_ppm = 50000          # Parts per million. 50000 is 5%.
confidence_error_ppm = 50000             # Accept a 5% chance of a wrong call.
observation_window_millis = 600000       # 10 minutes.
minimum_successes_per_side = 50

# Where it stops.
max_ttft_millis = 5000
max_complete_answer_millis = 60000
# max_itl_millis = 100                   # Optional. Longest gap between tokens.
max_trial_admissions = 200               # More than minimum_successes_per_side.
max_exploration_loss_nanos = 12000000000000   # Total time at risk. 200 minutes.
# Optional. The total for every trial on a deployment. Saved in etcd, so a restart doesn't reset it.
max_deployment_exploration_loss_nanos = 24000000000000   # 400 minutes.
```

Every limit is required unless it's marked optional. `policy_metric` is the goal: time to the first token (`ttft`), time to the whole answer (`complete_answer`), the gap between tokens (`itl`), or tokens per second over the whole answer (`goodput`).

`baseline_mode` chooses what the copy has to beat:

| `baseline_mode` | What FDC compares with | After a win |
| --- | --- | --- |
| `incumbent` | Your setup as it runs now. It keeps serving throughout. | The copy serves the kind of request you tested, and your setup serves the rest. FDC keeps checking, and closes only the copy if it gets worse. |
| `disabled` | The same model with these worker features off. FDC reloads the serving group that way first. | The copy replaces that part of the group. |

If you have several candidates, give them all the same `baseline_mode` and `max_deployment_exploration_loss_nanos`.

Add the feature to `performance_enhancements_add` on at least one worker that has room for the copy. With `incumbent`, leave it off on the worker that runs the model now, or both sides will be the same. The feature in this example, `owned_group_handoffs`, also needs `owned_handoff_bytes` in that worker's `[network]` table.

These worker features can be tested: `subfloor_prompt_chunks`, `owned_group_handoffs`, `concurrent_group_sends`, `native_output_handoffs`, `compute_transfer_overlap`, `lossless_activation_coding`, `exact_prefix_reuse`, `traffic_classes`, and, once control has a `[speculative]` table and the feature on, `speculative_decoding`.

### Let control run bounded trials

`[autonomous_optimization]` lets control test another way to handle requests, using groups that are already running. Without this table, or with `mode = "suggest"`, control only gives [advice](/fdc-cli/models/execution-and-tuning/#ask-fdc-what-to-change) and adds no work to your requests.

```toml
[autonomous_optimization]
mode = "bounded_trials"                  # "suggest" (default) or "bounded_trials".

# What control may test.
families = ["multi_group_treatments"]    # Also "speculation" and "dispatch_strategy".
authorized_treatments = ["pd_disaggregation"]
# allowed_dispatch_strategies = ["power_of_two_work_v1"]   # Optional. For "dispatch_strategy".
# storage_write_authorized = true        # Optional. Default false. Needed for kv_creation_tier_placement.

# What testing may cost. 1000000000 nanoseconds is 1 second.
max_exploration_loss_nanos = 500000000   # The most one test answer may run over its match.
cumulative_budget_nanos = 20000000000    # Optional. Total per deployment. Default max_exploration_loss_nanos.
minimum_matched_samples = 20             # Comparisons needed before control decides.

# What counts as a win, in hundredths of a percent. 500 is 5%.
# required_improvement_bps = 500         # Optional. Default 500. 1 to 10000.
# How much worse a winner may be on each measure. Optional. Default 0, no worse at all.
# max_ttft_regression_bps = 0            # Time to the first token.
# max_itl_regression_bps = 0             # Gap between tokens.
# max_complete_regression_bps = 0        # Time to the whole answer.
# max_goodput_regression_bps = 0         # Tokens per second. At most 10000.

# max_regimes = 16                       # Optional. Kinds of request to track at once. 1 to 256.
```

Every test needs at least two ready groups for the model. Some need more:

| What to test | `families` | Where to list it | What has to be ready |
| --- | --- | --- | --- |
| `pd_disaggregation`, `ring_context_parallel_prefill` | `multi_group_treatments` | `authorized_treatments` | The feature added in control and every worker |
| `alora_effective_prefix_reuse`, `kv_creation_tier_placement` | `multi_group_treatments` | `authorized_treatments` | One group with the feature on and another with it off |
| `speculative_ngram`, `speculative_suffix` | `speculation` | `authorized_treatments` | One group with drafting on and another with it off |
| `least_predicted_work`, `power_of_two_work_v1`, `min_predicted_ttft_v1` | `dispatch_strategy` | `allowed_dispatch_strategies` | A `strategy` in `policy.toml` other than `static_one_group` |

`kv_creation_tier_placement` writes more to your SSD, so control refuses it unless `storage_write_authorized = true`. `execution_trials` and `measured_moves` are valid family names too, but listing them here doesn't start anything. Set up execution trials [in their own block](#trial-a-feature-on-live-traffic).

**Set the budget.** Make `cumulative_budget_nanos` at least `max_exploration_loss_nanos` times `minimum_matched_samples`, or no test starts. In the example, that's 0.5 seconds times 20, or 10 seconds.

**Test dispatch strategies on their own.** They use the limits differently. Control sets aside the whole request deadline for each test request and takes it from `max_exploration_loss_nanos`. With a 60-second deadline and 20 samples, set `max_exploration_loss_nanos` to at least `1200000000000` and leave out `cumulative_budget_nanos`, which then uses the same value. The `_bps` settings don't apply: a new strategy has to be faster to the first token and no worse on anything else.

**What happens after a win.** Control uses the winner for that kind of request and keeps checking it. If the winner gets worse, control goes back to what you had. Background jobs and saved sessions are never part of a test.

Control saves what each test may cost before it starts, and doesn't give unused time back. After control restarts, testing waits until the deployment's policy changes.

## Worker

`worker.toml` runs models on one machine.

```toml
schema_version = 2

# Optional. Leave both out to get the engine's defaults. See Performance below.
# performance_enhancements_add = ["pd_disaggregation"]          # Defaults, plus these.
# performance_enhancements_remove = ["coalesced_prefix_copy"]   # Defaults, without these.

# speech_split_enabled = true  # Optional. Lets this worker run one half of a split speech model.
                               # Default true.

# A UUIDv7. Give every worker its own. policy.toml picks workers by this ID or by label.
worker_id = "018f0000-0000-7000-8000-000000000003"

[identity]
peer_key_ref = "file:../state/worker-peer.key"   # 32 random bytes. Different on every worker.

# How the worker finds control. Pick one mode.
[control]
mode = "static"
endpoints = ["http://127.0.0.1:7443"]            # 1 to 32. https with mTLS.
# mode = "dns_srv"
# service = "_fdc._tcp.example.org"
# mode = "mdns"
# service = "_fdc-control._tcp.local"            # Same LAN only.
# trusted_hosts = ["fdc-c-CONTROL_UUID.local"]   # Control hosts this worker may connect to.

# Connections between workers.
[network]
# address_selection = "route_to_control"         # Optional. Use the local address that reaches
                                                 # control, and follow it when it changes.
# interfaces = ["en0"]                           # Optional. Use these network interfaces only.
transports = [
  { transport = "quic", listen = "127.0.0.1:7445", advertise = "127.0.0.1:7445" },
]
libp2p_bind = "127.0.0.1:7446"                   # Measures links to other workers.
libp2p_advertise = "127.0.0.1:7446"
ping_interval_millis = 1000
ping_timeout_millis = 5000
relay_reassembly_bytes = 16777216
# congestion_controller = "bbr"                  # Optional. "cubic", "new_reno", or "bbr".
# initial_congestion_window_bytes = 131072       # Optional. Needs congestion_controller.
# initial_rtt_micros = 20000                     # Optional. Helps on long links.
# segmentation_offload = true                    # Optional. Lets the system split packets.
# owned_handoff_bytes = 67108864                 # Optional. Needed by owned_group_handoffs.

# Required with a QUIC transport. Keep these values unless you have measured better ones.
[network.quic_memory]
receive_queue_bytes = 37596
retained_sent_packets = 935
retained_sent_heap_bytes = 382661
datagram_receive_buffer_bytes = 65536
datagram_send_buffer_bytes = 65536
max_incoming = 64
incoming_buffer_bytes = 65536
incoming_buffer_total_bytes = 1048576

[process]
# How the model runs.
runtime_context_tokens = 4096                    # At least the deployment's context_length.
runtime_batch_tokens = 256                       # Tokens in one step.
runtime_threads = 4                              # CPU threads. Start with your physical cores.
runtime_max_in_flight = 4                        # At least the deployment's concurrency.
runtime_max_preparations = 2                     # Models loading at once.
runtime_prefix_block_tokens = 64                 # Optional. Turns on prompt reuse, in blocks of
                                                 # this size. At most runtime_context_tokens.
# permitted_devices = []                         # Optional. [] means CPU only. Leave it out to
                                                 # use every device FDC finds.
# runtime_compute_threads = 8                    # Optional. Threads for larger batches.
# runtime_step_sequences = 1                     # Optional. Requests in one step. Default 1.
# runtime_pool_tokens = 16384                    # Optional. One KV cache of this many tokens, shared
                                                 # by a model's requests. Needed by branched_eagle3.
# runtime_prefill_chunk_tokens = 128             # Optional. Read long prompts in smaller pieces.
# runtime_parallel_sampling = true               # Optional. Default true.
# runtime_fast_top_p = true                      # Optional. Default true.
# runtime_detached_loads = true                  # Optional. Default true.
# runtime_pipelined_prompts = true               # Optional. Default true.
# runtime_fair_prompts = true                    # Optional. Default true.
# runtime_early_prompts = false                  # Optional. Default false.

# Limits for one request.
max_input_bytes = 65536
max_output_tokens = 512
max_event_bytes = 65536

# Staying connected to control.
heartbeat_interval_millis = 1000
reconnect_delay_millis = 250                     # Doubles up to the next value.
reconnect_max_delay_millis = 5000
control_connect_timeout_millis = 3000
quic_io_timeout_millis = 5000
drain_timeout_millis = 30000                     # How long active replies get to finish.

# Queues and buffers.
session_queue_capacity = 16                      # At least 2.
authorized_request_capacity = 8
replay_memory_bytes = 16777216
max_frame_payload_bytes = 2097152
max_bidi_streams = 5
stream_receive_window_bytes = 327680
connection_receive_window_bytes = 1638400
send_window_bytes = 1638400

# Labels for telemetry. Match control's.
[deployment]
environment = "local"
cluster_id = "fdc-local"
control_group = "primary"
host_id = "local-worker"

[logging]
filter = "info"
format = "text"                                  # "text" or "json".

# Required, even with telemetry off.
[observability]
enabled = false
metrics_enabled = false
traces_enabled = false
logs_enabled = false
transport = "grpc"                               # "grpc" or "http_protobuf".
# otlp_endpoint = "http://127.0.0.1:4317"
queue_capacity = 64
export_batch_size = 16
export_timeout_millis = 1000
metric_export_interval_millis = 10000

# What FDC may use on this machine. Every line is optional.
[resources]
max_cpu_fraction = 1.0                           # 0.0 to 1.0. Default 1.0.
max_accelerator_fraction = 1.0                   # 0.0 to 1.0. Default 1.0.
max_memory_fraction = 1.0                        # 0.0 to 1.0. Default 1.0.
max_memory_bytes = 5368709120                    # 5 GiB. Keep it under the host's memory_bytes.
max_storage_bytes = 107374182400                 # 100 GiB. Default unlimited.

[roles]
mode = "auto"
# Any of: inference, prefill, decode, drafter, expert, encoder, cache, standby, relay.
allowed = ["inference"]
# Listing "relay" also needs a [relay] table, which can be empty:
# [relay]
# max_ingress_mbps = 100
# max_egress_mbps = 100
# max_connections = 8

[storage]
artifact_roots = { models = "../models" }        # Folders deployments refer to by name.
artifact_cache_dir = "../state/artifact-cache"   # Put this on your fastest disk.
max_in_flight_copies = 1
copy_buffer_bytes = 1048576
# keep_free_bytes = 10737418240                  # Optional. Leave 10 GiB free. Default 0.
# keep_free_percent = 10                         # Optional. 0 to 100. Default 0.

# Chat templates render in a small separate process. Every line is optional.
[templates]
helper_memory_bytes = 268435456                  # 256 MiB for each helper.
# max_helpers = 2
# render_timeout_millis = 5000
# helper_idle_millis = 60000

[security]
mode = "development"                             # "development" (this machine only) or "mtls".
# For mode = "mtls". fdc join saves these files in ~/.fdc/contexts/<name>/.
# certificate_ref = "file:/home/you/.fdc/contexts/default/worker-cert.pem"
# private_key_ref = "file:/home/you/.fdc/contexts/default/worker-key.pem"
# trust_bundle_ref = "file:/home/you/.fdc/contexts/default/ca-cert.pem"
# The separate CA for data connections. fdc join --lan sets this.
# peer_trust_bundle_ref = "file:/home/you/.fdc/contexts/default/peer-ca-cert.pem"

# Optional. Labels your policy can match.
# [metadata]
# labels = { zone = "rack-1" }
# annotations = { owner = "ml-team" }
```

Create the peer key before the first start. Run this from the folder that holds `config/`:

```sh
mkdir -p state && (umask 077; head -c 32 /dev/urandom > state/worker-peer.key)
```

The blocks below are optional. Add the ones you need to the end of the file.

### Set up LAN discovery by hand

This is for configs you write yourself. `fdc create --lan` and `fdc join --lan` fill in these settings for you. To add them to your own files, follow the [manual mDNS steps](/fdc-cli/networking-and-scale/networks-and-join-keys/#lan-auto-discovery-mdns).

| File | Setting | What it does |
| --- | --- | --- |
| `control.toml` | `[advertise] mdns_service` | Announces control on the LAN under this service name. |
| `control.toml` | `[advertise] mdns_interfaces` | Limits the announcement to these network interfaces. |
| `worker.toml` | `[control] mode = "mdns"` and `service` | Looks for control under the same service name. You can't combine it with `endpoints`. |
| `worker.toml` | `[control] trusted_hosts` | Names the control hosts this worker may connect to, such as `fdc-c-CONTROL_UUID.local`. |
| `worker.toml` | `[network] address_selection = "route_to_control"` | Uses the local address this machine reaches control from. When it changes, the worker reopens its listeners and tells control the new address. IPv6 zone IDs stay on this machine. |
| `worker.toml` | `[network] interfaces` | Limits the worker to these network interfaces. |
| `worker.toml` | `[security] peer_trust_bundle_ref` | The CA for data connections between machines, `peer-ca-cert.pem`. It's separate from `trust_bundle_ref`, which checks control. |

mDNS supplies addresses and never establishes trust. Workers still need certificates from `fdc join` or your own CA.

### Drain when a spot node is reclaimed

All three settings are required in this table. The [spot guide](/fdc-cli/deployment/spot-and-elastic-scaling/#prepare-the-worker-image) shows how to send the notice on each cloud.

```toml
[ephemeral]
orphan_grace_millis = 300000                     # 5 minutes with no control and no work.
termination_action = "systemctl poweroff"        # Then run this. One program, no shell.

[ephemeral.notice_source]
kind = "file"                                    # The file exists and isn't empty.
path = "/run/fdc-reclaim-notice"
# kind = "http_probe"                            # The URL returns status 200.
# url = "http://127.0.0.1:9000/reclaim"
# timeout_millis = 1000
# kind = "sigusr1"                               # Linux and macOS. The worker gets SIGUSR1.
```

### Save checkpoints

With checkpoints on, a reply can resume after its worker stops. `shared_durable` lets another machine take over. `worker_local_only` keeps them on this machine's disk.

```toml
[artifact_stores.checkpoints]
kind = "s3"                                      # "s3" for checkpoints.
endpoint = "https://s3.us-east-1.amazonaws.com"
bucket = "my-fdc-checkpoints"
region = "us-east-1"
path_style = false                               # Optional. Some S3-compatible stores need true.
access_key_id_file = "secrets/s3-access-key-id"
secret_access_key_file = "secrets/s3-secret-access-key"

[state.checkpoint]
enabled = true
residency = "shared_durable"                     # Or "worker_local_only".
store_name = "checkpoints"                       # The table above. Only for shared_durable.
# local_dir = "../state/checkpoints"             # Required for worker_local_only.
kek_path = "secrets/checkpoint.key"              # 32 random bytes. The same on every worker.
pause_headroom_millis = 500                      # Time kept back to save the last checkpoint.
max_blob_bytes = 67108864                        # 64 MiB. The largest single piece.
```

### Keep more prompts in the cache

Saved prompt blocks can move to RAM and then to disk when GPU memory fills up. This needs `runtime_prefix_block_tokens` in `[process]`.

```toml
[state]
paged_kv_enabled = true
host_cache_bytes = 1073741824                    # 1 GiB of RAM. Required with paged_kv_enabled.
# Optional, for a second tier on disk. Set the next four together.
nvme_cache_dir = "../state/kv-cache"
nvme_cache_bytes = 10737418240                   # 10 GiB.
nvme_reuse_threshold = 2                         # Write a block once it has been used this often.
nvme_max_in_flight_writes = 2
```

To write blocks to disk when they're first made, instead of waiting for `nvme_reuse_threshold`, add `kv_creation_tier_placement` to the worker's [`performance_enhancements_add`](#performance). It needs every setting above, and does nothing without the disk tier. See [how it decides what to write](/fdc-cli/models/execution-and-tuning/#save-new-prompt-blocks-to-disk-right-away).

### Read models from a bucket

A deployment can name this store in place of a local folder.

```toml
[artifact_stores.models-bucket]
kind = "s3"                                      # Or "http" with a url.
endpoint = "https://s3.us-east-1.amazonaws.com"
bucket = "my-models"
region = "us-east-1"
access_key_id_file = "secrets/s3-access-key-id"
secret_access_key_file = "secrets/s3-secret-access-key"
# ca_bundle_file = "certs/store-ca.pem"          # Optional. For a private CA.
# connect_timeout_millis = 10000                 # Optional.
# read_timeout_millis = 30000                    # Optional.
```

## Deployment

`deployment.toml` describes the first model control serves. Control records it on first start and uses its own record after that. To add more models later, use [`fdc deploy`](/fdc-cli/models/deploying-models/#write-a-flat-deployment-manifest).

```toml
schema_version = 1
deployment_id = "018f0000-0000-7000-8000-000000000004"    # A UUIDv7.
public_model_name = "qwen3.5-0.8b"                        # What clients send as "model".
runtime_revision = "fd36a77cf9f29abaabf0ab43dbd0667110077e15"   # Keep the value in your package.
context_length = 4096                    # Prompt and reply together.
concurrency = 4                          # Requests one group serves at once.
target_worker_pool = "local"             # A pool in policy.toml.
minimum_groups = 1                       # Keep at least this many copies ready.
# desired_groups = 2                     # Optional. At least minimum_groups.

# Optional. Store the KV cache in fewer bits to fit longer contexts.
# state = { kind = "kv", key = "q8_0", value = "q8_0" }

[model]
revision = "2fc06364715b967f1860aea9cf38778875588b17"     # Your name for this exact file.
digest_algorithm = "sha256"              # "sha256" or "blake3".
digest = "b98ad37becd006ed48691babbee1c2aabba0f4ad0d2a0bb392d9e874ae6905da"
byte_length = 1557662048
# Tried in order. root is a name from the worker's artifact_roots.
sources = [
  { root = "models", relative_path = "qwen3.5-0.8b-f16.gguf" },
  # { store = "models-bucket", key = "qwen3.5-0.8b-f16.gguf" },
]

# A GGUF file holds its own tokenizer, so repeat the model's values.
[tokenizer]
revision = "2fc06364715b967f1860aea9cf38778875588b17"
digest_algorithm = "sha256"
digest = "b98ad37becd006ed48691babbee1c2aabba0f4ad0d2a0bb392d9e874ae6905da"
byte_length = 1557662048
sources = [{ root = "models", relative_path = "qwen3.5-0.8b-f16.gguf" }]

# Optional. How chats render.
# [templates]
# jinja = true                           # Default true.
# prefill_assistant = true               # Default true.
# reasoning = "auto"                     # "auto" (default), "on", or "off".
# reasoning_format = "deepseek"          # "deepseek" (default), "deepseek-legacy", "auto", "none".
# reasoning_budget = -1                  # Thinking tokens. -1 means no limit.
# user_special_tokens = "parse"          # "parse" (default) or "refuse".
# default_kwargs = '{"enable_thinking": true}'   # JSON passed to the template.

# Optional. Used when a request leaves these out.
# [sampling.defaults]
# temperature = 0.7
# top_p = 0.9
```

Get the digest and length from your own file:

```sh
shasum -a 256 ./models/my-model.gguf
wc -c < ./models/my-model.gguf
```

To start control with no model and deploy one later, use this as the whole file:

```toml
schema_version = 1
empty = true
```

## Policy

`policy.toml` sets the rules for every request.

```toml
schema_version = 1
policy_revision_id = "018f0000-0000-7000-8000-000000000002"   # A UUIDv7. Use a new one per change.
generation = 1                           # Raise it with each change.

[inference]
target_ttft_millis = 5000                # Goal for the first token.
request_deadline_millis = 60000          # Stop a request after this long.
max_total_tokens = 4096                  # Prompt and reply together.
require_zero_retention = false           # true allows only providers that keep nothing.
external_route_allowed = false           # false keeps every request in your cluster.
# target_itl_millis = 50                 # Optional. Goal for the gap between tokens.
# allow_subfloor_chunks = false          # Optional. Default false.
# max_cost_microunits = 1000             # Optional. Cost cap for one request.
# allowed_providers = ["example-ai"]     # Optional. Only these external providers.
# allow_distributed_philox_sampling = false   # Optional. Default false.

# Groups of workers. Each pool uses exact_worker_ids or a selector.
[[worker_pools]]
name = "local"                           # What target_worker_pool in deployment.toml refers to.
exact_worker_ids = ["018f0000-0000-7000-8000-000000000003"]

# Optional. A pool that follows worker labels, so new workers need no edit here.
# [[worker_pools]]
# name = "rack-1"
# selector = { match_labels = { zone = "rack-1" } }

# Where requests go. Stages are tried in order.
[dispatch]
revision = 1                             # Raise it when you change the stages.

[[dispatch.stages]]
name = "primary"
worker_pools = ["local"]
# "static_one_group", "least_predicted_work", "min_predicted_ttft",
# "slo_constrained_goodput", or "power_of_two_work_v1".
strategy = "static_one_group"
strategy_revision = 1
require_predicted_ttft = false
# When to try the next stage: no_ready_group, no_compatible_group, no_admittable_group,
# predicted_ttft_objective_miss, entry_worker_nack, forecast_unavailable.
fallthrough_on = []
```

With several copies of a model, `least_predicted_work` spreads requests across them.

The policy that `fdc create --model` writes for a new host is ready for more machines. Its `local` pool takes any approved worker with the label `pool = "local"`, which `fdc join` gives each new worker, and it uses `least_predicted_work`:

```toml
[[worker_pools]]
name = "local"
selector = { match_labels = { pool = "local" } }
```

FDC leaves the files of an existing host alone. To get the same result there, edit `policy.toml` yourself. The label alone doesn't give a worker access. It still has to enroll, be approved, and reach control and the model files.

### Allow an external provider

Set `external_route_allowed = true` in `[inference]`, then add these blocks to choose when a request may leave.

```toml
[inference.external_fallback]
# Any of: no_placement, overloaded, model_or_worker_unavailable, forecast_unavailable,
# predicted_sla_miss, completion_deadline_miss, pre_token_timeout.
allowed_causes = ["no_placement", "overloaded"]
sla_miss = "hard_reject_local"           # Or "prefer_external".
max_pre_commit_attempts = 2              # Tries before the first token.
allowed_endpoints = ["chat_completions"] # Also "responses" and "completions".
provider_set = "approved"                # Optional. A set named below.

[[provider_sets]]
name = "approved"
providers = ["example-ai"]               # IDs from control.toml.
```

## Operator CLI

`fdcctl.toml` and a context's `client.toml` share one format. `fdc join` writes `client.toml` for you.

```toml
schema_version = 1
endpoint = "http://127.0.0.1:7443"       # Control's native_grpc address.

[security]
mode = "development"                     # Loopback addresses only.
```

Use this version to reach control on another machine:

```toml
schema_version = 1
endpoint = "https://control.example.org:7443"   # A name in control's certificate.

[security]
mode = "mtls"
# Paths inside this file's folder.
certificate_ref = "file:client-cert.pem"
private_key_ref = "file:client-key.pem"
trust_bundle_ref = "file:ca-cert.pem"
```

`fdc join --lan` writes version 2, which adds a `[discovery]` table. The client finds control's current address over mDNS, so you don't join again when it changes:

```toml
schema_version = 2
endpoint = "https://fdc-c-CONTROL_UUID.local:7443"   # Control's stable name, not an IP address.

[discovery]
mode = "mdns"
service = "_fdc-control._tcp.local"
# interfaces = ["en0"]                               # Optional. Use these network interfaces only.

[security]
mode = "mtls"
certificate_ref = "file:client-cert.pem"
private_key_ref = "file:client-key.pem"
trust_bundle_ref = "file:ca-cert.pem"
```

On the machine that runs control, the local context connects over loopback instead. It uses IPv4 or IPv6 to match the listener saved in `control.toml`, whatever state your network interfaces are in.

## Context and credentials

A context is a saved connection to an FDC network. Each command reads its addresses and credentials from the active context.

| Path | What FDC reads or stores |
| --- | --- |
| `~/.fdc/current` | The saved context name. With no selection file, the CLI uses `default`. |
| `~/.fdc/contexts/<name>/client.toml` | The operator connection with `schema_version = 1`, `endpoint`, and `[security]`. After `fdc join --lan`, it's `schema_version = 2` with a `[discovery]` table too. |
| `~/.fdc/contexts/<name>/peer-ca-cert.pem` | The separate CA for data connections between machines, saved by `fdc join --lan`. |
| `~/.fdc/contexts/<name>/api-origin` | The upstream HTTPS origin for a client launched through FDC. Use the origin alone, such as `https://localhost:8443`, with no path beyond `/`. |
| `~/.fdc/contexts/<name>/api-token` | The credential for that upstream API. On Unix, use an owner-only regular file with mode `0600` in a private context directory. |
| `~/.fdc/hosts/<name>/` | The host, control, worker, deployment, and policy files `fdc create --model` writes for that context. On a machine that joined as a worker, just the host and worker files, written by `fdc join`. |
| `~/.fdc/plugins/<id>/integration.toml` | An integration you installed for your account. |
| `~/.fdc/rollback/<id>.json` | The private record FDC uses to undo its integration config changes. |
| `~/.fdc/publisher.ed25519` | The optional trusted publisher key for updates. `fdc create` requires it when you install signed components. |
| `~/.fdc/releases/` | Release verification and rollback state. |
| `~/.fdc/installed/` | Where `fdc create` looks for installed release information. |

### Environment variables

| Variable | When to use it |
| --- | --- |
| `FDC_JOIN_KEY` | Provide a join key to `fdc join` when you pass neither `--key-file` nor `--stdin`. |
| `FDC_CONFIG_B64` | Pass a base64 profile to `fdc profile import` when you omit `--file`. |
| `FDC_RELEASE_URL` | Set the updater’s download directory when you omit `--release-url`. |
| `FDC_GATEWAY_CONFIG` | Choose the config file for `fdc gateway status`, `metrics`, and `reload`. |
| `FDC_RELAY_CONFIG` | Choose the config file for `fdc relay status`. |
| `FDC_MIRROR`, `FDC_VERSION`, `FDC_INSTALL_DIR` | Set the initial setup installer’s release root, version, and install directory. |
| `OPENAI_BASE_URL`, `OPENAI_API_KEY`, `ANTHROPIC_BASE_URL`, `ANTHROPIC_API_KEY`, `FDC_BASE_URL`, `FDC_API_KEY` | FDC passes the variables named in your integration manifest to the client it launches. These point the client at the local connection and give it a session credential. |

## Gateway

A gateway is one HTTPS address that picks a specialist or a cluster for each request. Use absolute paths, because relative ones start from the folder you run the command in.

```toml
listen = "0.0.0.0:8443"
admin_url = "https://gateway.example.org:8443"   # Where the CLI reaches this gateway. No path.
cluster_id = "fdc-production"                    # The same on every gateway replica.
gateway_id = "gateway-1"                         # Different on every replica.

certificate_pem = "/etc/fdc/gateway/tls.pem"
private_key_pem = "/etc/fdc/gateway/tls-key.pem"
ca_pem = "/etc/fdc/gateway/ca.pem"               # Lets the CLI verify the gateway, and the gateway
                                                 # verify clusters it asks for decisions.

# Three different files of 32 random bytes each.
admin_key = "/etc/fdc/gateway/admin.key"           # Status, reload, and route changes.
ingress_key = "/etc/fdc/gateway/ingress.key"       # Checks tokens on incoming requests.
delegation_key = "/etc/fdc/gateway/delegation.key" # Signs the tokens clients take to control.

directory = "/etc/fdc/gateway/directory.json"    # Your clusters and what each one serves.
max_cells = 16                                   # Clusters in the directory.
max_directory_bytes = 1048576                    # Largest directory file.
max_connections = 1024
max_request_bytes = 1048576
# max_catalog_bytes = 16777216                   # Optional. Default max_request_bytes x max_connections.
timeout_seconds = 10
delegation_ttl_seconds = 30                      # How long a client has to use its token.

# At least one route is needed.
# Apps launched with `fdc run --gateway` send route_id as the model name.
# Direct callers send it as "route" in the body of POST /v1/route.
[[routes]]
route_id = "coder-auto"
enabled = true
base_model = "my-model"                  # Optional. Default: the first candidate's base_model.
affinity = "request"                     # Optional. A standalone gateway only supports "request".
# What to do when no rule or decision model settles a request. Optional.
# "fail_closed" (default) refuses it, "local_rule_fallback" goes by ready and
# then priority, and "base_model_fallback" uses base_model.
on_decision_error = "local_rule_fallback"
# max_alternatives = 2                   # Optional. Default: every candidate.
# decision_provider_id = "router-model"  # Optional. A provider below that picks the candidate.
# local_decision_provider_id = "chooser" # Optional. Used when the first one can't be. Its endpoint
                                         # has to be fdc://, 127.0.0.1, or [::1].

[[routes.candidates]]
candidate_id = "code-reviewer"           # A model name or an adapter set's --as name.
base_model = "my-model"
priority = 10                            # Optional. Higher wins a tie. Default 0.
ready = true                             # Optional. Default false. Leave it out to have [warm] load adapter_ids.
# adapter_ids = ["ADAPTER_ID"]           # Optional. What to warm.
# requires_external_egress = false       # Optional. true if it runs outside your cluster.
# Optional. For an aLoRA specialist. The gateway then skips this candidate
# when a request blends more than one adapter.
# [routes.candidates.alora]
# is_alora = true
# simultaneous_positive_mixture = false
# required_invocation_boundary = "review"   # Optional. Only match this x-fdc-invocation-boundary header.

[[routes.candidates]]
candidate_id = "my-model"
base_model = "my-model"
ready = true

# Optional. Send requests that carry these hints to one candidate.
[[routes.local_rules]]
rule_id = "reviews"
required_hints = { task = "review" }
target_model = "code-reviewer"           # A candidate_id above.

# Optional. A model that picks candidates, runs requests, or both.
# An https endpoint has to use a certificate this machine's operating system trusts.
# [[providers]]
# provider_id = "router-model"
# kind = "openai_compatible"             # Also "anthropic_compatible" or "local_deployment".
# endpoint = "https://control.example.org:8443/v1/chat/completions"   # The full request URL.
# model = "small-router"
# purpose = "decision"                   # "decision", "execution", or "both".
# locality = "local"                     # Or "remote".
# credential_ref = "env:ROUTER_API_KEY"  # Or "file:/path", or "" for none.
# timeout_ms = 2000
# enabled = true

# Optional. A decision model deployed on one of your clusters. These values are fixed for
# an fdc:// endpoint: kind, purpose, locality, and an empty credential_ref.
# [[providers]]
# provider_id = "chooser"
# kind = "local_deployment"
# endpoint = "fdc://018f0000-0000-7000-8000-000000000010"   # A cell_id from directory.json.
# model = "small-decider"                # The decision model's public name. Not a route name.
# purpose = "decision"
# locality = "local"
# credential_ref = ""
# timeout_ms = 2000
# enabled = true
# abstain_below = 0.6                    # Optional. Above 0, up to 1. Needs an LFM3 decision model.
# routing_hint_keys = ["task"]           # Optional. Hints the model may see. Default: none.

# Optional. Ask a cluster to load a specialist that a route picked but isn't ready.
# Every setting is required unless it's marked optional.
# [warm]
# control_client_config = "/etc/fdc/gateway/operator-client.toml"   # An operator's mTLS client config.
# local_cell_id = "018f0000-0000-7000-8000-000000000010"   # The cluster that config connects to.
# Other clusters. Optional, unless you leave out local_cell_id.
# cell_client_configs = { "018f0000-0000-7000-8000-000000000020" = "/etc/fdc/gateway/cell-b-client.toml" }
# max_pending_hints = 256
# max_queue_bytes = 262144
# max_in_flight = 4
# max_dedup_entries = 1024
# cooldown_seconds = 30
# rpc_timeout_millis = 5000
# to_disk = false                        # Optional. true saves a copy on disk without loading it.
```

Routes and providers you change from the CLI are saved beside the directory file and replace the ones here.

`abstain_below` and `routing_hint_keys` only work with an `fdc://` endpoint. On any other provider, the gateway refuses the config. See [how a hosted decision model picks a candidate](/fdc-cli/networking-and-scale/federation-and-gateway/#host-the-decision-model-on-your-own-cluster).

A private request only uses a decision provider whose endpoint is `fdc://` or a loopback IP address, `127.0.0.1` or `[::1]`. It skips every other one, even with `locality = "local"`, and `localhost` doesn't count as loopback.

`directory.json` lists your clusters. Use each cluster's own ID for `cell_id`, and set `observed_unix` to the time you checked it, in Unix seconds. The gateway skips a cluster once its entry is older than `ttl_seconds`, so keep the file fresh. After each update, raise `revision` and run `fdc gateway reload`. The gateway refuses a changed file whose `revision` hasn't gone up.

`authority_revision` has to match the cluster's own value. `fdc gateway delegate --scope discovery` prints both the cell ID and the revision.

`models` lists everything the cluster serves, and `ready_models` lists what is loaded right now. The gateway prefers names in `ready_models`, so leave that list out if you can't keep it current.

`control_url` is optional. Set it on a cluster that hosts a decision model. It's the `https` address of that control's `api_https` listener, with no path, and the gateway sends its decision requests there. The decision model has to be in both `models` and `ready_models`, or the gateway falls back without asking it. The gateway only trusts certificates signed by a CA in `ca_pem`, so add the CA that signed this control's certificate to that file.

```json
{
  "revision": 1,
  "cells": [
    {
      "cell_id": "018f0000-0000-7000-8000-000000000010",
      "authority_revision": 1,
      "healthy": true,
      "observed_unix": 1798761600,
      "ttl_seconds": 300,
      "control_url": "https://control-a.example.org:8443",
      "models": ["my-model", "code-reviewer", "small-decider"],
      "ready_models": ["my-model", "code-reviewer", "small-decider"],
      "routes": ["coder-auto"]
    }
  ]
}
```

Create the keys, then check the config and the files it names before you start the gateway:

```sh
(umask 077; for k in admin ingress delegation; do head -c 32 /dev/urandom > "$k.key"; done)
fdc gateway validate --config ./gateway.toml
```

### Gateway client

Give `gateway-client.toml` to each person who uses `fdc run --gateway`. It holds no signing keys.

```toml
url = "https://gateway.example.org:8443"
ca_pem = "./gateway-ca.pem"              # Verifies the gateway. Relative to this file's folder.
# server_name = "gateway.example.org"    # Optional. The certificate's name, if url uses an IP address.
timeout_ms = 5000                        # Optional. 100 to 60000. Default 5000.

# Optional. Other clusters a route may send you to, by cell ID.
# Without this, only your home cluster is accepted.
[cell_endpoints]
"018f0000-0000-7000-8000-000000000010" = "https://control-a.example.org:8443"
"018f0000-0000-7000-8000-000000000020" = { url = "https://10.0.2.10:8443", server_name = "control-b.example.org" }
```

See [how to start and check a gateway](/fdc-cli/networking-and-scale/federation-and-gateway/#start-and-check-a-gateway).

## Relay

A relay connects machines that can't reach each other. The [relay setup guide](/fdc-cli/networking-and-scale/self-hosted-relay/#run-the-component) walks through running one.

```toml
# The address devices join through: tls:// or https://, with a port. "off" disables the relay.
relay_mode = "tls://relay.example.org:7450"
bootstrap_listen = "0.0.0.0:7450"        # For devices that are joining.
inference_listen = "0.0.0.0:7451"        # For model traffic.
revocations_file = "/etc/fdc/relay/revocations.toml"   # Send SIGHUP to reload it.
# admin_socket = "/run/fdc/relay.sock"   # Optional. Lets fdc relay status read counters.

# Every limit is required and above zero.
[ceilings]
max_active_circuits = 64                 # Relayed connections open at once.
max_bootstrap_reservations = 16          # Devices joining at once.
max_bytes_per_sec = 125000000            # About 1 Gbit/s.
per_circuit_buffer_bytes = 262144        # 256 KiB for each connection.
idle_timeout_ms = 60000                  # Close a quiet connection after this long.

[tls]
certificate_pem = "/etc/fdc/relay/tls.pem"
private_key_pem = "/etc/fdc/relay/tls-key.pem"
inference_client_ca_pem = "/etc/fdc/relay/clients-ca.pem"   # Signs the devices that send model traffic.

# Two Ed25519 public keys, each written as 32 numbers. Use a different key for each.
# These are placeholders. Replace them with the keys that sign your relay tickets.
[issuers]
bootstrap = [
  1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1,
  1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1,
]
inference = [
  2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2,
  2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2,
]
```

To print a public key as numbers:

```sh
openssl pkey -in ticket-key.pem -pubout -outform DER | tail -c 32 | od -An -v -tu1
```

`revocations.toml` lists access you've taken back. Start with nothing revoked:

```toml
principals = []
grants = []
```

## Performance

These settings go at the top of a worker or control config, before any table:

| What you write | What you get |
| --- | --- |
| Nothing | The engine's defaults, limited to what your config supports |
| `performance_enhancements_add = ["name"]` | The defaults, plus the features you name |
| `performance_enhancements_remove = ["name"]` | The defaults, without the features you name |
| `performance_enhancements = ["name"]` | Only the features you name. Every default is off. |
| `performance_enhancements = []` | Every feature off, for a clean baseline |

These are the defaults:

| Role | On by default |
| --- | --- |
| Worker | `exact_prefix_reuse` and `coalesced_prefix_copy` (once you set a block size), `subfloor_prompt_chunks`, `concurrent_group_sends`, `native_output_handoffs`, `compute_transfer_overlap`, `lossless_activation_coding`, `saved_stage_sizing`, `sparse_penalties`, `overlapped_range_lists`, `value_per_byte_cache_reclaim`, `distributed_moe_experts`, `cross_host_tensor_parallel`, and, on Linux, `linux_gguf_page_cache_release` |
| Control | `subfloor_prompt_chunks`, `lossless_activation_coding`, `measured_route_windows`, `heterogeneous_placement_search`, `independent_device_contexts`, `measured_placement_selection`, `measured_cut_balance`, `measured_member_search`, `kv_pressure_ranking`, `pipelined_prompt_forecast`, `overlapped_range_lists`, `prefix_hit_scoring`, `power_of_two_work_v1`, `skip_unchanged_reconcile`, and, once you configure it, `forecast_correction` |

Workers also have four [disk-streaming enhancements](#disk-streaming-enhancements) on by default. They do nothing until a worker streams weights from disk.

Everything else stays off until you name it.

**Use the defaults.** Set a block size, which prompt reuse needs:

```toml
[process]
runtime_prefix_block_tokens = 64
```

**Add or remove a feature.** Name only what you want to change. FDC keeps the other defaults. This worker config adds prompt reuse across compatible aLoRA adapters, and turns off one of the defaults:

```toml
performance_enhancements_add = ["alora_effective_prefix_reuse"]
performance_enhancements_remove = ["coalesced_prefix_copy"]

[process]
runtime_prefix_block_tokens = 64
```

You can use either line without the other.

**Turn everything off.** Use this as the baseline when you compare results:

```toml
performance_enhancements = []
```

These are excerpts, so add the lines to your existing file. Restart the role to apply a change.

Some features need others:

- When you remove a feature, the defaults that depend on it turn off too. Removing `exact_prefix_reuse` also turns off `coalesced_prefix_copy`. In control, removing `measured_placement_selection` also turns off `measured_cut_balance` and `measured_member_search`.
- When you add a feature, everything it needs has to be on. If something is missing, the role doesn't start. The table below lists what each one needs.

These also stop a role from starting:

- `performance_enhancements` in the same file as `performance_enhancements_add` or `performance_enhancements_remove`, even if a list is empty
- A misspelled or repeated name, or the same name in both the add and remove lists
- A feature that belongs to the other role

FDC reuses prompts in whole blocks of `runtime_prefix_block_tokens`. The value has to fit within `runtime_context_tokens`.

| Name | Where it goes | What you get | What it needs |
| --- | --- | --- | --- |
| `exact_prefix_reuse` | Worker and control | Repeated prompts skip the part already read | `runtime_prefix_block_tokens` in the worker's `[process]` |
| `speculative_decoding` | Worker and control | Several tokens from one pass | The [`[speculative]`](#draft-ahead-with-speculative-decoding) table in control |
| `bounded_draft_kv` | Worker only | A `draft_model` drafter keeps working on prompts longer than its own context | `speculative_decoding` in both files, `strategy = "draft_model"`, and a full-attention draft model on the same worker as the target |
| `branched_eagle3` | Worker only | An EAGLE-3 head tries several next tokens at once instead of one chain | `speculative_decoding` in both files, `strategy = "eagle3"`, an [`[[eagle3_draft]]`](#draft-ahead-with-speculative-decoding) entry, and `runtime_pool_tokens`, with the whole model on one worker |
| `pd_disaggregation` | Worker and control | One group reads prompts while another writes replies | At least two ready groups for the model, and a fast link between them |
| `ring_context_parallel_prefill` | Worker and control | Several groups share the reading of one long prompt | A fast link between the groups |
| `streaming_weight_residency` | Worker only | Runs a Llama or Qwen3.5 model that doesn't fit in memory by reading its layers from the SSD | `uncached_direct_weight_io` as well, when the model is bigger than the machine's memory |
| `moe_expert_caching` | Worker only | Keeps recently used experts of a mixture-of-experts model in memory and reads the rest from the SSD | The same |
| `kv_creation_tier_placement` | Worker only | New prompt blocks are saved to disk when they're made, not after they've been reused | `exact_prefix_reuse`, which is on by default once you set a block size, and RAM and disk tiers in [`[state]`](#keep-more-prompts-in-the-cache) |
| `alora_effective_prefix_reuse` | Worker only | aLoRA adapters share the start of a prompt | `exact_prefix_reuse`, which is on by default once you set a block size |
| `subfloor_prompt_chunks` | Worker and control | Long prompts are read in smaller pieces, so they interrupt active replies for less time | In the policy’s `[inference]` table, `allow_subfloor_chunks = true` and a `target_itl_millis` goal for the gap between tokens |
| `cpu_variants` | Worker only | The worker picks the packaged build that matches its CPU | Nothing else. The gain depends on your CPU and model, so measure it. |
| `owned_group_handoffs` | Worker only | Less copying when a worker passes data to the next group | Memory set aside in `[network].owned_handoff_bytes`. When that fills up, the worker copies as usual. |

`kv_creation_tier_placement`, `bounded_draft_kv`, and `branched_eagle3` only go in `worker.toml`. Control refuses to start if you list one in `control.toml`. In the engine source they're bits 57, 58, and 59 of the feature set. Each worker's capability list shows whether a feature is on as `state:enabled:<name>`.

If you build from source, `FDC_GGML_BACKENDS` selects the native backends, such as `CPU;BLAS;METAL` on a Mac with those toolchains.

[Execution and tuning](/fdc-cli/models/execution-and-tuning/) explains when each kind of feature pays off, and the [engine performance settings](https://github.com/0markill/fdc/blob/main/docs/performance-configuration.md) cover the details.

### Disk-streaming enhancements

These four worker enhancements apply when a stage reads its weights from disk while it runs.

| Name | Engine bit | What you get | What it needs |
| --- | --- | --- | --- |
| `parallel_verified_streaming` | 60 | SHA-256 checks run on the lane that finished the read, alongside prefetch and compute | A storage queue deeper than 1 |
| `batched_direct_storage_io` | 61 | Two neighboring reads go to the operating system as one native batch | `uncached_direct_weight_io`. Without it, the worker starts and the batch path reports `Disabled`. |
| `verified_sweep_scheduling` | 62 | Shared reads are planned once, and eviction counts the cost of loading data again | Nothing else. Draft-width pricing applies to MoE speculation with `moe_front_pass_prediction`. |
| `selective_streaming_layouts` | 63 | Two neighboring blocks of the original file are read together, with no second copy on disk | Nothing else. A stage uses this or native batching, whichever measured faster. |

All four are permitted by default, but they don't turn streaming on, and a stage that fits in memory pays nothing for them. Each streaming stage times them first and uses only the ones that are faster.

**Stream a dense model.** This works for Llama and Qwen3.5 models, and keeps all four permitted:

```toml
performance_enhancements_add = ["streaming_weight_residency", "uncached_direct_weight_io"]
```

**Opt out of one or more.** Streaming carries on with ordinary verified reads. This removes all four:

```toml
performance_enhancements_remove = [
  "parallel_verified_streaming",
  "batched_direct_storage_io",
  "verified_sweep_scheduling",
  "selective_streaming_layouts",
]
```

If you also add features, put both lines in the same file. To turn off every worker enhancement, including streaming itself, use the exact empty list on its own:

```toml
performance_enhancements = []
```

These names only go in `worker.toml`. Control refuses to start if `control.toml` names one in `performance_enhancements`, `performance_enhancements_add`, or `performance_enhancements_remove`.

See [how each one works, how FDC picks between them, and how to check what a stage selected](/fdc-cli/models/execution-and-tuning/#disk-streaming-acceleration).
