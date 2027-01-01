---
title: Discovery and catalogs
description: Find GGUF files on disk, browse catalog feeds, and see which models your cluster can serve.
---

Use discovery to see which models you already have, which ones your team lists, and which ones are ready to use. It's a quick way to find a model before you deploy it or send your first request.

## Find a model

Run discovery to scan `~/.fdc/models`, check configured feeds, and list deployments on your current connection, if configured.

```sh
fdc discover
```

Each result shows an ID, where it came from, and what FDC knows about it. A local GGUF appears as `unverified`, a feed entry as `catalog match`, and a deployment as `ready` or `preparing`.

To search a particular directory and skip feeds and cluster results, use `--root` and `--local-only`. You can repeat `--root` to scan more directories. If `./models` contains `my-model.gguf`, the search includes the line below.

```sh
fdc discover --root ./models --local-only
```

```text
my-model.gguf · local · unverified
```

Use `inspect` with the ID from the results to see one model. With `--explain`, FDC also tells you that a worker needs to check how it can run the model.

```sh
fdc discover --root ./models inspect my-model.gguf --explain
```

:::note
Discovery queries control's live `ClientDiscovery` service (`GetClientCatalog` and `PreviewModel`), reporting `Resident`, `SSD Streamed`, or `Cannot Fit` along with `--for` workload purpose and `--context-length` overrides.
:::

```sh
fdc discover --for coding --context-length 4096
```

## Manage a feed

A feed is a list of model IDs served as JSON over HTTPS. List your saved feeds, then add your team's catalog with a name and URL. Replace the example URL with your feed. Refresh fetches or revalidates your saved feeds and reports how many it refreshed.

```sh
fdc catalog list
fdc catalog add team https://models.example.org/catalog.json
fdc catalog refresh
```

To stop using that feed, remove it by name. FDC prints `Catalog settings updated`.

```sh
fdc catalog remove team
```

A feed can be a JSON array, a `models` or `data` container, or an object keyed by model ID. Array entries can be ID strings or objects with an `id` or `modelId`. FDC saves feed definitions in `~/.fdc/feeds.json` and caches responses under `~/.fdc/cache`.

Use `--refresh` with discovery to revalidate feeds. Use `--offline` to skip live network lookups and use any cached feed responses their cache rules allow. Use `--local-only` if you only want files on disk.

Once you've picked a model, [deploy it](/fdc-cli/models/deploying-models/) to make it available for requests.
