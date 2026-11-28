# GitHub Actions workflows

| Workflow              | Role                                                                            |
| --------------------- | ------------------------------------------------------------------------------- |
| `00-install-deps.yml` | Prime the uv dependency cache.                                                  |
| `01-ci.yml`           | Run the quality, security and test gates.                                       |
| `02-tag-sync.yml`     | On each push to `main`: run CI, then tag the version and call publish and docs. |
| `03-publish.yml`      | Build the package and publish a new version to PyPI.                            |
| `04-docs.yml`         | Validate docs on pull requests; deploy versioned docs after publishing.         |

## Release switch

Tagging, publishing and docs are **off** until the repository variable
`RELEASE_ENABLED` is set to `true`. While it is unset, a push to `main` runs
CI only, and pull requests run CI without the docs build.

```bash
gh variable set RELEASE_ENABLED --body true   # turn releases on
gh variable delete RELEASE_ENABLED            # turn them off again
```

Before turning it on:

- Register a PyPI Trusted Publisher for `the-trading-framework`, workflow
  `03-publish.yml`, environment `pypi` (as a pending publisher for the first
  upload).
- Set GitHub Pages to **Deploy from a branch**, `gh-pages`, `/ (root)`.
- `02-tag-sync` creates a lightweight `v<version>` tag when the version in
  `pyproject.toml` has no tag yet, and moves the `v<major>-latest` alias.

## Local checks

```bash
uv sync
uv run poe check
uv run poe security
uv run poe docs-build
```
