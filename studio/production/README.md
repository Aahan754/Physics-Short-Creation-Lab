Canonical production package foundation.

The target architecture is documented in docs/PRODUCTION_ARCHITECTURE.md.

Validate a package with:

    python -m studio.production.contract path/to/episode.json
    python -m pytest -q tests/test_production_contract.py

The contract checks structure and traceability. It does not prove science, story quality, or visual quality. Human approval remains mandatory.


The contract also checks source/claim provenance, beat-to-claim links, versioned asset references, story arc requirements, and exact contiguous frame coverage against the episode runtime. These checks run before expensive rendering.

## Shot-level render planning

Build a deterministic, non-rendering manifest from the canonical episode:

    python -m studio.production.render_plan studio/production/examples/bouncing_ball.episode.json --profile preview --output output/render-plan.json

Profiles:
- `preview`: 540x960, 8 samples, 50% render scale.
- `final`: 1080x1920, 32 samples, full render scale.

The manifest includes an episode content fingerprint, a manifest fingerprint, one task per shot, explicit half-open frame ranges, output naming, resolved versioned asset references, and mandatory human review gates. Re-running unchanged inputs produces the same plan. The file is written atomically so an interrupted write cannot leave a truncated manifest. The manifest validator checks the content hash, shot ordering and complete frame coverage, rejects path traversal and malformed asset references, and confirms publishing is still unauthorized. Regression tests exercise tampering and unsafe paths.

**Important:** this is a planning artifact, not a renderer. The current Blender prototype does not yet consume this manifest; connecting it is a separate migration milestone. A planned manifest is never proof of rendered frames, visual quality, or release approval.
