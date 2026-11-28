# The Trading Framework

Quantitative research framework, first implemented on XAU/USD.

The project is built phase by phase and stays below 1.0 until the first
complete version. Each phase is tagged `v0.N.0`.

## Requirements

- Python 3.13 or later
- [uv](https://docs.astral.sh/uv/)

## Setup

```sh
uv sync
uv run pre-commit install
```

## Quality gate

```sh
uv run poe check     # format, lint, type checking, tests with coverage gate
uv run poe security  # audit dependencies for known vulnerabilities
```

The same gates run on GitHub Actions, see [.github/workflows](.github/workflows/README.md).

## License

Licensed under the [Apache License 2.0](LICENSE).
