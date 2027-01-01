---
title: Discovery and catalogs
description: Find GGUF files on disk, browse catalog feeds, and see which models your cluster can serve.
---

`fdc discover` lists models from three places: files on your disk, your catalog feeds, and the cluster in your active context.

## Find a model

```sh
fdc discover
```

Each line shows a name, where it came from, and what FDC knows about it:

| Source | What you see | What it tells you |
| --- | --- | --- |
| `local` | `unverified` | A GGUF file is in `~/.fdc/models`. No worker has checked it. |
| A feed's name | `catalog match` | The feed lists this model ID. |
| `network` | `tier`, `readiness`, and details | The model is deployed on your cluster. |

For a deployed model, `readiness: ready` means it's taking requests. `tier: RESIDENT` means the model file fits in one worker's free memory. `tier: unknown` means it doesn't, or that no worker has reported its memory yet. The model can still run split across workers, or [from disk with SSD streaming on](/fdc-cli/models/execution-and-tuning/#run-a-model-bigger-than-memory), so go by `readiness`.

### Search a folder

Use `--root` to scan a different folder, and repeat it to scan several. FDC looks at the files directly inside each one. Add `--local-only` to leave out feeds and the cluster.

```sh
fdc discover --root ./models --local-only
```

```text
my-model.gguf · local · unverified
```

### Look at one model

Pass a name from the results to `inspect`:

```sh
fdc discover inspect my-model
```

### Check a context length

```sh
fdc discover --context-length 32768
```

If a deployment's configured limit is lower than the length you ask for, its line says so. A higher limit takes a new deployment with a larger `context_length`.

`--for coding` records the kind of work you have in mind. FDC doesn't rank or filter by it yet, so compare candidates with your own prompts.

## Manage a feed

A feed is a list of model IDs served as JSON over HTTPS. Add your team's feed with a name and its URL:

```sh
fdc catalog add team https://models.example.org/catalog.json
fdc catalog list
fdc catalog refresh
```

Refresh checks every saved feed for changes and prints how many it refreshed. To drop a feed, remove it by name:

```sh
fdc catalog remove team
```

FDC reads feeds without credentials, so the URL has to be reachable without a login. It accepts a JSON array, an object with a `models` or `data` list, or an object keyed by model ID. Array entries are ID strings or objects with an `id` or `modelId`.

FDC saves feed definitions in `~/.fdc/feeds.json` and caches responses in `~/.fdc/cache`. These flags decide what a search contacts:

| Flag | Feeds | Cluster |
| --- | --- | --- |
| None | Uses the cached copy until it expires, then downloads | Yes |
| `--refresh` | Checks every feed for changes | Yes |
| `--offline` | Cached copies only, where the feed's cache headers allow it | No |
| `--local-only` | No | No |

Once you've picked a model, [deploy it](/fdc-cli/models/deploying-models/).
