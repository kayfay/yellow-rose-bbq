"""
Menu Mapping and Classification Logic for Yellow Rose BBQ.
Translates Clover POS line items into unified model categories.
"""

import pandas as pd
import polars as pl
from typing import Dict, Any

MENU_GROUPS = {
    "brisket_lbs": ["brisket", "sliced brisket", "chopped lean", "moist sandwich", "lean sandwich", "two-step", "two step", "chopped moist", "bevo platter"],
    "pulled_pork_lbs": ["pulled pork", "pork sandwich"],
    "pork_ribs_racks": ["pork spare rib", "spare ribs", "1/2 rack", "full rack", "single bone"],
    "beef_dino_ribs": ["dino rib", "beef rib", "beef dino rib"],
    "sausage_links": ["sausage", "jalapeno cheddar", "texas hot gut", "link", "sausage sandwich"],
    "turkey_lbs": ["turkey", "smoked turkey", "turkey breast", "turkey bacon ranch", "turkey sandwich"],
    "tacos_brisket": ["taco brisket", "brisket taco", "birria"], 
    "tacos_pork": ["taco pork", "pork taco"],
    "tacos_turkey": ["taco turkey", "turkey taco"],
    "rosebuds": ["rosebud"],
    "sides_extras": ["mac & cheese", "cole slaw", "beans", "salad", "fries", "cornbread", "banana pudding", "side"]
}

def classify_item(name: str, mods: str = "") -> str:
    """
    Classifies a POS item name and its modifications into a standard category using keyword matching.
    """
    if not isinstance(name, str):
        return "other"
    
    name_lower = " ".join(name.lower().split())
    mods_lower = " ".join(mods.lower().split()) if isinstance(mods, str) else ""
    
    combined_string = f"{name_lower} {mods_lower}"
    
    # Specific catch for composed items to route correctly
    if "taco" in name_lower or "quesabirria" in name_lower:
        if "brisket" in combined_string or "birria" in combined_string:
            return "tacos_brisket"
        elif "pork" in combined_string:
            return "tacos_pork"
        elif "turkey" in combined_string:
            return "tacos_turkey"
        else:
            return "tacos_brisket" # default to brisket if unspecified
            
    if "rosebud" in name_lower:
        return "rosebuds"
        
    for category, keywords in MENU_GROUPS.items():
        if any(keyword in combined_string for keyword in keywords):
            return category
            
    return "other"

def aggregate_by_category(df_line_items: pl.DataFrame) -> pl.DataFrame:
    """
    Aggregates a Polars DataFrame of line items by day, hour, and category.
    Returns counts of items sold per category.
    """
    if df_line_items.height == 0:
        return df_line_items

    # Ensure modifications column exists
    if "modifications" not in df_line_items.columns:
        df_line_items = df_line_items.with_columns(pl.lit("").alias("modifications"))

    # Ensure created_time is a datetime (naive UTC -> America/New_York) and map categories
    df = df_line_items.with_columns(
        pl.col("created_time").str.to_datetime().dt.replace_time_zone("UTC").dt.convert_time_zone("America/New_York")
    ).with_columns([
        pl.col("created_time").dt.date().alias("date"),
        pl.col("created_time").dt.hour().alias("hour"),
        pl.struct(["item_name", "modifications"]).map_elements(
            lambda x: classify_item(x["item_name"], x["modifications"]), return_dtype=pl.Utf8
        ).alias("category")
    ])

    # Filter out 'other'
    df = df.filter(pl.col("category") != "other")

    # Clover API stores weight in thousandths (e.g. 1000 = 1 lb); guard >= 100.0 so 1-unit orders stay 1
    weight_categories = ["brisket_lbs", "turkey_lbs", "pulled_pork_lbs", "sausage_links"]
    df = df.with_columns(
        pl.when(pl.col("category").is_in(weight_categories) & (pl.col("quantity") >= 100.0))
        .then(pl.col("quantity") / 1000.0)
        .otherwise(pl.col("quantity"))
        .alias("quantity")
    )

    # Convert unit-counted sandwiches/melts/quesadillas in *_lbs categories from 1.0 ea to Floor v3 cooked lbs
    name_lower_col = pl.col("item_name").str.to_lowercase()
    is_sandwich_like = (
        name_lower_col.str.contains("sandwich")
        | name_lower_col.str.contains("melt")
        | name_lower_col.str.contains("quesadilla")
        | name_lower_col.str.contains("grilled cheese")
    )
    df = df.with_columns(
        pl.when(is_sandwich_like & (pl.col("category") == "brisket_lbs"))
        .then(pl.col("quantity") * 0.406)
        .when(is_sandwich_like & (pl.col("category") == "pulled_pork_lbs"))
        .then(pl.col("quantity") * 0.484)
        .when(is_sandwich_like & (pl.col("category") == "turkey_lbs"))
        .then(pl.col("quantity") * 0.422)
        .otherwise(pl.col("quantity"))
        .alias("quantity")
    )

    # Group by date, hour, category and sum quantities
    agg_df = df.group_by(["date", "hour", "category"]).agg([
        pl.col("quantity").cast(pl.Float64).sum().alias("qty_sold")
    ]).sort(["date", "hour"])

    return agg_df


def audit_unmapped_items(df_line_items: pl.DataFrame, top_n: int = 10) -> list:
    """
    Identify top-selling POS items classified as 'other' so new specials never
    silently drop out of meat prep forecasting.
    """
    if df_line_items is None or df_line_items.height == 0:
        return []
    if "modifications" not in df_line_items.columns:
        df_line_items = df_line_items.with_columns(pl.lit("").alias("modifications"))
    classified = df_line_items.with_columns(
        pl.struct(["item_name", "modifications"]).map_elements(
            lambda x: classify_item(x["item_name"], x["modifications"]), return_dtype=pl.Utf8
        ).alias("category")
    )
    unmapped = classified.filter(pl.col("category") == "other")
    if unmapped.height == 0:
        return []
    agg_cols = [pl.len().alias("line_count")]
    if "price_usd" in unmapped.columns:
        agg_cols.append(pl.col("price_usd").cast(pl.Float64).sum().alias("revenue_usd"))
    summary = unmapped.group_by("item_name").agg(agg_cols).sort("line_count", descending=True).head(top_n)
    rows = summary.to_dicts()
    if rows:
        top_names = ", ".join(f"{r['item_name']} ({r['line_count']})" for r in rows[:5])
        print(f"[WARN] Top unmapped POS items ('other'): {top_names}")
    return rows
