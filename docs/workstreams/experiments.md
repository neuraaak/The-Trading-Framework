# Experiment tracking

Previous in the foundations · [Performance metrics](metrics.md)

Every archived experiment now replays from the repository and the collected data alone ([reproducibility](../product/validation.md#reproducibility)). Until this workstream, the scripts of the workstreams stayed on one machine, so a fresh clone could not reproduce any archive.

## Declaration

The scripts live in `experiments/`, next to `experiments.toml`, which declares each archived experiment:

| Key          | Content                                                                                    |
| ------------ | ------------------------------------------------------------------------------------------ |
| `archive`    | Result file in `docs/workstreams/`                                                         |
| `script`     | Script of `experiments/` that writes it                                                    |
| `arguments`  | Its arguments; `{data}` stands for the collected data, `{archives}` for the archive folder |
| `sources`    | Sources of `sources.toml` the script reads                                                 |
| `workstream` | Page that reports the experiment                                                           |

The experiments are declared in file order. An experiment may read the archive of an earlier one: the walk-forward checks its 2025 fold against the 2025 validation.

## Manifest

`uv run poe experiments` replays every experiment, or only those named after it. It rewrites each archive and writes its manifest into `experiments/manifests/`. The manifest holds what §19 requires:

| §19 item                                                           | In the manifest                                                                                                 |
| ------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------- |
| Strategy version, parameters, periods, simulation conditions, fees | SHA-256 of the script, which fixes all of them, and its arguments                                               |
| Datasets                                                           | File and SHA-256 of each source read                                                                            |
| Random seed                                                        | Empty: every experiment is deterministic                                                                        |
| Results                                                            | Path and SHA-256 of the archive                                                                                 |
| Framework and dependency versions                                  | Under `recorded_with`: framework version, Python version and SHA-256 of `uv.lock` when the manifest was written |

The scripts set the strategy, its parameters and the costs in code. Their fingerprint pins them without a second description that could drift from the code.

## Checks

Two tests run per experiment:

- **The manifest is current.** The script, the arguments, the data and the archive must match the recorded manifest. This test needs no data, so it also runs on CI. Editing a script or an archive without replaying the experiment makes it fail. The `recorded_with` context is not compared: it changes with each release and each machine.
- **The replay is identical.** The script output must equal the archive, byte for byte. This test is skipped when a source is missing from `.tmp/dukascopy/`.

Running the seven experiments again rewrote the seven archives without changing a byte.

From a fresh clone:

```shell
uv sync
uv run poe data
uv run pytest -m integration
```

The data stay out of the repository: their redistribution terms are still unchecked. [Data](foundations.md#data)

The [mean reversion](mean-reversion.md) workstream applies this tracking to its walk-forward campaign.
