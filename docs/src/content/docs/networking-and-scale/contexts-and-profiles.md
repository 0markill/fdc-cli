---
title: Contexts and profiles
description: Switch between FDC clusters and copy your connection settings to another machine.
---

Use a context to save a connection to an FDC cluster. You can switch between your laptop and a shared cluster or copy a connection to another machine.

## Switch clusters

FDC saves your active context in `~/.fdc/current` and uses `default` if that file is missing. Each context keeps its connection settings in `~/.fdc/contexts/<name>/client.toml`.

List your saved connections, switch to `local`, and confirm the switch. FDC checks the connection file before saving your choice. The last command prints `local`.

```sh
fdc context list
fdc context use local
fdc context show
```

To check a different cluster for one command, use the global `--context` flag. The status report shows the connection, workers, and model readiness.

```sh
fdc --context staging status
```

If you no longer need a saved connection, remove it by name. FDC deletes that context's `client.toml`. Switch away first if it's your active context.

```sh
fdc context remove staging
```

## Transfer a profile

A profile is the connection settings in your `client.toml`. Export those settings as a TOML file and copy the file to the destination machine.

```sh
fdc --context local profile export > local-profile.toml
```

On the destination, import the file into a new context. FDC validates the profile and prints `Profile imported` when it saves it. If that name already has a `client.toml`, choose another name.

```sh
fdc --context laptop profile import --file ./local-profile.toml
```

You can also pass the profile as text. Export it with `--base64`, then pass the encoded text through `FDC_CONFIG_B64` when you import without a file.

```sh
fdc --context local profile export --base64 > local-profile.b64
FDC_CONFIG_B64="$(cat local-profile.b64)" fdc --context laptop profile import
```

:::tip
Base64 is an encoding and provides no encryption. Set up any credentials the profile references on the destination before importing. For HTTP integrations, set up [`api-origin` and `api-token`](/fdc-cli/reference/configuration/#context-and-credentials) there too.
:::
