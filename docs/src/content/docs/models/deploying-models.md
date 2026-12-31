---
title: Deploying models
description: Declare artifact identity and locators, then deploy and drain a model.
---

A deployment has an immutable model and tokenizer identity, including revision, digest algorithm, digest and byte length. Artifact source locators identify where workers may read those bytes. A mirror needs the same artifact identity.

## Choose a source

| Source | CLI locator | Worker requirement |
| --- | --- | --- |
| Local disk | `./model.gguf` or `local://models/model.gguf` | A configured `models` artifact root. With `./`, the path is relative to the worker root. |
| HTTPS | `https://model-store.example.org/path/model.gguf` | A configured object-store root matching the host portion. The CLI maps remote locators to store root and object key. |
| S3 | `s3://inference-assets/models/model.gguf` | The worker must resolve `inference-assets` to a configured store. |
| Hugging Face | `hf://org/repo/resolve/revision/model.gguf` | The worker must have a matching configured store. Downloading a pinned GGUF into the local root also works. |
| Explicit object store | `store://team-models/model.gguf` | A configured `team-models` object-store root. |

The parser allows HTTPS, `hf`, `s3`, `store`, `local`, and file paths or file URLs that can be represented under a worker root. Plain HTTP is refused for direct CLI URL sources. Custom ports and query strings on remote deployment locators require a configured worker store. Keep credentials in worker configuration, outside the locator.

## Write a flat deployment manifest

The unified CLI consumes flat scalar keys. The packaged `config/deployment.toml` instead uses nested `[model]` and `[tokenizer]` tables for control bootstrap.

Save the following as `model.toml` and replace the example identities, byte lengths and runtime revision with values from your artifact and worker bundle. For a GGUF that also contains the tokenizer, use the same revision, digest and size for both entries.

```toml
deployment_id = "018f0000-0000-7000-8000-000000000005"
public_model_name = "my-model"
runtime_revision = "REPLACE_WITH_WORKER_RUNTIME_REVISION"
model_revision = "REPLACE_WITH_MODEL_REVISION"
model_digest_algorithm = "sha256"
model_digest = "REPLACE_WITH_64_HEX_CHARACTERS"
model_byte_length = 1
tokenizer_revision = "REPLACE_WITH_MODEL_REVISION"
tokenizer_digest_algorithm = "sha256"
tokenizer_digest = "REPLACE_WITH_64_HEX_CHARACTERS"
tokenizer_byte_length = 1
tokenizer_source = "models:model.gguf"
context_length = 4096
concurrency = 1
target_worker_pool = "local"
minimum_groups = 1
desired_groups = 1
```

Supply the model source on the CLI or as `model_source = "models:model.gguf"` in the flat manifest. `--model` and repeated `--mirror` append model locators. The tokenizer locator is separate. Use `--context-length` to override the manifest’s context length when deploying.

```sh
fdc deploy --manifest ./model.toml --model ./model.gguf \
  --mirror local://backup/model.gguf
fdc models
fdc status
```

The deployment is usable after it has an eligible ready group. Diagnose a preparing deployment using worker connectivity, artifact identity and capacity.

## Drain and remove

```sh
fdc undeploy DEPLOYMENT_ID --deadline-millis 30000
```

Undeploy requests `finish-admitted` drain with the given deadline and then deletes the deployment record. Use the deployment ID from `fdc models`.
