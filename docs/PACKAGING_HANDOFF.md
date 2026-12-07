# Packaging

The Python package is the base distribution. Install `.[api]` for the HTTP adapter. The CLI and local API require no model credentials.

## Optional container build

For a CLI image, install the package on Python 3.12 or newer and use `python -m carl` as the entry point. Pin the build to a Git commit.

- Smoke-test the image by piping `evaluation/demo_request.json` into the entry point with `-` as its argument. Expect `CORRECTED`, `final_response` equal to `8.47`, and `llm_calls` equal to `0`.
- Run `python -m evaluation.replay evaluation/simulation_holdout_v1.jsonl --check-readiness` from the repository checkout for the 32-case check. The runner and fixtures are repository test assets.
- The standalone simulator requires no service credentials. Verify that it also works with container networking disabled.
