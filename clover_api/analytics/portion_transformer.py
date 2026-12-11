import polars as pl
from typing import Dict, Any

# Ensure path is available for imports
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent.parent))
from clover_api.menu_map import classify_item
from clover_api.analytics.unit_conversions import UNIT_CONVERSIONS

# PHASE 2: PORTION-TO-WEIGHT TRANSLATION LAYER (PORTION_MAP)
# We will translate all menu items into raw meat cooked-weight equivalents.
# Note: For procurement, these equivalents are scaled by Floor v3 yields
# (e.g. 40% post-trim cooked yield on brisket, 60% on pork butt, 77.8% on turkey) and converted into raw whole units.

# Parallel Owner-Target vs Floor v3 Actual portion reference (cooked lbs)
OWNER_TARGET_PORTIONS_LBS: Dict[str, Dict[str, float]] = {
    "pulled_pork_sandwich": {"owner_target_lbs": 0.4375, "floor_v3_actual_lbs": 0.484},  # 7.0 oz vs 7.75 oz
    "one_meat_plate": {"owner_target_lbs": 0.375, "floor_v3_actual_lbs": 0.45},          # 6.0 oz vs 7.2 oz
}

PORTION_MAP = {
    "2 meat plate": {
        "brisket_lbs": 0.5,
        "pork_ribs_racks": 0.17  # approx 2 ribs out of 12
    },
    "bbq plate": {
        "brisket_lbs": 0.5
    },
    "pitmaster platter &3 sm sides": {
        "brisket_lbs": 0.5,
        "pulled_pork_lbs": 0.5,
        "pork_ribs_racks": 0.25, # approx 3 ribs
        "sausage_links": 1.0
    },
    "hill country trinity w/3sides": {
        "brisket_lbs": 0.5,
        "pork_ribs_racks": 0.25,
        "sausage_links": 1.0
    },
    "bevo platter": {
        "brisket_lbs": 1.0,
        "sausage_links": 2.0,
        "pork_ribs_racks": 0.5
    },
    "3 meat plate": {
        "brisket_lbs": 0.344,   # Floor v3: 5.5 oz
        "pulled_pork_lbs": 0.344,
        "sausage_links": 1.0
    },
    "family pack": {
        "brisket_lbs": 1.0,
        "pulled_pork_lbs": 1.0,
        "sausage_links": 2.0,
        "pork_ribs_racks": 0.5
    },
    "sampler": {
        "brisket_lbs": 0.5,
        "pulled_pork_lbs": 0.5,
        "sausage_links": 1.0,
        "pork_ribs_racks": 0.25
    },
    "brisket": {
        "brisket_lbs": 1.0  # assuming unit 1 = 1 lb, handled in processing
    },
    "jalapeno cheddar sausage": {
        "sausage_links": 1.0 # Wait, POS tracks by 1000ths of a lb, so we must normalize first
    },
    "sausage (mild)": {
        "sausage_links": 1.0
    },
    "1/2 rack pork spare ribs": {
        "pork_ribs_racks": 0.5
    },
    "full rack pork spare ribs": {
        "pork_ribs_racks": 1.0
    },
    "single bone pork rib": {
        "pork_ribs_racks": 0.08  # approx 1/12 of a rack
    },
    "turkey sandwich": {
        "turkey_lbs": 0.422  # Floor v3: 6.5-7.0 oz (2-3 slices)
    },
    "bbq sandwich (brisket)": {
        "brisket_lbs": 0.406  # Floor v3: 6.5 oz
    },
    "pork sandwich": {
        "pulled_pork_lbs": 0.484  # Floor v3: 7.5-8.0 oz actual (7.0 oz owner target)
    },
    "pulled pork sandwich": {
        "pulled_pork_lbs": 0.484  # Floor v3: 7.5-8.0 oz actual (7.0 oz owner target)
    },
    "moist sandwich": {
        "brisket_lbs": 0.406  # Floor v3: 6.5 oz
    },
    "lean sandwich": {
        "brisket_lbs": 0.406  # Floor v3: 6.5 oz
    },
    "two-step sandwich": {
        "brisket_lbs": 0.375,  # Floor v3: 6 oz brisket + 2 oz sausage
        "sausage_lbs": 0.125
    },
    "two step sandwich": {
        "brisket_lbs": 0.375,
        "sausage_lbs": 0.125
    },
    "turkey": {
        "turkey_lbs": 1.0
    },
    "pulled pork": {
        "pulled_pork_lbs": 1.0
    },
    "dino beef rib": {
        "beef_dino_ribs": 1.0,
        "dino_ribs": 1.0
    },
    "crispy quesa taco brisket": {
        "tacos": 1.0,
        "brisket_lbs": 0.125  # Floor v3: 2.0 oz ($5.50)
    },
    "crispy quesa brisket taco": {
        "tacos": 1.0,
        "brisket_lbs": 0.125  # Floor v3: 2.0 oz ($5.50)
    },
    "crispy quesa taco turkey": {
        "tacos": 1.0,
        "turkey_lbs": 0.2
    },
    "crispy quesa turkey taco": {
        "tacos": 1.0,
        "turkey_lbs": 0.2
    },
    "crispy quesa taco pork": {
        "tacos": 1.0,
        "pulled_pork_lbs": 0.2
    },
    "crispy quesa pork taco": {
        "tacos": 1.0,
        "pulled_pork_lbs": 0.2
    },
    "crispy quesa taco barbacoa": {
        "tacos": 1.0,
        "brisket_lbs": 0.2
    },
    "quesabirria taco": {
        "tacos": 1.0,
        "brisket_lbs": 0.2
    },
    "street taco barbacoa": {
        "tacos": 1.0,
        "brisket_lbs": 0.2
    },
    "guisada taco": {
        "tacos": 1.0,
        "brisket_lbs": 0.2
    },
    "taco plate w/2 sides": {
        "tacos": 2.0,
        "brisket_lbs": 0.4
    },
    "guisada taco plate": {
        "tacos": 2.0,
        "brisket_lbs": 0.4
    },
    "kids taco w/ side": {
        "tacos": 1.0,
        "brisket_lbs": 0.15
    },
    "rosebud": {
        "rosebuds": 1.0
    }
}

def resolve_db_path(db_path: str = "clover_api/data/clover_sales.db") -> str:
    """Prefer data/clover_sales_master.db when available and larger than clover_sales.db."""
    p = Path(db_path)
    if p.name == "clover_sales.db":
        master = Path(__file__).resolve().parent.parent.parent / "data" / "clover_sales_master.db"
        p_size = p.stat().st_size if p.exists() else 0
        if master.exists() and master.stat().st_size > max(65536, p_size):
            return str(master)
    return str(db_path)

def load_transactions(db_path: str = "clover_api/data/clover_sales.db") -> pl.DataFrame:
    """Loads raw transactional data from SQLite (strictly read-only, locked orders only)."""
    import sqlite3
    resolved = Path(resolve_db_path(db_path)).resolve()
    conn = sqlite3.connect(f"file:{resolved}?mode=ro", uri=True)
    query = """
        SELECT l.order_id, l.created_time, l.item_name, l.quantity, l.modifications 
        FROM order_line_items l
        INNER JOIN orders o ON l.order_id = o.order_id
        WHERE lower(COALESCE(o.state, '')) = 'locked'
    """
    
    # Read directly into Polars via Pandas (since Polars read_database needs an engine)
    import pandas as pd
    df_pd = pd.read_sql_query(query, conn)
    conn.close()
    
    return pl.from_pandas(df_pd)

def normalize_quantity(df: pl.DataFrame) -> pl.DataFrame:
    """
    Normalizes Clover POS quantities. Items rung up by scale/weight 
    are stored in thousandths (e.g. 1000 = 1).
    """
    weight_items = ["brisket", "pulled pork", "turkey", "sausage", "jalapeno cheddar sausage", "sausage (mild)"]

    
    df = df.with_columns(pl.col("quantity").cast(pl.Float64, strict=False).fill_null(0.0))
    return df.with_columns(
        pl.when(pl.col("quantity") >= 100.0)
        .then(pl.col("quantity") / 1000.0)
        .otherwise(pl.col("quantity"))
        .alias("normalized_quantity")
    )

def explode_and_translate_portions(df: pl.DataFrame) -> pl.DataFrame:
    """
    Translates POS item names into raw ingredient components using the PORTION_MAP.
    Falls back to 'unclassified_item' if not found.
    """
    # Create a Polars DataFrame for the PORTION_MAP to join against
    map_rows = []
    for item_name, ingredients in PORTION_MAP.items():
        for ing, val in ingredients.items():
            map_rows.append({"item_name": item_name, "ingredient": ing, "base_portion": val})
            
    df_map = pl.DataFrame(map_rows)
    
    # Lowercase item_name for matching
    df = df.with_columns(pl.col("item_name").str.to_lowercase().alias("item_name_lower"))

    # Parse combo plate modifications (BBQ plate, 2 meat plate) before PORTION_MAP join
    def _parse_combo_mods(row: Dict[str, Any]) -> list[Dict[str, Any]]:
        name = row["item_name_lower"] or ""
        if name not in ("bbq plate", "2 meat plate"):
            return []
        mods = (row.get("modifications") or "").lower()
        tokens = []
        for part in mods.split("|"):
            p = part.strip()
            mult = 2.0 if ("double" in p or "extra" in p) else 1.0
            one_m_wt = 0.45   # Floor v3: 7.2 oz actual (6.0 oz target)
            two_m_wt = 0.3125  # Floor v3: 5.0 oz + 5.0 oz
            if "rib" in p:
                tokens.append(("pork_ribs_racks", (0.33 if name == "bbq plate" else 0.25) * mult))
            elif "brisket" in p or p in ("moist", "lean") or "moist" in p or "lean" in p:
                tokens.append(("brisket_lbs", (one_m_wt if name == "bbq plate" else two_m_wt) * mult))
            elif "pork" in p:
                tokens.append(("pulled_pork_lbs", (one_m_wt if name == "bbq plate" else two_m_wt) * mult))
            elif "turkey" in p:
                tokens.append(("turkey_lbs", (one_m_wt if name == "bbq plate" else two_m_wt) * mult))
            elif "sausage" in p:
                tokens.append(("sausage_links", (2.0 if name == "bbq plate" else 1.5) * mult))
        return [{"ingredient": ing, "base_portion": val} for ing, val in tokens]

    combo_mask = pl.col("item_name_lower").is_in(["bbq plate", "2 meat plate"]) & pl.col("modifications").is_not_null() & (pl.col("modifications") != "")
    df_combos = df.filter(combo_mask)
    df_rest = df.filter(~combo_mask)

    # Join non-combo-mod rows with our portion map
    df_joined = df_rest.join(df_map, left_on="item_name_lower", right_on="item_name", how="left")

    if df_combos.height > 0:
        combo_rows = []
        for r in df_combos.to_dicts():
            parsed = _parse_combo_mods(r)
            if not parsed:
                # Fallback to PORTION_MAP if no meat modifier matched
                for ing, val in PORTION_MAP.get(r["item_name_lower"], {}).items():
                    parsed.append({"ingredient": ing, "base_portion": val})
            for p in parsed:
                row_copy = dict(r)
                row_copy["ingredient"] = p["ingredient"]
                row_copy["base_portion"] = p["base_portion"]
                combo_rows.append(row_copy)
        if combo_rows:
            df_combo_joined = pl.DataFrame(combo_rows, schema_overrides={"base_portion": pl.Float64})
            df_joined = pl.concat([df_joined, df_combo_joined], how="diagonal_relaxed")
    
    # Use classify_item from menu_map as a fallback
    df_joined = df_joined.with_columns(
        pl.when(pl.col("ingredient").is_null())
        .then(pl.struct(["item_name", "modifications"]).map_elements(
            lambda x: classify_item(x["item_name"], x["modifications"]), return_dtype=pl.Utf8
        ))
        .otherwise(pl.col("ingredient"))
        .alias("ingredient")
    )
    
    # For classified items from classify_item, we treat base_portion as 1.0 (since they weren't in PORTION_MAP)
    df_joined = df_joined.with_columns(
        pl.when(pl.col("base_portion").is_null())
        .then(pl.col("normalized_quantity"))
        .otherwise(pl.col("normalized_quantity") * pl.col("base_portion"))
        .alias("total_ingredient_qty")
    )
    
    return df_joined

def get_daily_category_aggregates(db_path: str = "clover_api/data/clover_sales.db") -> pl.DataFrame:
    """
    Produces a daily aggregate dataframe compatible with ARIMA baseline model.
    Yields 'date', 'category', 'qty_sold' where qty_sold represents the raw yield requirement.
    """
    df_raw = load_transactions(db_path)
    df_norm = normalize_quantity(df_raw)
    df_exploded = explode_and_translate_portions(df_norm)
    
    # Extract date in America/New_York (preventing UTC evening rollover into closed Monday)
    df_exploded = df_exploded.with_columns(
        pl.col("created_time").cast(pl.Utf8).str.replace("T", " ").str.slice(0, 19)
        .str.to_datetime(strict=False)
        .dt.replace_time_zone("UTC")
        .dt.convert_time_zone("America/New_York")
        .dt.date()
        .alias("date")
    )
    
    # Log unmapped POS line items and Double Brisket ($0.00 upcharge) modifier volume
    if "modifications" in df_exploded.columns:
        dbl_cnt = df_exploded.filter(
            pl.col("modifications").cast(pl.Utf8).str.to_lowercase().str.contains("double brisket")
        ).height
        if dbl_cnt > 0:
            print(f"[INFO] portion_transformer: {dbl_cnt} Double Brisket ($0.00 upcharge) modifier row(s) detected.")
    other_cnt = df_exploded.filter(pl.col("ingredient") == "other").height
    if other_cnt > 0:
        print(f"[WARN] portion_transformer: {other_cnt} unmapped POS line item(s) fell into 'other'.")
    df_exploded = df_exploded.filter(pl.col("ingredient") != "other")
    
    # Clamp negative-quantity refund/adjustment line items to 0.0 before daily summation
    daily_totals = df_exploded.with_columns(
        pl.when(pl.col("total_ingredient_qty") < 0).then(0.0).otherwise(pl.col("total_ingredient_qty")).alias("total_ingredient_qty")
    ).group_by(["date", "ingredient"]).agg([
        pl.col("total_ingredient_qty").sum().alias("total_qty")
    ]).sort(["date", "ingredient"])
    
    # Rename ingredient to category
    daily_totals = daily_totals.rename({"ingredient": "category", "total_qty": "qty_sold"})
    
    # Apply yield factors so ARIMA forecasts the RAW weights natively
    daily_totals = daily_totals.with_columns(
        pl.when(pl.col("category") == "brisket_lbs")
        .then(pl.col("qty_sold") / UNIT_CONVERSIONS["brisket"]["cook_yield"])
        .when(pl.col("category") == "pulled_pork_lbs")
        .then(pl.col("qty_sold") / UNIT_CONVERSIONS["pork_butt"]["cook_yield"])
        .otherwise(pl.col("qty_sold"))
        .alias("qty_sold")
    )
    
    return daily_totals

def calculate_daily_procurement(df_joined: pl.DataFrame) -> pl.DataFrame:
    """
    Aggregates the exploded components into total daily procurement demand.
    Converts cooked/yield weights into raw inventory units based on owner's rules.
    """
    # Group by date and ingredient in America/New_York
    df_joined = df_joined.with_columns(
        pl.col("created_time").cast(pl.Utf8).str.replace("T", " ").str.slice(0, 19)
        .str.to_datetime(strict=False)
        .dt.replace_time_zone("UTC")
        .dt.convert_time_zone("America/New_York")
        .dt.date()
        .alias("date")
    )
    
    daily_totals = df_joined.group_by(["date", "ingredient"]).agg([
        pl.col("total_ingredient_qty").sum().alias("total_qty")
    ]).sort(["date", "ingredient"])
    
    # Pivot for easier viewing
    daily_pivot = daily_totals.pivot(
        values="total_qty",
        index="date",
        columns="ingredient",
        aggregate_function="sum"
    ).fill_null(0.0)
    
    # Apply Yield Losses and Convert to Raw Inventory Units (Owner's Tracking Method)
    # Brisket Yield: ~65% render/trim loss (35% net yield). 1 Whole Raw Brisket = ~16.4 lbs raw
    if "brisket_lbs" in daily_pivot.columns:
        daily_pivot = daily_pivot.with_columns(
            (pl.col("brisket_lbs") / UNIT_CONVERSIONS["brisket"]["cook_yield"]).alias("Total Raw Brisket Needed (Lbs)"),
            ((pl.col("brisket_lbs") / UNIT_CONVERSIONS["brisket"]["cook_yield"]) / UNIT_CONVERSIONS["brisket"]["raw_lbs_per_unit"]).ceil().cast(pl.Int32).alias("Total Whole Briskets Needed"),
            (((pl.col("brisket_lbs") / UNIT_CONVERSIONS["brisket"]["cook_yield"]) / UNIT_CONVERSIONS["brisket"]["raw_lbs_per_unit"]) / UNIT_CONVERSIONS["brisket"]["units_per_case"]).ceil().cast(pl.Int32).alias("Total Cases of Brisket Needed")
        )
        
    if "sausage_links" in daily_pivot.columns:
        daily_pivot = daily_pivot.with_columns(
            pl.col("sausage_links").ceil().cast(pl.Int32).alias("Total Sausage Links Needed")
        )
        
        # Defensive validation sanity check (Cap at 150 lbs/links per owner feedback)
        max_sausage = daily_pivot["Total Sausage Links Needed"].max()
        if max_sausage > 150:
            print(f"WARNING: Daily sausage demand exceeded sanity threshold ({max_sausage} > 150)!")
            # In production, this would trigger an alert. For now, we log it.
        
    if "pork_ribs_racks" in daily_pivot.columns:
        daily_pivot = daily_pivot.with_columns(
            pl.col("pork_ribs_racks").ceil().cast(pl.Int32).alias("Total Rib Racks Needed")
        )
        
    if "pulled_pork_lbs" in daily_pivot.columns:
        pork_spec = UNIT_CONVERSIONS["pork_butt"]
        pork_yield = pork_spec["cook_yield"]
        pork_raw_unit = pork_spec["raw_lbs_per_unit"]
        daily_pivot = daily_pivot.with_columns(
            (pl.col("pulled_pork_lbs") / pork_yield).alias("Total Raw Pork Needed (Lbs)"),
            ((pl.col("pulled_pork_lbs") / pork_yield) / pork_raw_unit).ceil().cast(pl.Int32).alias("Total Whole Pork Butts Needed")
        )

    if "turkey_lbs" in daily_pivot.columns:
        turkey_spec = UNIT_CONVERSIONS["turkey"]
        turkey_yield = turkey_spec["cook_yield"]
        turkey_raw_unit = turkey_spec["raw_lbs_per_unit"]
        turkey_case_lbs = turkey_spec["lbs_per_case"]
        daily_pivot = daily_pivot.with_columns(
            (pl.col("turkey_lbs") / turkey_yield).alias("Total Raw Turkey Needed (Lbs)"),
            ((pl.col("turkey_lbs") / turkey_yield) / turkey_raw_unit).ceil().cast(pl.Int32).alias("Total Whole Turkey Breasts Needed"),
            (((pl.col("turkey_lbs") / turkey_yield) / turkey_case_lbs)).ceil().cast(pl.Int32).alias("Total Cases of Turkey Needed")
        )

    return daily_pivot

if __name__ == "__main__":
    print("Loading transactions...")
    df_raw = load_transactions()
    
    print("Normalizing quantities...")
    df_norm = normalize_quantity(df_raw)
    
    print("Exploding combination platters...")
    df_exploded = explode_and_translate_portions(df_norm)
    
    print("Calculating daily procurement...")
    df_final = calculate_daily_procurement(df_exploded)
    
    print("\n--- SAMPLE OUTPUT (First 5 Days) ---")
    
    # Select only the relevant inventory tracking columns
    cols_to_show = ["date"] + [col for col in df_final.columns if "Total" in col]
    if "unclassified_item" in df_final.columns:
        cols_to_show.append("unclassified_item")
        
    print(df_final.select(cols_to_show).head(5))
