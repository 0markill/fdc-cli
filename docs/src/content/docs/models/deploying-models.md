---
title: Deploying models
description: Tell FDC where to find a model file, then deploy it and check when it's ready.
---

Deploy a model to make it available for requests. You tell FDC which exact files to serve and where your workers can find them.

A deployment keeps the model and tokenizer identities fixed. Each identity records the revision, file size in bytes, and the hash algorithm and hash. If you give workers more than one place to fetch a file, each copy must contain the same bytes.

## Choose a source

A source tells workers where to read the model file. For a local file, put it under an artifact root. That's a named directory in the worker config. For remote files, configure a named store the workers can reach.

| Where your file lives | What you pass to FDC | What workers need |
| --- | --- | --- |
| Local disk | `./model.gguf` or `local://models/model.gguf` | A configured `models` artifact root. Paths starting with `./` are relative to that root. |
| HTTPS | `https://model-store.example.org/path/model.gguf` | An object store named `model-store.example.org`. FDC uses the rest of the path as the object key. |
| S3 | `s3://inference-assets/models/model.gguf` | A configured store named `inference-assets`. |
| Hugging Face | `hf://org/repo/resolve/revision/model.gguf` | A configured store matching the URL host. You can also download the GGUF at a fixed revision and put it in your local root. |
| Named object store | `store://team-models/model.gguf` | A configured store named `team-models`. |

You can also use a file path or file URL that resolves under a worker root. Direct CLI URLs use HTTPS for web sources. If a remote endpoint needs a custom port or query string, configure that endpoint as a worker store and refer to it by name. Keep credentials in the worker config.

## Write a flat deployment manifest

The manifest is the TOML file you pass to the deploy command. Put each setting at the top level. If you're setting up a deployment that control starts automatically, use the packaged `config/deployment.toml` template and its nested `[model]` and `[tokenizer]` tables.

Save this example as `model.toml`. Use your own deployment ID and replace the revision, digest, and byte length values with those of your files and worker runtime. If the GGUF also contains the tokenizer, use the same model revision, digest, and file size for both.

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

You can set the model's location in the manifest with `model_source = "models:model.gguf"` or pass it as `--model`. When you use `--model`, add a backup location with `--mirror` and repeat the flag for more copies. The tokenizer has a separate source. To set a different context length for this deployment, pass `--context-length` to override the value in the file.

## Deploy and check readiness

This example uses a copy in the `models` root and a mirror in the `backup` root. Leave out the mirror if you only have one copy. After deploying, list the models and check how many worker groups can serve yours.

```sh
fdc deploy --manifest ./model.toml --model ./model.gguf \
  --mirror local://backup/model.gguf
fdc models
fdc status
```

You can send requests to `my-model` once a worker group is ready. If the deployment stays in preparation, check that your workers are connected, can read and verify the files, and have enough capacity.

## Drain and remove

Use the deployment ID from `fdc models` to take the model out of service. FDC stops taking new requests for it and gives requests it already accepted time to finish. It removes the deployment record after the drain succeeds. This example gives the drain 30 seconds.

```sh
fdc undeploy DEPLOYMENT_ID --deadline-millis 30000
```
