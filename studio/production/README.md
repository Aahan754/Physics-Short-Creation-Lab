Canonical production package foundation.

The target architecture is documented in docs/PRODUCTION_ARCHITECTURE.md.

Validate a package with:

    python -m studio.production.contract path/to/episode.json
    python -m pytest -q tests/test_production_contract.py

The contract checks structure and traceability. It does not prove science, story quality, or visual quality. Human approval remains mandatory.
