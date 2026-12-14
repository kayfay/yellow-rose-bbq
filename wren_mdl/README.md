# Yellow Rose BBQ — WrenAI Semantic Layer (`wren_mdl/`)

Version-controlled semantic definitions for `openjarvis/graph/nodes/wren_sql.py`.

## Models
- [manifest.yaml](manifest.yaml): Data sources (`mode=ro`), `America/New_York` timezone, and approved join graph.
- [models/sales.yaml](models/sales.yaml): Daily net sales & order volume (`orders` + `payments`).
- [models/cogs_floor_v3.yaml](models/cogs_floor_v3.yaml): 4-bucket COGS & Floor v3 portion/prep baselines.
- [models/yields.yaml](models/yields.yaml): Brisket, pork butt, turkey, ribs, and sausage trim/cook yields.
- [models/menu_mix.yaml](models/menu_mix.yaml): Category, item-level mix, and modifier breakdown.

## Safety Rules
- Always connect to POS SQLite databases with `file:<path>?mode=ro` (`uri=True`).
- Never invent joins outside `manifest.yaml` `approved_relationships`.
- Never embed raw wholesale vendor prices or secrets.
