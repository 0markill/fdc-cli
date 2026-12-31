---
title: Discovery and catalogs
description: Browse local GGUF files, catalog matches and deployed models.
---

```sh
fdc discover
fdc discover --root ./models --local-only
fdc discover --for coding --context-length 4096
fdc discover --root ./models inspect my-model.gguf --explain
```

Discovery can report local files as `unverified`, feed matches as `catalog match`, and deployments as `ready` or `preparing`. Use repeatable `--root` with directories containing GGUF files. By default the CLI scans `~/.fdc/models`.

The bundled discovery frontend accepts `--for` and `--context-length` but currently does not use them to rank or filter results. `inspect <id> --explain` filters to one ID and reports that execution tier requires worker inspection. Treat model metadata and live fit separately.

## Manage a feed

```sh
fdc catalog list
fdc catalog add team https://models.example.org/catalog.json
fdc catalog refresh
fdc catalog remove team
```

Feeds use HTTPS and support a JSON array, a top-level `models` or `data` container, or an ID-keyed object. Array entries can be strings or objects with `id` or `modelId`. FDC stores feed definitions in `~/.fdc/feeds.json` and cached responses under `~/.fdc/cache`.

`--refresh` asks discovery to revalidate feeds. `--offline` uses eligible cached feed responses and skips the live network context. `--local-only` scans local directories and skips feeds and network listings. Cache use remains subject to the response’s cache directives.

Use [deployment](/fdc-cli/models/deploying-models/) to turn a candidate into an immutable serving deployment.
