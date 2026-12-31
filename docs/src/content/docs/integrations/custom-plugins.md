---
title: Custom plugins
description: Write and manage a schema v1 integration manifest.
---

An integration is a declarative `integration.toml`. Start from a shipped manifest and validate its parsed TOML against the [integration-manifest.v1.json schema](https://github.com/0markill/fdc-cli/blob/main/plugins/schema/integration-manifest.v1.json). The CLI applies its own manifest validation when loading it.

## Write the manifest

```toml
schema_version = 1
id = "local-client"
display_name = "Local client"
category = "local-tools"
protocol = "openai_chat"
live_probe_fixture = "local-client-turn.json"
rollback_fields = []

[detection]
mode = "explicit"

[env_injection]
OPENAI_BASE_URL = "loopback_v1"
OPENAI_API_KEY = "session_token"

[config_transform]
kind = "session_only"
```

- Choose a unique slug of up to 32 characters for `id` and a category slug that users can filter with `--category`.
- Choose `openai_responses`, `openai_chat`, `anthropic_messages`, or `mcp_stdio`. Detection is declarative and passive.
- Use only schema-approved environment keys and corresponding value sources. Use a built-in config transform. For persistent transforms, use the exact managed field list expected by the transform.
- Declare a fixture basename or `mcp-initialize`. The current HTTP doctor builds its probe from the protocol. A fixture name does not add executable probe code.

## Install and test

```sh
fdc --plugin-dir ./candidate-plugins integrations inspect local-client
fdc integrations install ./candidate-plugins/local-client/integration.toml
fdc integrations list --category local-tools
fdc run --integration local-client -- ./my-client
fdc integrations update ./candidate-plugins/local-client/integration.toml
fdc integrations remove local-client
```

`install` accepts a file or a directory containing `integration.toml` and refuses an existing plugin ID. `update` replaces a user-installed manifest for the same ID. Roll back any managed config before removing the user manifest. Removal deletes the manifest in `~/.fdc/plugins/<id>/` and leaves client settings to the rollback command.
