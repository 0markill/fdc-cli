---
title: Contexts and profiles
description: Select an active FDC connection and carry client settings between hosts.
---

Treat an FDC context like an active kubectl context. The global `--context` selects a connection for one command. Otherwise FDC reads `~/.fdc/current`, defaulting to `default` when the file is absent. A context stores its operator connection at `~/.fdc/contexts/<name>/client.toml`.

```sh
fdc context list
fdc context use local
fdc context show
fdc --context staging status
fdc context remove staging
```

List shows contexts with a `client.toml`. Use validates the file before switching. Remove deletes that file and refuses removal of the active context.

## Transfer a profile

```sh
fdc --context local profile export > local-profile.toml
fdc --context local profile export --base64 > local-profile.b64
fdc --context laptop profile import --file ./local-profile.toml
```

Without `--file`, import reads the base64-encoded TOML from `FDC_CONFIG_B64`.

```sh
FDC_CONFIG_B64="$(cat local-profile.b64)" fdc --context laptop profile import
```

Import validates the profile against the destination context and refuses an existing `client.toml`. Base64 is a transport encoding. Provision any referenced credentials at the destination first. An export contains the client TOML and its references. Configure the HTTP integration files `api-origin` and `api-token` separately.
