---
title: Deploying models
description: Tell FDC where to find a model file, then deploy it and check when it's ready.
---

Deploy a model to make it available for requests. You tell FDC which exact files to serve and where your workers can find them.

A deployment keeps the model and tokenizer identities fixed. Each identity records the revision, file size in bytes, and the hash algorithm and hash. If you give workers more than one place to fetch a file, each copy must contain the same bytes.

## Choose a source

A source tells workers where to read the model file. For a local file, put it under a file root. That's a named directory in the worker config. For remote files, configure a named store the workers can reach.

| Where your file lives | What you pass to FDC | What workers need |
| --- | --- | --- |
| Local disk | `./model.gguf` or `local://models/model.gguf` | A configured `models` file root. Paths starting with `./` are relative to that root. |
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

## Serve a decision model

A decision model, also called a System One model, answers fixed questions about some text instead of writing a reply. It picks an option, gives a score, or says how likely something is, and returns a probability for each answer. Use one to sort tickets, check a rule, or [pick a specialist for a request](/fdc-cli/networking-and-scale/federation-and-gateway/#host-the-decision-model-on-your-own-cluster).

Deploy it like any other model. FDC recognizes it from the GGUF file. The whole model has to fit on one worker. These families work, with text only: OpenJev, Lev, Kev, Granite Switch, Nimble, Laya, pplx-decider, vllm-decision2, vllm-d3, LFM2-D1, LFM3-D1, H2O Lightning, Clef, and Nemotron Decision. MiniCPM OCR Jev isn't supported, because it needs images.

Send the text to judge as `state` and your questions to `POST /v1/systemone`:

```sh
curl -sS --cacert ./control-ca.pem \
  -H "Authorization: Bearer $FDC_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "small-decider",
    "state": {
      "ticket": "I was charged twice for my order last week and nobody has replied.",
      "plan": "pro"
    },
    "questions": {
      "refund": {
        "type": "noul",
        "instructions": "Is the customer asking for money back?"
      },
      "team": {
        "type": "choice",
        "criteria": {
          "billing": "Charges, refunds, and invoices",
          "technical": "Bugs and outages"
        }
      },
      "urgency": {
        "type": "score",
        "criteria": ["can wait", "this week", "today", "right now"]
      }
    }
  }' \
  https://control.example.org:8443/v1/systemone
```

The answers come back together, in the order you asked. The numbers here are only examples:

```json
{
  "model": "small-decider",
  "answers": {
    "refund": { "type": "noul", "noul": 0.75 },
    "team": {
      "type": "choice",
      "choice": "billing",
      "abstained": false,
      "confidence": 0.5,
      "probabilities": { "billing": 0.75, "technical": 0.25 }
    },
    "urgency": {
      "type": "score",
      "score": 2.0,
      "legend": { "0": "can wait", "1": "this week", "2": "today", "3": "right now" },
      "confidence": 0.5,
      "probabilities": { "0": 0.0, "1": 0.25, "2": 0.5, "3": 0.25 }
    }
  },
  "usage": { "input_tokens": 120, "output_tokens": 0 }
}
```

`state` can be a string or any JSON value. Each question has a `type`, optional `instructions`, and the fields for that type:

| `type` | What you send | What you get |
| --- | --- | --- |
| `choice` | `criteria`: an object of at least two options. Each value describes the option, or is `null`. | `choice`, and a probability for each option |
| `score` | `criteria`: a list of at least two levels, lowest first | `score`, a position on the list counted from 0. It can fall between two levels. |
| `noul` | Optional `criteria`: an object that describes `true` and `false` | `noul`, the probability that the answer is true |
| `number` (LFM3 only) | `range`: `[low, high]`. Optional `step` and `unit`. | `number`, and `interval`, its 10th and 90th percentiles |

Three more fields only work with LFM3 models. Any other model answers `400` if you send one:

- `score_readout` sets how a `score` is read from its probabilities: `mean`, `median`, or `argmax`. LFM3 models use `median` if you leave it out. Other models always use the mean.
- `abstain_below` lets a `choice` say it doesn't know. Add an option described as `"I don't know"` and set a share above 0, up to 1. If the best of the other options has less than that share of their combined probability, the model picks the "I don't know" option and `abstained` is `true`.
- `set_size` limits how many questions the model reads in one pass.

Images, audio, video, file fields, `multiple: true`, and fields FDC doesn't know get `400`. When the model isn't ready or the cluster is busy, you get `503` with `Retry-After`.

## Turn text into speech

Deploy a text-to-speech model to read replies, alerts, or documents aloud on your own machines. These models come as two GGUF files: the language model, and a projector that holds the vocoder, which turns the model's output into sound. Describe the projector with the same [five `mmproj_` lines used for transcription](/fdc-cli/getting-started/use-cases/#transcribe-voice-notes).

Once it's ready, send the text as `input`:

```sh
curl -sS --cacert ./control-ca.pem \
  -H "Authorization: Bearer $FDC_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model": "my-voice", "input": "Your order has shipped."}' \
  -o speech.wav \
  https://control.example.org:8443/v1/audio/speech
```

You get a WAV file. These fields are optional:

| Field | What it does |
| --- | --- |
| `voice` | Picks one of the model's voices. `GET /v1/models` lists them under `speech`, along with its languages. |
| `response_format` | `wav` (default) or `pcm` for raw 16-bit samples |
| `stream` | Set it to `true` to get audio while the model is still generating |
| `speed` | Speaks faster or slower |
| `speaker_ref` | A recording of the voice to copy, sent as a multipart file. Use it only with the speaker's permission. |

Each model supports different fields, and FDC answers `400` if you send one the model can't use. A model that doesn't produce speech answers `501`. When there's no free capacity, you get `503` with `Retry-After`.

FDC recognizes these families: Qwen3 TTS, Pocket TTS, Soprano, LFM3 Audio, Chatterbox, Drama3, Zonos3, YuE2, MiniMax Music 3, Fish S2, Kokoro, TinyVoca, VoxCPM2, and Reverb.

If one worker can't hold both files, FDC can run the whole language model on one worker and the vocoder on another. This is on by default. To keep both on one worker, set [`speech_split_enabled = false`](/fdc-cli/reference/configuration/#control) in `control.toml`. Speech requests never go to an external provider.

`/audio/speech` works the same way. `/tts` also accepts `prompt` instead of `input`, and its `pcm` format is 32-bit float.

## Drain and remove

Use the deployment ID from `fdc models` to take the model out of service. FDC stops taking new requests for it and gives requests it already accepted time to finish. It removes the deployment record after the drain succeeds. This example gives the drain 30 seconds.

```sh
fdc undeploy DEPLOYMENT_ID --deadline-millis 30000
```
