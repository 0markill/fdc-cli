---
title: Adapter Toolkit
description: Convert, resize, merge, transfer, and test adapters before you serve them with FDC.
---

Use the optional Python Adapter Toolkit to turn an existing adapter or fine-tune into a GGUF you can test with FDC. You can also shrink an adapter, combine several, or adapt one to a new base model.

| What you want to do | How the toolkit helps |
| --- | --- |
| Convert Hugging Face adapters to GGUF | Convert a local PEFT checkpoint for LoRA or aLoRA. The conversion keeps the trigger information for aLoRA and reads the input in chunks. |
| Resize or extract from DoRA, LoHa, or full fine-tunes | Shrink an adapter to fit a byte budget or extract the changes made by a fine-tune. Extraction also supports LoKr, VeRA, and IA³. |
| Merge multiple adapters | Combine compatible adapters into one file. Test the resulting adapter, especially if the merge changes the precision of its weights or approximates the original combination. |
| Move an adapter to a different base model | Try a compatible adapter as-is or test different scales. If the model layers have different dimensions, the toolkit can project the adapter onto the target model and cache work for later transfers. |
| Distill an adapter onto a new model family | Use your own model and adapter as a teacher, then train a candidate for the target model on the teacher's examples. |
| Test and qualify before serving | Check the finished file for compatibility and task quality. Keep a receipt for the exact bytes you evaluated. |

## Run the component commands

Install the toolkit in its own Python environment or use the published optional component. The examples below use the `fdc adapter` wrapper, which looks for the matching script beside the `fdc` executable. If you installed the Python package separately, run the corresponding script from that environment with the same arguments. Running `python3 -m fdc_adapter_tools` lists the subcommands.

Keep the original checkpoint and tokenizer identities, toolkit version, record of how you produced the file, and the output hash together. The converter leaves remote checkpoint code disabled.

### Convert, resize, and merge

Convert a local checkpoint using a JSON file that describes its base model. The command writes `adapter.gguf`.

```sh
fdc adapter convert ./peft-checkpoint --base ./base.json --out ./adapter.gguf
```

Give the tool a byte budget to write a smaller copy. Replace `BYTES` with your target size in bytes.

```sh
fdc adapter modify ./adapter.gguf --out ./smaller.gguf --size-budget-bytes BYTES
```

To combine two compatible adapters, pass their paths and pick a merge method. This example writes a linear combination to `merged.gguf`.

```sh
fdc adapter merge ./first.gguf ./second.gguf --out ./merged.gguf --method linear
```

To extract the weight changes from a PEFT checkpoint instead, run `fdc-adapter-extract` with the source directory, `--base`, and `--out`. To compare a full fine-tuned GGUF against its base model, pass the fine-tuned file and add `--extract`. Use `--base-gguf` to supply the original GGUF explicitly. You can also set `--rank` and `--max-workspace-bytes` for extraction.

### Transfer to another base model

Prepare JSON files for the source and target bases. Also provide a test specification, a trusted evaluator executable, and its trust file. This example tries the alignment path, caches reusable work under `./decompositions`, and writes the candidate to `transferred.gguf`.

```sh
fdc adapter transfer ./adapter.gguf --source-base ./source.json --to ./target.json \
  --out ./transferred.gguf --cache ./decompositions --mode align \
  --eval ./eval.toml --evaluator ./eval-bridge --trust ./trust.json
```

| Console script | Options beyond the example |
| --- | --- |
| `fdc-adapter-convert` | Choose `--target-kind` (`auto`, `lora`, or `alora`). Use `--allow-pickle` only for input you trust. Cap workspace memory with `--max-workspace-bytes`. |
| `fdc-adapter-modify` | Set adapter size with `--rank` or `--size-budget`, an alias for `--size-budget-bytes`. Use `--drop-modules` to omit selected modules or `--dtype` (`F32`, `F16`, or `BF16`) to choose weight precision. Use `--max-workspace-bytes` to cap workspace memory. |
| `fdc-adapter-merge` | Give each input as `PATH[=SCALE]` to adjust its contribution. Choose `linear`, `ties`, `dare`, or `knots-svd`. The tool also accepts `--rank`, `--seed`, `--density`, and `--max-workspace-bytes`. |
| `fdc-adapter-transfer` | Use `--target-base` as an alias for `--to`. Choose mode `auto`, `align`, or `distill`. Set the adapter type or size with `--target-kind` and `--rank`. Tune the projection with `--subspace-rank`, try adapter scales with `--scales`, map source and target layers with `--layer-map`, or cap workspace memory with `--max-workspace-bytes`. |
| `fdc-adapter-evaluate` | Use `--max-workspace-bytes` to cap workspace memory. The result exits with status zero if qualified or one if unqualified. |

### Train a candidate with a teacher model

Run the separate `fdc-adapter-distill` script when you want a model running on your own cluster to generate training examples for a new adapter. The teacher runs through background jobs with deadlines, so your evaluator bridge must also support job submission. The script defaults to producing an aLoRA candidate.

Pass the source adapter, the two base descriptions (`--source-base` and `--target-base`), a directory for checkpoints (`--checkpoint-dir`), and a place to write the candidate (`--out`). Give it the task and starter examples with `--task` and `--seeds`, and set up evaluation with `--eval`, `--evaluator`, and `--trust`.

Choose the built-in fit with `--local-least-squares` or point `--trainer` at an authorized offline trainer. You can also set `--target-kind`, `--rank`, `--seed`, and `--max-workspace-bytes`.

## Evaluate before serving

Test the actual GGUF you plan to serve with the intended base model and examples you kept out of training. The evaluator checks compatibility and task quality and reports whether the candidate qualified.

```sh
fdc adapter evaluate ./transferred.gguf --base ./target.json \
  --eval ./eval.toml --evaluator ./eval-bridge --trust ./trust.json
```

Keep the candidate in `EvaluationOnly` while you test it. This keeps it out of catalogs clients use to choose a model to run. Qualify the exact file and how you intend to serve it before making it available. For serving aLoRA adapters, see [automatic adapter loading and prompt reuse](/fdc-cli/adapters-and-routing/elastic-residency-and-alora/).
