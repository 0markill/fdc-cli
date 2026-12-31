---
title: Adapter Toolkit
description: Understand the T0–T5 offline tools and the EvaluationOnly promotion gate.
---

Install the optional Python toolkit in an isolated environment or use its published component. Keep original checkpoint and tokenizer identities, tool version, provenance manifest and output digest together. The toolkit’s conversion path disables remote checkpoint code.

| Track | Operation and evidence |
| --- | --- |
| T0 | Capture canonical provenance and qualification metadata. Re-read the serialized candidate and produce an `AdapterQualificationReceipt` for the exact bytes. `EvaluationOnly` candidates stay out of client serving catalogs. |
| T1 | Convert PEFT LoRA and aLoRA to GGUF using streaming conversion. Preserve the aLoRA invocation metadata and FDC’s `-1` mask convention where applicable. |
| T2 | Extract supported weight deltas from DoRA, LoHa, LoKr, VeRA, IA³ or full fine-tuning with bounded tiling. Rebudget ranks with a target byte budget. |
| T3 | Merge compatible adapters using the applicable merge implementation. Exact factor concatenation and approximate methods require different numerical validation. |
| T4 | Transfer between base models. Start with a compatible drop-in or held-out scale sweep, then use Cross-LoRA projection and SVD for incompatible dimensions. Cache reusable base decompositions where appropriate. |
| T5 | Use private self-hosted teacher inference through durable jobs, then train in an isolated process. The documented Trans-LoRA path defaults to an aLoRA candidate. Qualify the serialized output before promotion. |

## Run the component commands

The installed Python package provides runnable console scripts. Use the corresponding `fdc adapter` verb when the named script is beside the `fdc` executable. Otherwise invoke the console script directly from the Python environment. The umbrella `python3 -m fdc_adapter_tools` entry point currently lists subcommands only.

```sh
fdc adapter convert ./peft-checkpoint --base ./base.json --out ./adapter.gguf
fdc adapter modify ./adapter.gguf --out ./smaller.gguf --size-budget-bytes BYTES
fdc adapter merge ./first.gguf ./second.gguf --out ./merged.gguf --method linear
fdc adapter transfer ./adapter.gguf --source-base ./source.json --to ./target.json \
  --out ./transferred.gguf --cache ./decompositions --mode align \
  --eval ./eval.toml --evaluator ./eval-bridge --trust ./trust.json
fdc adapter evaluate ./transferred.gguf --base ./target.json \
  --eval ./eval.toml --evaluator ./eval-bridge --trust ./trust.json
```

| Console script | Options beyond the example |
| --- | --- |
| `fdc-adapter-convert` | `--target-kind auto\|lora\|alora`, `--allow-pickle` for explicitly trusted input, `--max-workspace-bytes`. |
| `fdc-adapter-modify` | `--rank`, `--size-budget` (alias for `--size-budget-bytes`), `--drop-modules`, `--dtype F32\|F16\|BF16`, `--max-workspace-bytes`. |
| `fdc-adapter-merge` | Inputs are `PATH[=SCALE]`. Methods are `linear`, `ties`, `dare`, `knots-svd`. Options include `--rank`, `--seed`, `--density`, `--max-workspace-bytes`. |
| `fdc-adapter-transfer` | `--target-base` aliases `--to`. Modes are `auto`, `align`, `distill`. Options include `--target-kind`, `--rank`, `--subspace-rank`, `--scales`, `--layer-map` and `--max-workspace-bytes`. |
| `fdc-adapter-evaluate` | `--max-workspace-bytes`. Exit status is zero for a qualified result and one for an unqualified result. |

Use `fdc-adapter-extract` with `--base` and `--out` for PEFT deltas, and add `--extract` when comparing full fine-tuned GGUF files. It also accepts `--base-gguf`, `--rank` and `--max-workspace-bytes`.

For T5, run the separately installed `fdc-adapter-distill` console script. It requires a source adapter, `--source-base`, `--target-base`, `--checkpoint-dir`, `--out`, `--task` and `--seeds`, plus `--eval`, `--evaluator` and `--trust`. Choose `--local-least-squares` or an authorized isolated `--trainer`. Optional controls include `--target-kind`, `--rank`, `--seed` and `--max-workspace-bytes`. The trusted evaluation bridge must also implement job submission for the teacher workflow.

## Evaluate before serving

Keep the candidate in `EvaluationOnly` while testing compatibility, numerical behavior and held-out task quality. Use the qualification gate for the exact serialized artifact and intended serving scope. Automated synthetic conversion and transfer coverage leaves full-scale SVD timing, cross-family quality and multi-epoch real-model distillation open. For online prefix reuse, see [T6](/fdc-cli/adapters-and-routing/elastic-residency-and-alora/#t6-effective-prefix-reuse).
