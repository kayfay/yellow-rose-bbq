"""
Yellow Rose BBQ - physical kitchen unit conversions (Floor Investigation v3 SSoT, effective 2026-12-10).

Maps weights to the things the line actually handles: whole briskets, pork butts, racks, links.
Floor v3 anchors: Brisket 16.4 lb raw (30% trim -> sausage, 40% post-trim yield), Pork Butt 5.0 lb raw (60% yield),
Spare Ribs 5.0 lb rack (10-12 clean bones, default 11), Turkey 4.5 lb raw (77.8% yield, 18 lb case),
Dino Ribs 1.0 lb chuck plate (12/case), House Sausage ~60 lb stuffed batch (1-3 blowouts, 85% smoke yield).
`lbs_per_unit` is COOKED lbs per unit (= raw_lbs_per_unit x cook_yield).

modules/shared/core_utils.js mirrors these numbers in KITCHEN_UNIT_SPECS;
clover_api/tests/test_calculations.py fails if the two drift apart.
"""

UNIT_CONVERSIONS = {
    "brisket": {
        "unit_name": "Whole Brisket",
        "unit_name_plural": "Briskets",
        "raw_lbs_per_unit": 16.4,
        "units_per_case": 5,
        "cook_yield": 0.40,  # Floor v3: 30% trim loss (saved to sausage), 40% post-trim yield (6-7 lb cooked)
        "trim_to_sausage_credit_pct": 0.30,
        "owner_reported_cooked_lbs_per_unit": 6.5,
        "clover_retail_per_lb": 30.00,
        "source": "Floor Investigation v3 SSoT (30% trim -> sausage, 40% post-trim yield, 6-7 lb cooked)",
    },
    "pork_butt": {
        "unit_name": "Pork Butt",
        "unit_name_plural": "Pork Butts",
        "raw_lbs_per_unit": 5.0,
        "units_per_case": 4,
        "cook_yield": 0.60,  # Floor v3: 5 lb raw -> ~3 lb usable (~30% loss)
        "owner_reported_cooked_lbs_per_unit": 3.0,
        "clover_retail_per_lb": 20.00,
        "source": "Floor Investigation v3 SSoT (5 lb raw -> ~3 lb usable)",
    },
    "ribs": {
        "unit_name": "Rack of Ribs",
        "unit_name_plural": "Racks of Ribs",
        "raw_lbs_per_unit": 5.0,
        "units_per_case": 6,
        "cook_yield": 0.60,  # Floor v3: 5 lb slab, 10-12 clean bones
        "bones_per_slab": 11,
        "source": "Floor Investigation v3 SSoT (5 lb slab, 10-12 clean bones)",
    },
    "sausage": {
        "unit_name": "Link",
        "unit_name_plural": "Links",
        "raw_lbs_per_unit": 1.0 / 3.0,  # 3 links per lb
        "units_per_case": None,
        "cook_yield": 0.85,
        "batch_stuffed_lbs": 60.0,
        "blowout_links_range": [1, 3],
        "source": "Floor Investigation v3 SSoT (~60 lb stuffed batch, 1-3 casing blowouts, 3 links/lb)",
    },
    "dino_ribs": {
        "unit_name": "Beef Dino Rib",
        "unit_name_plural": "Beef Dino Ribs",
        "raw_lbs_per_unit": 1.0,  # Floor v3: 1 large bone chuck plate (~1 lb total plate wt); no short ribs sold
        "units_per_case": 12,
        "cook_yield": 0.70,
        "source": "Floor Investigation v3 SSoT (1 large bone chuck plate ~1 lb; no short ribs sold)",
    },
    "turkey": {
        "unit_name": "Smoked Turkey Breast",
        "unit_name_plural": "Smoked Turkey Breasts",
        "raw_lbs_per_unit": 4.5,
        "units_per_case": 4,
        "lbs_per_case": 18.0,
        "cook_yield": 0.778,  # Floor v3: 4.5 lb raw -> 3.5 lb cooked (77.8% net yield)
        "owner_reported_cooked_lbs_per_unit": 3.5,
        "clover_retail_per_lb": 21.00,
        "source": "Floor Investigation v3 SSoT (4.5 lb raw -> 3.5 lb cooked, 77.8% net yield)",
    },
}

for _spec in UNIT_CONVERSIONS.values():
    _spec["lbs_per_unit"] = round(_spec["raw_lbs_per_unit"] * _spec["cook_yield"], 2)
    if "lbs_per_case" not in _spec:
        _spec["lbs_per_case"] = (
            round(_spec["raw_lbs_per_unit"] * _spec["units_per_case"], 1) if _spec["units_per_case"] else None
        )


PROTEIN_KEY_ALIASES = {
    "pork": "pork_butt",
    "pork_ribs": "ribs",
}


def resolve_protein_key(meat_key: str) -> str:
    """Resolve JS/Python protein key aliases (pork -> pork_butt, pork_ribs -> ribs)."""
    return PROTEIN_KEY_ALIASES.get(meat_key, meat_key)


def units_for_raw_lbs(meat_key, raw_lbs):
    """Whole pieces needed for a raw-lb target, rounded up (you can't cook 0.4 of a brisket)."""
    import math
    canonical = resolve_protein_key(meat_key)
    return int(math.ceil(float(raw_lbs) / UNIT_CONVERSIONS[canonical]["raw_lbs_per_unit"]))


if __name__ == "__main__":
    import re
    import sys
    from pathlib import Path

    if "--check-parity" in sys.argv:
        js_path = Path(__file__).resolve().parent.parent.parent / "modules" / "shared" / "core_utils.js"
        js = js_path.read_text(encoding="utf-8")
        for js_key, py_key, field, py_field in (
            ("brisket", "brisket", "lbsPerCut", "raw_lbs_per_unit"),
            ("pork", "pork_butt", "lbsPerCut", "raw_lbs_per_unit"),
            ("pork_ribs", "ribs", "lbsPerRack", "raw_lbs_per_unit"),
            ("turkey", "turkey", "lbsPerCut", "raw_lbs_per_unit"),
            ("dino_ribs", "dino_ribs", "lbsPerRib", "raw_lbs_per_unit"),
        ):
            start = js.index(f"    {js_key}: {{")
            block = js[start:js.index("\n    }", start)]
            val = float(re.search(rf"{field}:\s*([0-9.]+)", block).group(1))
            expected = float(UNIT_CONVERSIONS[py_key][py_field])
            assert abs(val - expected) < 1e-6, f"Parity mismatch for {js_key}.{field}: {val} != {expected}"
        print("[PASS] Python UNIT_CONVERSIONS <-> JS KITCHEN_UNIT_SPECS parity verified.")
