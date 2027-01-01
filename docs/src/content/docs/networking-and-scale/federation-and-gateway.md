---
title: Federation and gateway
description: Give people one HTTPS address that picks a specialist or a cluster for each request. Each cluster still decides who can use it.
---

Run a standalone gateway when you want one HTTPS address that picks the right specialist or cluster for each request. It works for one cluster with several adapters, and for independent clusters that agree to share.

The gateway chooses where a request should go, but it never runs the model or sees the prompt. Each cluster still decides who can use it and whether to accept a request. The cluster that issued a person's credentials also has to approve each routed request they make.

Federation means linking clusters run by different people, such as two teams or two homes, so people on one can run requests on another. Each cluster keeps its own users, workers, and policy.

If you run one cluster and your apps already know which model they want, you don't need a gateway. [Name your adapter sets](/fdc-cli/adapters-and-routing/mixture-of-loras/#give-the-set-a-model-name) and call them directly.

## How a routed request flows

```mermaid
flowchart TB
  accTitle: How a request goes through a standalone gateway
  accDescr: The client asks its home cluster for a short-lived token, then asks the gateway to choose a target. The gateway replies with a target, fallbacks, and a second token, and can ask a cluster to load a specialist in the background. The client sends its request with that token to the chosen cluster. That cluster checks that a target is ready, gets approval from the home cluster, and streams the answer back.
  client["Client or fdc run --gateway"]
  home["Home cluster's control<br/>owns the caller's credentials"]
  subgraph gw["Standalone fdc-gateway"]
    route["POST /v1/route"]
    chooser["Your rules or<br/>a decision model"]
    warm["Background warming"]
    route --> chooser
    route -.->|specialist not ready| warm
  end
  exec["Chosen cluster's control<br/>checks a target is ready"]
  workers["Worker group<br/>runs the model"]

  client -->|1: ask for a token| home
  client -->|2: ask for a route| route
  route -->|3: target, fallbacks, and a new token| client
  client -->|4: send the request| exec
  exec <-->|5: approve it once| home
  exec --> workers
  warm -.->|load this adapter| exec
  class workers vram
```

1. **Get a token.** The client asks its home cluster for a short-lived token. The token never grants more than the caller already has.
2. **Ask for a route.** The client sends that token to the gateway, which drops anything the caller can't use, then applies your rules or asks a decision model.
3. **Get a target.** The gateway replies with a target, a list of fallbacks, and a second token that is good for this one request on the chosen cluster.
4. **Send the request.** The client sends its prompt to the chosen cluster, never to the gateway. That cluster checks the target and then the fallbacks, in order, until it finds one that is ready.
5. **Approve and run.** The home cluster approves the request once, and the answer streams back to the client.

Requests that name a model or an `--as` name directly skip steps 1 to 3.

## Start and check a gateway

### 1. Create keys and turn on gateway support

Create three separate key files that only the gateway's user can read:

```sh
mkdir -p /etc/fdc/gateway
(umask 077; for k in admin ingress delegation; do head -c 32 /dev/urandom > "/etc/fdc/gateway/$k.key"; done)
```

Keep `admin.key` on the gateway and on operators' machines. Copy `ingress.key` and `delegation.key` to every control server that works with this gateway, and add this to each `control.toml`. Control has to run in `mtls` mode with enrollment on.

```toml
[gateway]
ingress_key_file = "/etc/fdc/gateway/ingress.key"
delegation_key_file = "/etc/fdc/gateway/delegation.key"
cluster_id = "fdc-production"            # The same value as in gateway.toml.
delegation_ttl_seconds = 30
```

:::caution
Anyone who holds `ingress.key` and `delegation.key` can sign tokens that the other clusters accept. Share them only with clusters you trust to vouch for their own users.
:::

If a person from one cluster should be able to run requests on another, each control also needs to know its peer. [Add `home_cells` and `execution_cells`](/fdc-cli/reference/configuration/#enable-gateway-delegations-and-federation-on-control).

### 2. Write the gateway's files

`gateway.toml` holds the listen address, keys, routes, and optional decision models. `directory.json` lists your clusters and what each one serves. The [gateway config reference](/fdc-cli/reference/configuration/#gateway) has a complete example of both.

Each cluster's `cell_id` and `authority_revision` in `directory.json` have to match what its control reports, or the gateway answers `503`. Read them from a context connected to that cluster:

```sh
fdc gateway delegate --scope discovery | jq '{home_cell_id, authority_revision}'
```

### 3. Validate and serve

```sh
fdc gateway validate --config /etc/fdc/gateway/gateway.toml
fdc gateway serve --config /etc/fdc/gateway/gateway.toml
```

Validation prints `valid`, and `serve` prints the address it's listening on. From another terminal, check readiness, read the counters, or reload `directory.json`:

```sh
export FDC_GATEWAY_CONFIG=/etc/fdc/gateway/gateway.toml
fdc gateway status
fdc gateway metrics
fdc gateway reload
```

Reload reads `directory.json` only. Restart the gateway to apply changes to `gateway.toml`.

### Change routes while it runs

`fdc route` and `fdc provider` change a running gateway straight away. They ignore `FDC_GATEWAY_CONFIG` and use your active context, so save a copy of `gateway.toml` as `~/.fdc/contexts/<name>/gateway.toml`. The `ca_pem` and `admin_key` files it names have to exist on your machine. The other keys and files don't.

```sh
fdc route preview assistant-auto --hint task=review
fdc route list
```

:::caution
The first change you make this way saves every route and provider beside the directory file, as `directory.json.admin.json`. From then on the gateway uses that file and ignores the `[[routes]]` in `gateway.toml`, even after a restart. Keep making route changes from the CLI.
:::

## Use the gateway from `fdc run`

Give each person a small `gateway-client.toml`. It holds no signing keys.

```toml
url = "https://gateway.example.org:8443"
ca_pem = "./gateway-ca.pem"
timeout_ms = 5000

# Only needed when a route can choose a cluster other than your home cluster.
[cell_endpoints]
"018f0000-0000-7000-8000-000000000010" = "https://control-a.example.org:8443"
"018f0000-0000-7000-8000-000000000020" = "https://control-b.example.org:8443"
```

Launch a supported app with `--gateway` and use the route's name as the model:

```sh
fdc run --gateway ./gateway-client.toml codex -- codex --model assistant-auto
fdc run --gateway ./gateway-client.toml claude-code -- claude --model assistant-auto
```

FDC gets the tokens, asks for a route, and forwards each request for you. When the app exits, its local connection and session credential go away.

A few things to know:

- A request to a route can be up to 1 MiB. Larger ones get `413`. Requests that name a model directly don't have this limit.
- Your app can send up to 16 hints, each in its own `x-fdc-route-hint: key=value` header.
- To keep both the routing decision and the answer inside your clusters, add `"private": true` to the body of a request to a route.

## Call the gateway directly over HTTPS

Your own scripts can follow the same steps. `fdc gateway delegate` gets the first token from your home cluster.

### 1. See which routes you can use

```sh
DISCOVERY_TOKEN=$(fdc gateway delegate --scope discovery | jq -r .delegation_token)

curl -sS --cacert ./gateway-ca.pem \
  -H "x-fdc-delegation: $DISCOVERY_TOKEN" \
  https://gateway.example.org:8443/v1/routes | jq .
```

### 2. Ask for a route

```sh
INGRESS_TOKEN=$(fdc gateway delegate --route assistant-auto | jq -r .delegation_token)

HANDOFF=$(curl -sS --fail-with-body --cacert ./gateway-ca.pem \
  -H "x-fdc-delegation: $INGRESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{ "route": "assistant-auto", "routing_hints": { "task": "review" } }' \
  https://gateway.example.org:8443/v1/route)

TARGET=$(echo "$HANDOFF" | jq -r .target)
EXEC_TOKEN=$(echo "$HANDOFF" | jq -r .delegation)
echo "$HANDOFF" | jq '{target, alternatives, execution_cell_id, request_id}'
```

The gateway rejects fields it doesn't know, so send only the ones you need. To keep a request inside your clusters, add `--private` to `fdc gateway delegate`. The token carries that choice, so it doesn't go in the body.

| Answer from `/v1/route` | What it means |
| --- | --- |
| `400` | The body isn't valid, or it has a field the gateway doesn't know. |
| `401` | The token is missing, expired, or for something else. Get a new one. If a new token fails too, check the route's [hosted decision model](#host-the-decision-model-on-your-own-cluster). |
| `403` | You can't use this route, or the route refused to choose. See [`on_decision_error`](#use-a-decision-model-to-pick-specialists). |
| `404` | There's no route with that name. |
| `503` | The gateway is busy, or no cluster in the directory is healthy and up to date for this route. Try again after `Retry-After`. |

To see why a request went where it did, pass its `request_id` to `fdc route explain`.

### 3. Send the request

`execution_cell_id` tells you which cluster to call. Send the prompt there, with `target` as the model and the second token in `x-fdc-delegation`:

```sh
curl -sS --cacert ./control-ca.pem \
  -H "Authorization: Bearer $FDC_API_KEY" \
  -H "x-fdc-delegation: $EXEC_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{
    \"model\": \"$TARGET\",
    \"messages\": [{ \"role\": \"user\", \"content\": \"Summarize the risks in this change.\" }]
  }" \
  https://control-a.example.org:8443/v1/chat/completions
```

### Retry without running a request twice

When a cluster can't take a routed request, the `x-fdc-replay-disposition` header says whether the model may have run:

| Status and header | What happened | What to do |
| --- | --- | --- |
| `503`, `safe_no_execution`, with `Retry-After` | No target was ready, or a cluster was briefly out of reach. Nothing ran. | Wait, then start again from a new token. |
| `409`, `committed_execution` | This request was already accepted once. | Don't resend it automatically. |
| `503`, `uncertain_execution`, no `Retry-After` | The connection dropped after the request was sent, so it may have run. | Check before you send it again. |

## Use a decision model to pick specialists

When no rule matches, a route can ask a model to rank the candidates. It never gets the prompt. There are two ways to connect one:

- **A chat model over HTTP.** It gets the route name, the candidate names, and the request's hints, so give your specialists names that say what they do.
- **[A decision model hosted on your cluster](#host-the-decision-model-on-your-own-cluster).** It gets only the hints you allow, and can say it doesn't know.

For a chat model, add it to `gateway.toml`, then name it on the route:

```toml
[[providers]]
provider_id = "local-chooser"
kind = "openai_compatible"               # Also "anthropic_compatible" or "local_deployment".
endpoint = "https://control.example.org:8443/v1/chat/completions"   # The full request URL.
model = "small-router"
purpose = "decision"                     # "decision", "execution", or "both".
locality = "local"                       # Or "remote".
credential_ref = "file:/etc/fdc/gateway/chooser-api.key"   # Or "env:VAR", or "" for none.
timeout_ms = 2000
enabled = true

[[routes]]
route_id = "assistant-auto"
decision_provider_id = "local-chooser"
on_decision_error = "local_rule_fallback"
# The rest of the route goes here.
```

The gateway checks an `https` endpoint against the operating system's trusted certificates. If your cluster uses a private certificate authority, install it on the gateway's machine first.

A private request skips this provider unless its endpoint is a loopback IP address, `127.0.0.1` or `[::1]`. `locality = "local"` and `localhost` aren't enough. To have a model choose for private requests, use a hosted decision model.

Add a provider that needs a credential, or a `local` one that isn't on a loopback address, to `gateway.toml` and restart. `fdc provider add` refuses a credential or address the file doesn't already list, so that someone who can change routes can't send your keys elsewhere.

`on_decision_error` covers every request that no rule or decision model settles, including on routes that have no decision model:

| Value | What the gateway does |
| --- | --- |
| `fail_closed` (default) | Refuses the request with `403`. |
| `local_rule_fallback` | Picks by `ready`, then by `priority`. |
| `base_model_fallback` | Uses the route's base model. |

### Host the decision model on your own cluster

The gateway can use a [decision model you've deployed](/fdc-cli/models/deploying-models/#serve-a-decision-model) on any cluster in `directory.json`. There's no API key to store, because each decision uses the caller's own permissions.

1. Deploy the decision model on the cluster that will host it. That cluster's control needs the [`[gateway]` table](#1-create-keys-and-turn-on-gateway-support).

2. In `directory.json`, add `control_url` to that cluster's entry and list the model in both `models` and `ready_models`. Raise `revision`, then run `fdc gateway reload`.

   ```json
   {
     "cell_id": "018f0000-0000-7000-8000-000000000010",
     "authority_revision": 1,
     "healthy": true,
     "observed_unix": 1798761600,
     "ttl_seconds": 300,
     "control_url": "https://control-a.example.org:8443",
     "models": ["my-model", "code-reviewer", "small-decider"],
     "ready_models": ["my-model", "code-reviewer", "small-decider"],
     "routes": ["assistant-auto"]
   }
   ```

   `control_url` is the address of control's `api_https` listener: `https`, a host, and a port, with no path. The gateway only trusts CAs in its `ca_pem` file, so add the CA that signed this control's certificate.

3. In `gateway.toml`, add the provider, name it on the route, and restart the gateway:

   ```toml
   [[providers]]
   provider_id = "chooser"
   kind = "local_deployment"
   endpoint = "fdc://018f0000-0000-7000-8000-000000000010"   # The cell_id from step 2.
   model = "small-decider"
   purpose = "decision"
   locality = "local"
   credential_ref = ""
   timeout_ms = 2000
   enabled = true
   abstain_below = 0.6                      # Optional. Needs an LFM3 decision model.
   routing_hint_keys = ["task"]             # Optional. Without it, no hints are sent.

   [[routes]]
   route_id = "assistant-auto"
   decision_provider_id = "chooser"
   on_decision_error = "local_rule_fallback"
   # The rest of the route goes here.
   ```

Callers need permission to use the decision model as well as the specialists. If you limit a token with `fdc gateway delegate --model`, include the decision model. If the model isn't on the caller's home cluster, the two clusters also need to be [linked](/fdc-cli/reference/configuration/#enable-gateway-delegations-and-federation-on-control).

#### What the model sees

The gateway sends one `choice` question to `/v1/systemone`. It holds the hints named in `routing_hint_keys`, and the candidates as `c0`, `c1`, and so on, in the order they appear in the route. Candidates the caller can't use are left out before numbering. The model never gets the prompt, the route name, or the names of your specialists and adapters.

So the model has to know what each number stands for. Use one tuned on this route's candidates, and keep their order the same. The gateway turns the answer back into your candidates and leaves their adapters and weights as you set them. If only one candidate is left, the gateway picks it without asking.

#### When there's no answer

With `abstain_below`, the gateway adds an "I don't know" option. The model picks it when its best candidate has less than that share of the probability. Other decision models refuse the setting, so the route would fall back every time.

| What happened | What the gateway does |
| --- | --- |
| The model abstained, timed out, wasn't ready, or refused the connection. Or control answered with an error such as `400` or `503`, or with something the gateway can't use. | Tries `local_decision_provider_id` if the route has one, then follows `on_decision_error`. |
| The caller's access was refused, revoked, or expired. Or `control_url` is missing, can't be looked up, redirects, or fails its certificate check. Or the cluster's directory entry is out of date. | Stops and answers `401`. It doesn't fall back. |

`local_decision_provider_id` has to name a provider with an `fdc://` or loopback IP address.

`fdc route preview` has no caller to act for, so it can't ask a hosted model. It works when a rule matches or only one candidate is left. `fdc provider test` can't check an `fdc://` provider. Send a real request and run `fdc route explain` with its `request_id` instead.

#### How access is checked

For each decision, the gateway turns the caller's token into a narrower one with the `DecisionScoring` scope. It's good for one decision model on one cluster, for one route, and only until the shortest of `timeout_ms`, `delegation_ttl_seconds`, and the caller's own expiry. It can't run a normal request or reach an outside provider.

The home cluster checks the caller's access before the model runs and again before the answer is released. The decision has its own ID, so the caller's request can still run once afterwards. See [tokens for hosted decisions](/fdc-cli/workloads-and-security/security-and-auth/#tokens-for-hosted-decisions).

## Warm cold specialists in the background

A routed request doesn't wait for an adapter to load. If its first choice isn't ready, it runs on the next candidate that is, or gets a `503` that's safe to retry. Add `[warm]` to `gateway.toml` to have the gateway ask the cluster to load the specialist for later requests:

```toml
[warm]
control_client_config = "/etc/fdc/gateway/operator-client.toml"   # An operator's mTLS client config.
local_cell_id = "018f0000-0000-7000-8000-000000000010"            # The cluster that config connects to.
max_pending_hints = 256
max_queue_bytes = 262144
max_in_flight = 4
max_dedup_entries = 1024
cooldown_seconds = 30                    # Ask for the same adapter at most this often.
rpc_timeout_millis = 5000
```

For several clusters, map each one to its own client config with [`cell_client_configs`](/fdc-cli/reference/configuration/#gateway).

If nothing gets warmed, check the following:

- The candidate lists its `adapter_ids` and isn't marked `ready = true`. The gateway only warms candidates that aren't marked ready.
- The cluster's `models` in `directory.json` includes the candidate's `base_model`.
- The adapter is registered for that base model.
- `warm_hints_dropped` and `warm_hints_failed` in `fdc gateway metrics` aren't climbing. The gateway drops requests when its queue is full rather than slow down routing.

Keep `ready_models` in `directory.json` current too. The gateway prefers names on that list, so a specialist that has loaded but isn't listed loses to one that is. If you can't keep the list current, leave `ready_models` out, and the cluster checks each candidate itself.

## Run several gateways on Kubernetes

The [Kubernetes deployment](/fdc-cli/deployment/kubernetes/#deploy-the-gateway) runs gateway replicas behind one Service. Use `/healthz` to check that the process is up and `/readyz` to check that its directory is loaded and usable.

Every replica loads the same routes and directory from the ConfigMap. It's mounted read-only, so change routes there and restart the replicas. `fdc route create` and the other commands that save changes don't work with this setup.
