# Frozen development folds

Root JSONs are exact copies of canonical [G6_ExtraTrees](G6_ExtraTrees/) definitions. Each contains durable row_id values, not transient DataFrame indices.

- folds_temporal.json: five complete-calendar folds with one-day gap.
- folds_spatial.json: five physical-station groups.
- folds_standard.json: five shuffled diagnostic folds, seed 42.
- folds_spatial_grid.json: additional grid definitions; no performance claims.
- fold_manifest.json: archive, development and fold SHA-256 hashes.
- fold_overview.csv: dates and sample counts.

Regenerate with `python -m scripts.run_eda`. Training rejects altered data/fold files before fitting. Future dates from 2025 onward are excluded. Spatial predictions assume past observations at held-out sites.
