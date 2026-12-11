#!/usr/bin/env python3
"""
Yellow Rose BBQ — Recipe-Level Batch & Portion COGS Engine
Cross-references the 32 Yellow Rose BBQ recipes from
`data/Handwritten Recipe Collection Update - Table 1.csv` (excluding HGC / Dine Happy salads/soups)
plus the 2 core house sausage formulations (Mild Sausage & Jalapeño Cheddar Sausage)
against US Foods MOXE landed invoice costs.

Outputs (mode 0600):
  - data/yellow_rose_bbq_recipe_cogs_breakdown.csv (34 recipes: batch cost, yield, cost/portion, cost/pan)
  - data/yellow_rose_bbq_recipe_ingredients_detail.csv (line-by-line ingredient cost math for all 34 recipes)
"""

from __future__ import annotations

import csv
import os
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
RECIPE_CSV_OUT = DATA_DIR / "yellow_rose_bbq_recipe_cogs_breakdown.csv"
INGREDIENT_CSV_OUT = DATA_DIR / "yellow_rose_bbq_recipe_ingredients_detail.csv"


# 34 Yellow Rose BBQ Recipes (32 from Handwritten Recipe Collection through Asiago Cheddar Grits,
# excluding HGC/Dine Happy salads/soups, + Mild & Jalapeño Cheddar Sausages)
YRBBQ_RECIPES_SPEC: List[Dict[str, Any]] = [
    # -------------------------------------------------------------------------
    # 1. SCRATCH SIDES & STARCHES (11 Recipes)
    # -------------------------------------------------------------------------
    {
        "category": "🌽 Scratch Sides & Starches",
        "recipe_name": "Frijoles Charros (Small Kettle Batch)",
        "source_row": "Line 2 (Handwritten Collection) + Floor Audit v3",
        "batch_yield_spec": "~5.5 Quarts (176 oz / ~22 eight-oz level cups; was 29 @ 6 oz)",
        "portion_unit": "8 oz level side cup",
        "portions_per_batch": 22.0,
        "half_pan_portions": 16.0,
        "linked_menu_items": "Charro Beans, Charro Bean Catering Tray",
        "ingredients": [
            ("Pinto Beans (Dry)", "1 lb", "US Foods #2214914 Pinto Beans", 1.15),
            ("Ground Chorizo", "1/3 lb (5.3 oz)", "House Pork Chorizo Grind", 1.35),
            ("Smoked Bacon (Cubed)", "4 strips (150 g)", "US Foods #2569820 Layout Bacon", 1.45),
            ("Smoked Sausage / Franks (Cubed)", "3 links (~12 oz)", "House Mild Sausage Links", 3.10),
            ("Roma Tomatoes (Diced)", "3 tomatoes (250 g)", "US Foods #6952840 Roma Tomato", 0.95),
            ("Yellow Onion, Garlic, Serrano & Jalapeño", "1.5 onions + 4 cloves + 2 chiles", "US Foods Produce (#7816325 / #6921415)", 1.35),
        ],
    },
    {
        "category": "🌽 Scratch Sides & Starches",
        "recipe_name": "CHARRO BEANS (Commercial Pit Batch)",
        "source_row": "Line 36 (Handwritten Collection) + Floor Audit v3",
        "batch_yield_spec": "~16 Quarts (512 oz / ~64 eight-oz level cups; was 85 @ 6 oz)",
        "portion_unit": "8 oz level side cup",
        "portions_per_batch": 64.0,
        "half_pan_portions": 16.0,
        "linked_menu_items": "Charro Beans, Charro Bean Catering Tray",
        "ingredients": [
            ("Pinto Beans (#10 Cans)", "2 cans (#10)", "US Foods #1984319 Pinto Beans", 11.80),
            ("Dried Guajillo, Arbol & Ancho Peppers", "20 guajillo + 6 arbol + 2 ancho", "US Foods Dried Chiles (#4128901)", 3.85),
            ("Diced Yellow Onions", "1/4 pan (~1 qt)", "US Foods #7816325 Jumbo Yellow Onion", 1.90),
            ("Diced Roma Tomatoes", "1/9 pan (~1 qt)", "US Foods #6952840 Roma Tomato", 2.20),
            ("Sliced/Diced Jalapeños", "1/3 pan (~12 oz)", "US Foods #6921415 Fresh Jalapeño", 1.40),
            ("Chicken Bouillon, Garlic, Onion Pwd, Oregano, Cumin, Salt", "14 tbsp total spices", "US Foods Spice Rack (#3184920)", 1.65),
        ],
    },
    {
        "category": "🌽 Scratch Sides & Starches",
        "recipe_name": "Mexican Rice (Tex-Mex Rice)",
        "source_row": "Line 4 (Handwritten Collection) + Floor Audit v3",
        "batch_yield_spec": "~3.5 Quarts cooked (112 oz / ~14 eight-oz level cups; was 18 @ 6 oz)",
        "portion_unit": "8 oz level side cup",
        "portions_per_batch": 14.0,
        "half_pan_portions": 16.0,
        "linked_menu_items": "Tex Mex Rice, Taco Plate, Guisada Plate",
        "ingredients": [
            ("Long Grain White Rice", "2 cups (~1 lb raw)", "US Foods #1049218 Long Grain Parboiled Rice", 0.95),
            ("Large Roma Tomatoes", "3 large tomatoes", "US Foods #6952840 Roma Tomato", 1.05),
            ("Yellow Onion & Fresh Garlic", "1/4 onion + 1 clove", "US Foods #7816325 Onion / Garlic", 0.35),
            ("Chicken Bouillon, Tomato Bouillon, Cumin & Salt", "5.5 tsp total", "US Foods Knorr Caldo / Spices", 0.55),
            ("Cooking Oil", "1/4 cup", "US Foods #6374235 Liquid Fry/Cooking Oil", 0.30),
        ],
    },
    {
        "category": "🌽 Scratch Sides & Starches",
        "recipe_name": "Smoked Corn (1/2 Steam Pan Batch)",
        "source_row": "Line 7 (Handwritten Collection) + Floor Audit v3",
        "batch_yield_spec": "1 Deep 1/2 Steam Pan (~128 oz / ~16 eight-oz level cups; was 21 @ 6 oz)",
        "portion_unit": "8 oz level side cup",
        "portions_per_batch": 16.0,
        "half_pan_portions": 16.0,
        "linked_menu_items": "Smoked Street Corn (Side), Smoked Corn Catering Tray, Elote Street Corn",
        "ingredients": [
            ("Whole Kernel Sweet Corn (Drained)", "1 deep 1/2 pan (~6.5 lbs)", "US Foods #5412890 Sweet Kernel Corn", 6.50),
            ("Pure Honey", "1/2 cup (6 oz wt)", "US Foods #3091845 Clover Honey Jug", 1.45),
            ("Margarine / Butter Blend", "1/2 cup (4 oz)", "US Foods #2349180 Whipped Margarine/Butter", 0.65),
            ("Cajun Seasoning & House Fry Seasoning", "3 tbsp blend", "US Foods Cajun & Fry Rubs", 0.55),
        ],
    },
    {
        "category": "🌽 Scratch Sides & Starches",
        "recipe_name": "Mac and Cheese (Full Master Batch — 3 Bag / 3 Log)",
        "source_row": "Line 43 (Handwritten Collection) + Floor Audit v3",
        "batch_yield_spec": "~24 Quarts (768 oz / ~96 eight-oz level cups; was 128 @ 6 oz)",
        "portion_unit": "8 oz level side cup",
        "portions_per_batch": 96.0,
        "half_pan_portions": 16.0,
        "linked_menu_items": "Mac & Cheese, Signature Side Catering Tray (1/2 Steam Pan)",
        "ingredients": [
            ("Cavatappi / Elbow Macaroni Pasta", "15 lbs dry (~30 lbs cooked)", "US Foods #1085157 Cavatappi Pasta", 24.50),
            ("Shredded Cheddar Cheese (3 Bags = 15 lbs)", "3 bags (15 lbs)", "US Foods #4373866 Feather Shred Cheddar", 48.00),
            ("Velveeta / Loaf Melting Cheese (3 Logs = 15 lbs)", "3 logs (15 lbs)", "US Foods #4391820 Pasteurized Cheese Loaf", 43.50),
            ("Half and Half Cream (10 Quarts)", "10 quarts", "US Foods #2341238 Grade A Half & Half", 29.50),
            ("Nacho Cheese Sauce (#10 Cans)", "3 cans (#10)", "US Foods #1982340 Nacho Cheese Sauce", 28.50),
            ("Macaroni & Cheese Seasoning Blend", "1/2 cup", "House Mac Seasoning Blend", 1.40),
        ],
    },
    {
        "category": "🌽 Scratch Sides & Starches",
        "recipe_name": "Sammie Mac (Line Service Batch)",
        "source_row": "Line 46 (Handwritten Collection) + Floor Audit v3",
        "batch_yield_spec": "~4.5 Quarts (144 oz / ~18 eight-oz level cups; was 24 @ 6 oz)",
        "portion_unit": "8 oz level side cup",
        "portions_per_batch": 18.0,
        "half_pan_portions": 16.0,
        "linked_menu_items": "Mac & Cheese, Loaded Mac Add-Ons",
        "ingredients": [
            ("Cooked Cavatappi Noodles", "3 quarts (~3.5 lbs)", "US Foods #1085157 Cavatappi Pasta", 3.85),
            ("Shredded Cheddar & Melted Cheese Blend", "3 quarts (~3.0 lbs)", "US Foods #4373866 Shredded Cheddar", 9.60),
            ("Half and Half Cream", "4 cups (1 quart)", "US Foods #2341238 Grade A Half & Half", 2.95),
        ],
    },
    {
        "category": "🌽 Scratch Sides & Starches",
        "recipe_name": "Pot Salad (Full 12-Potato Batch)",
        "source_row": "Line 42 (Handwritten Collection) + Floor Audit v3",
        "batch_yield_spec": "~10 Quarts (320 oz / ~40 eight-oz level cups; was 53 @ 6 oz)",
        "portion_unit": "8 oz level side cup",
        "portions_per_batch": 40.0,
        "half_pan_portions": 16.0,
        "linked_menu_items": "Potato Salad / Coleslaw, Potato Salad Catering Tray",
        "ingredients": [
            ("Large Red / Russet Potatoes (Diced)", "12 big potatoes (~9 lbs)", "US Foods #6812390 Chef/Red Potatoes", 7.65),
            ("Heavy Duty Mayonnaise", "6 cups (3 pints)", "US Foods #3918240 Heavy Duty Mayo", 4.50),
            ("Cultured Sour Cream", "1 cup (8 oz)", "US Foods #2391840 Cultured Sour Cream", 0.95),
            ("Yellow Mustard & White Vinegar", "1/2 cup mustard + 1 cup vinegar", "US Foods Mustard / White Vinegar", 0.65),
            ("Minced Onion, Minced Pickles & Sweet Relish", "1 cup each (3 cups total)", "US Foods Dill Pickle / Relish / Onion", 2.40),
            ("Dry Parsley, Garlic, Fry Seasoning & Fresh Dill", "13 tsp total herbs/spices", "US Foods Spice Rack & Fresh Dill", 1.15),
        ],
    },
    {
        "category": "🌽 Scratch Sides & Starches",
        "recipe_name": "Potato Salad (Half Batch — 6 Large Potatoes)",
        "source_row": "Line 50 (Unknown Recipe 3 - Potato Salad) + Floor Audit v3",
        "batch_yield_spec": "~5 Quarts (160 oz / ~20 eight-oz level cups; was 26 @ 6 oz)",
        "portion_unit": "8 oz level side cup",
        "portions_per_batch": 20.0,
        "half_pan_portions": 16.0,
        "linked_menu_items": "Potato Salad / Coleslaw, Potato Salad Catering Tray",
        "ingredients": [
            ("Large Potatoes (Cut & Boiled)", "6 large potatoes (~4.5 lbs)", "US Foods #6812390 Potatoes", 3.85),
            ("Heavy Duty Mayonnaise & Sour Cream", "3 cups mayo + 1/2 cup sour cream", "US Foods Mayo & Sour Cream", 2.75),
            ("Diced Dill Pickle, Diced Onion & White Vinegar", "1/2 cup each", "US Foods Pickles / Onion / Vinegar", 1.20),
            ("Chopped Fresh Dill, Parsley, Garlic Pwd, Salt, Pepper", "Seasoning blend", "US Foods Spice Rack", 0.65),
        ],
    },
    {
        "category": "🌽 Scratch Sides & Starches",
        "recipe_name": "Sausage and Cabbage Sauté (Sautéed Garlic Cabbage)",
        "source_row": "Line 29 (Unknown Recipe 4 - Sausage & Cabbage Sauté) + Floor Audit v3",
        "batch_yield_spec": "~4 Quarts (128 oz / ~16 eight-oz level cups; was 21 @ 6 oz)",
        "portion_unit": "8 oz level side cup",
        "portions_per_batch": 16.0,
        "half_pan_portions": 16.0,
        "linked_menu_items": "Sautéed Garlic Cabbage (Side), Sautéed Cabbage Catering Tray",
        "ingredients": [
            ("Fresh Green Cabbage (Chopped)", "1 large head (~3.5 lbs)", "US Foods #6719280 Green Cabbage", 2.80),
            ("Diced House Smoked Sausage", "~12 oz diced links", "House Mild Smoked Sausage", 3.10),
            ("Large Yellow Onion & Roma Tomato", "1 large onion + 1/2 tomato", "US Foods Onion & Roma Tomato", 1.10),
            ("Butter, Red Wine Vinegar, House Beef Rub & Red Pepper Flake", "2 tbsp butter + vinegar & rub", "US Foods Butter / Vinegar / Spices", 0.75),
        ],
    },
    {
        "category": "🌽 Scratch Sides & Starches",
        "recipe_name": "Pimento Cheese (10-Lb Master Batch)",
        "source_row": "Line 52 (Handwritten Collection)",
        "batch_yield_spec": "~14.5 Lbs finished (232 oz / ~38 six-oz orders)",
        "portion_unit": "6 oz tub (w/ crackers)",
        "portions_per_batch": 38.0,
        "half_pan_portions": 20.0,
        "linked_menu_items": "Pimento Cheese w/ Crackers",
        "ingredients": [
            ("Mild Cheddar Cheese (Shredded)", "5 lbs", "US Foods #4373866 Mild Cheddar", 16.00),
            ("White Sharp Cheddar Cheese", "3 lbs", "US Foods Sharp White Cheddar", 10.80),
            ("Yellow Sharp Cheddar Cheese", "2 lbs", "US Foods Sharp Yellow Cheddar", 6.80),
            ("Heavy Duty Mayonnaise", "6 cups (~48 oz)", "US Foods #3918240 Heavy Duty Mayo", 4.50),
            ("Diced Pimentos (Drained)", "5 jars (4 oz each = 20 oz)", "US Foods Diced Red Pimentos", 5.25),
            ("Dill Weed, Garlic, 20-Mesh Pepper, Thyme, White Pepper, Sugar", "8.5 tbsp spices + 1/4 cup sugar", "US Foods Spice Rack", 1.45),
        ],
    },
    {
        "category": "🌽 Scratch Sides & Starches",
        "recipe_name": "Asiago Cheddar Grits (Deep 1/6 Pan + 16 oz Batch)",
        "source_row": "Line 53 (Handwritten Collection) + Floor Audit v3",
        "batch_yield_spec": "~3.5 Quarts (112 oz / ~14 eight-oz level cups; was 18 @ 6 oz)",
        "portion_unit": "8 oz level side cup",
        "portions_per_batch": 14.0,
        "half_pan_portions": 16.0,
        "linked_menu_items": "Southern Cheese Grits (Side)",
        "ingredients": [
            ("Heavy Cream / Half & Half + Water", "4 cups cream + 4 cups water", "US Foods #2341238 Cream / Dairy", 3.20),
            ("Stone-Ground / Quick Grits", "2 cups dry", "US Foods Quaker/Hominy Grits", 0.85),
            ("House Mac & Cheese Sauce", "2 cups (16 oz)", "House Cheese Sauce Base", 2.40),
            ("Shredded Asiago Cheese", "1 cup (~4 oz)", "US Foods Shredded Asiago", 1.65),
            ("Shredded Sharp Cheddar Cheese", "1.5 cups (~6 oz)", "US Foods #4373866 Shredded Cheddar", 1.20),
            ("White Pepper, Salt, Chicken Bouillon & Dried Thyme", "4 tsp total", "US Foods Spice Rack", 0.35),
        ],
    },
    # -------------------------------------------------------------------------
    # 2. DRESSINGS, SLAWS & PICKLED GARNISHES (8 Recipes)
    # -------------------------------------------------------------------------
    {
        "category": "🥗 Dressings, Slaws & Garnishes",
        "recipe_name": "Jicama Slaw (Complete Dressed Batch)",
        "source_row": "Line 3 (Handwritten Collection) + Floor Audit v3",
        "batch_yield_spec": "~4.5 Quarts (144 oz / ~18 eight-oz level cups; was 24 @ 6 oz)",
        "portion_unit": "8 oz level side / taco slaw",
        "portions_per_batch": 18.0,
        "half_pan_portions": 16.0,
        "linked_menu_items": "Classic Creamy Coleslaw, Tacos, Pulled Pork Sandwich",
        "ingredients": [
            ("Red Cabbage (Mandolined)", "1 head (~3 lbs)", "US Foods Red Cabbage", 2.75),
            ("Medium Jicama & Red Bell Pepper (Matchsticks)", "1 jicama + 1 red pepper", "US Foods Fresh Jicama & Bell Pepper", 2.85),
            ("Red Onion & Fresh Cilantro", "1/2 onion + 1 bunch cilantro", "US Foods Produce", 1.15),
            ("Mayonnaise, Rice Vinegar, Dijon Mustard, Lime & Agave", "1/2 cup mayo + vinegar/mustard/agave", "US Foods Grocery & Pantry", 1.45),
            ("Kosher Salt, 16-Mesh Black Pepper & Ground Cumin", "2 tbsp spices", "US Foods Spice Rack", 0.35),
        ],
    },
    {
        "category": "🥗 Dressings, Slaws & Garnishes",
        "recipe_name": "Slaw Dressing (18-Cup Commercial Batch)",
        "source_row": "Line 40 (Handwritten Collection)",
        "batch_yield_spec": "~4.5 Quarts dressing (144 fl oz / dresses ~90 six-oz slaw portions)",
        "portion_unit": "1.5 oz dressing per slaw",
        "portions_per_batch": 96.0,
        "half_pan_portions": 22.0,
        "linked_menu_items": "Classic Creamy Coleslaw, Coleslaw Catering Tray, Potato Salad / Coleslaw",
        "ingredients": [
            ("Heavy Duty Mayonnaise", "16 cups (1 gallon)", "US Foods #3918240 Heavy Duty Mayo", 12.00),
            ("Red Wine Vinegar", "2 cups (16 fl oz)", "US Foods Red Wine Vinegar", 1.10),
            ("White Granulated Sugar", "4 cups (~2 lbs)", "US Foods #2918340 Cane Sugar", 1.60),
            ("Fresh Lime Juice, Granulated Garlic & Black Pepper", "6–16 tsp lime + 8 tsp spices", "US Foods Lime Juice & Spices", 0.95),
        ],
    },
    {
        "category": "🥗 Dressings, Slaws & Garnishes",
        "recipe_name": "Elote Dressing (Single Batch)",
        "source_row": "Line 39 (Handwritten Collection)",
        "batch_yield_spec": "~7 Cups (56 fl oz / dresses ~37 six-oz street corn orders)",
        "portion_unit": "1.5 oz elote crema",
        "portions_per_batch": 37.0,
        "half_pan_portions": 22.0,
        "linked_menu_items": "Elote Street Corn / Pasta Salad, Elote Pasta Salad, Street Corn Catering Tray",
        "ingredients": [
            ("Heavy Duty Mayonnaise & Sour Cream", "2 cups mayo + 2 cups sour cream", "US Foods Mayo & Sour Cream", 3.40),
            ("Grated Parmesan / Cotija Cheese", "1.5 cups (~6 oz)", "US Foods Grated Parmesan", 2.25),
            ("Fresh Lime Juice & Red Wine Vinegar", "1.5 cups lime juice + 1 tbsp vinegar", "US Foods Lime Juice", 1.65),
            ("Tajín Clásico, Cumin, Chili Pwd, Garlic, Onion, Cilantro, Sugar", "4 tbsp Tajín + 1/4 cup cumin + herbs", "US Foods Tajín & Spices", 1.80),
        ],
    },
    {
        "category": "🥗 Dressings, Slaws & Garnishes",
        "recipe_name": "Elote Crema / Dressing (Double Batch)",
        "source_row": "Line 48 (Unknown Recipe 1 - Likely Crema/Dressing)",
        "batch_yield_spec": "~11 Cups (88 fl oz / dresses ~58 six-oz elote orders)",
        "portion_unit": "1.5 oz elote crema",
        "portions_per_batch": 58.0,
        "half_pan_portions": 22.0,
        "linked_menu_items": "Elote Street Corn / Pasta Salad, Elote Pasta Salad Catering Tray",
        "ingredients": [
            ("Heavy Duty Mayonnaise & Sour Cream", "4 cups mayo + 4 cups sour cream", "US Foods Mayo & Sour Cream", 6.80),
            ("Grated Parmesan Cheese", "3 cups (~12 oz)", "US Foods Grated Parmesan", 4.50),
            ("Tajín Seasoning, Cumin, Chili Pwd, Garlic & Onion Pwd", "8 tbsp Tajín + 1/2 cup cumin + spices", "US Foods Tajín & Spices", 2.85),
        ],
    },
    {
        "category": "🥗 Dressings, Slaws & Garnishes",
        "recipe_name": "Lime Garlic Crema (Taco & Quesadilla Drizzle)",
        "source_row": "Line 38 (Crema)",
        "batch_yield_spec": "~6.5 Cups (52 fl oz / ~52 one-oz taco drizzles)",
        "portion_unit": "1 oz squeeze drizzle",
        "portions_per_batch": 52.0,
        "half_pan_portions": 0.0,
        "linked_menu_items": "Crispy Quesa Tacos, Street Tacos, Quesadillas",
        "ingredients": [
            ("Cultured Sour Cream", "4 cups (1 quart)", "US Foods #2391840 Sour Cream", 3.80),
            ("Heavy Duty Mayonnaise", "2 cups (1 pint)", "US Foods #3918240 Heavy Duty Mayo", 1.50),
            ("Fresh Lime Juice, Granulated Garlic & Kosher Salt", "4 oz lime juice + 2 tbsp garlic/salt", "US Foods Lime & Spices", 0.65),
        ],
    },
    {
        "category": "🥗 Dressings, Slaws & Garnishes",
        "recipe_name": "Savory Worcestershire Garlic Aioli / Burger Sauce",
        "source_row": "Line 49 (Unknown Recipe 2 - Likely Dressing/Sauce)",
        "batch_yield_spec": "~3.2 Cups (25.6 fl oz / ~25 one-oz sandwich spreads)",
        "portion_unit": "1 oz sandwich spread",
        "portions_per_batch": 25.0,
        "half_pan_portions": 0.0,
        "linked_menu_items": "Texas Half-Pound Burger, Specialty Sandwiches",
        "ingredients": [
            ("Heavy Duty Mayonnaise", "3 cups (24 fl oz)", "US Foods #3918240 Heavy Duty Mayo", 2.25),
            ("Worcestershire Sauce & Apple Cider Vinegar", "1.5 tbsp worcestershire + 2 tsp ACV", "US Foods Condiments", 0.25),
            ("Garlic Powder, Onion Powder & Restaurant Black Pepper", "2.5 tbsp spices", "US Foods Spice Rack", 0.30),
        ],
    },
    {
        "category": "🥗 Dressings, Slaws & Garnishes",
        "recipe_name": "Pickled Red Onion (Quick Brine Batch)",
        "source_row": "Line 5 (Handwritten Collection)",
        "batch_yield_spec": "~2 Quarts (64 oz / ~64 one-oz taco/sandwich garnishes)",
        "portion_unit": "1 oz garnish",
        "portions_per_batch": 64.0,
        "half_pan_portions": 0.0,
        "linked_menu_items": "Brisket Sandwich, Pulled Pork Sandwich, Street & Quesa Tacos",
        "ingredients": [
            ("Red Onions (Thinly Julienned)", "2.5 large red onions (~2 lbs)", "US Foods Red Onion", 2.10),
            ("White Vinegar, Apple Cider Vinegar & Lime Juice", "2.5 cups vinegar + 1 lime", "US Foods Vinegar & Limes", 0.85),
            ("Granulated Sugar & Morton Kosher Salt", "1/2 cup sugar + 2 tbsp salt", "US Foods Sugar & Salt", 0.30),
            ("Garlic, 16-Mesh Pepper, Peppercorns, Oregano, Cumin, Cinnamon, Bay", "Whole & ground aromatics", "US Foods Spice Rack", 0.55),
        ],
    },
    {
        "category": "🥗 Dressings, Slaws & Garnishes",
        "recipe_name": "Roasted Jalapeño-Serrano Salsa Verde",
        "source_row": "Line 9 (Handwritten Collection)",
        "batch_yield_spec": "~2.5 Quarts (80 fl oz / ~40 two-oz salsa cups)",
        "portion_unit": "2 oz salsa cup / taco dress",
        "portions_per_batch": 40.0,
        "half_pan_portions": 0.0,
        "linked_menu_items": "Street Tacos, Crispy Quesa Tacos, Salsa Verde Sausage",
        "ingredients": [
            ("Corn / Vegetable Oil (Emulsified)", "2.5 cups (20 fl oz)", "US Foods #6374235 Cooking Oil", 1.50),
            ("Fresh Jalapeño Peppers", "12–15 jalapeños (~1.2 lbs)", "US Foods #6921415 Jalapeños", 1.65),
            ("Fresh Serrano Peppers", "8–10 serranos (~0.5 lb)", "US Foods Fresh Serranos", 0.95),
            ("White Onion, Fresh Garlic Cloves & Kosher Salt", "1/4 onion + 8 cloves + 2 tsp salt", "US Foods Produce & Salt", 0.55),
        ],
    },
    # -------------------------------------------------------------------------
    # 3. HOUSE BBQ SAUCES, MARINADES & BROTHS (7 Recipes)
    # -------------------------------------------------------------------------
    {
        "category": "🍯 House BBQ Sauces & Broths",
        "recipe_name": "OG BBQ Sauce (Full 7.5-Gallon Commercial Kettle)",
        "source_row": "Line 30 (Handwritten Collection)",
        "batch_yield_spec": "~7.5 Gallons (960 fl oz / 120 eight-oz tubs or 60 pints)",
        "portion_unit": "8 oz bottle/tub",
        "portions_per_batch": 120.0,
        "half_pan_portions": 0.0,
        "linked_menu_items": "Original Texas BBQ Sauce (8 oz / 16 oz), All BBQ Plates & Sandwiches",
        "ingredients": [
            ("Tomato Ketchup (3 Gallons)", "3 gallons (#10 cans / dispenser)", "US Foods #1928340 Tomato Ketchup", 24.00),
            ("Pure Clover Honey (3 Jugs = 15 lbs)", "15 lbs (3 x 5-lb jugs)", "US Foods #3091845 Pure Honey", 42.00),
            ("Dark/Light Brown Sugar & White Sugar", "16 cups brown + 8 cups white (~12 lbs)", "US Foods Brown & Cane Sugar", 11.40),
            ("White Distilled Vinegar & Apple Cider Vinegar", "1 gal white + 1 gal cider vinegar", "US Foods Vinegar Gallon Jugs", 7.80),
            ("Worcestershire Sauce & Soy Sauce", "8 cups worcestershire + 1 cup soy", "US Foods Worcestershire & Soy", 6.50),
            ("Yellow Mustard, Garlic, Cumin, Chili Pwd, Turmeric, Coarse Pepper", "~3.5 cups total spices & aromatics", "US Foods Spice Rack", 5.80),
        ],
    },
    {
        "category": "🍯 House BBQ Sauces & Broths",
        "recipe_name": "Spicy BBQ Sauce (5-Quart Kettle Batch)",
        "source_row": "Line 8 (Handwritten Collection)",
        "batch_yield_spec": "5 Quarts (160 fl oz / 20 eight-oz tubs or 10 pints)",
        "portion_unit": "8 oz bottle/tub",
        "portions_per_batch": 20.0,
        "half_pan_portions": 0.0,
        "linked_menu_items": "Spicy Texas BBQ Sauce (8 oz / 16 oz)",
        "ingredients": [
            ("House OG BBQ Sauce Base", "16 cups (4 quarts)", "House OG BBQ Sauce Batch", 13.00),
            ("Prepared Yellow Mustard", "4 cups (1 quart)", "US Foods Yellow Mustard", 1.85),
            ("Crushed Red Pepper Flakes, Cayenne & Coarse Black Pepper", "5.5 tbsp each (16.5 tbsp total)", "US Foods Spice Rack", 2.35),
        ],
    },
    {
        "category": "🍯 House BBQ Sauces & Broths",
        "recipe_name": "Carolina Gold Mustard Sauce (12-Quart Master Batch)",
        "source_row": "Line 41 (Mustard 12 QT)",
        "batch_yield_spec": "12 Quarts (384 fl oz / 48 eight-oz tubs or 24 pints)",
        "portion_unit": "8 oz bottle/tub",
        "portions_per_batch": 48.0,
        "half_pan_portions": 0.0,
        "linked_menu_items": "Carolina Gold Mustard Sauce (8 oz / 16 oz), Pulled Pork",
        "ingredients": [
            ("Prepared Yellow Mustard (2 Gallons)", "2 gallons", "US Foods Gallon Yellow Mustard", 14.80),
            ("Apple Cider Vinegar", "1/2 gallon (2 quarts)", "US Foods Apple Cider Vinegar", 2.40),
            ("Brown Sugar & White Granulated Sugar", "8 cups brown + 4 cups white (~6 lbs)", "US Foods Brown & Cane Sugar", 5.70),
            ("Soy Sauce", "1/2 cup", "US Foods Soy Sauce", 0.65),
            ("Garlic Pwd, Onion Pwd, Coarse Pepper, Cumin, Chili Pwd, Turmeric, Cayenne", "~2.8 cups spices", "US Foods Spice Rack", 4.45),
        ],
    },
    {
        "category": "🍯 House BBQ Sauces & Broths",
        "recipe_name": "Carolina Gold Mustard Sauce (6-Quart Half Batch)",
        "source_row": "Line 45 (Mustard Recipe)",
        "batch_yield_spec": "6 Quarts (192 fl oz / 24 eight-oz tubs or 12 pints)",
        "portion_unit": "8 oz bottle/tub",
        "portions_per_batch": 24.0,
        "half_pan_portions": 0.0,
        "linked_menu_items": "Carolina Gold Mustard Sauce (8 oz / 16 oz)",
        "ingredients": [
            ("Prepared Yellow Mustard (1 Gallon)", "1 gallon", "US Foods Gallon Yellow Mustard", 7.40),
            ("Apple Cider Vinegar & Soy Sauce", "4 cups ACV + 4 tbsp soy", "US Foods Vinegar & Soy", 1.50),
            ("Brown Sugar & White Sugar", "4 cups brown + 2 cups white (~3 lbs)", "US Foods Sugar", 2.85),
            ("Garlic, Cumin, Black Pepper, Turmeric, Cayenne, Chili & Onion Pwd", "~1.5 cups spices", "US Foods Spice Rack", 2.25),
        ],
    },
    {
        "category": "🍯 House BBQ Sauces & Broths",
        "recipe_name": "Tangy Molasses-Agave Table BBQ Glaze (Small Test/Glaze Batch)",
        "source_row": "Line 33 (BBQ Sauce)",
        "batch_yield_spec": "~2.6 Cups (21 fl oz / ~10 two-oz wing/rib glazes)",
        "portion_unit": "2 oz rib/wing glaze",
        "portions_per_batch": 10.5,
        "half_pan_portions": 0.0,
        "linked_menu_items": "Smoked BBQ Chicken Wings, Pork Belly Burnt Ends",
        "ingredients": [
            ("Tomato Ketchup, White Vinegar & Apple Cider Vinegar", "1 cup ketchup + 1/2 cup vinegars", "US Foods Ketchup & Vinegar", 0.85),
            ("Dijon Mustard, Molasses, Agave Nectar, Soy & Fresh Lemon Juice", "4.5 tbsp total", "US Foods Pantry Condiments", 0.65),
            ("Black Pepper, Lawry's Salt, Cumin, Onion Pwd & Smoked Paprika", "1.5 tbsp spices", "US Foods Spice Rack", 0.25),
        ],
    },
    {
        "category": "🍯 House BBQ Sauces & Broths",
        "recipe_name": "Birria Consommé Dipping Broth (Seasoning Base per 6-Qt Pot)",
        "source_row": "Line 35 (Birria Recipe Broth)",
        "batch_yield_spec": "~6 Quarts broth (192 fl oz / 24 eight-oz consommé cups)",
        "portion_unit": "8 oz consommé cup",
        "portions_per_batch": 24.0,
        "half_pan_portions": 0.0,
        "linked_menu_items": "Rich Dipping Consommé (8 oz), Crispy Quesa Taco (Barbacoa / Quesabirria)",
        "ingredients": [
            ("Brisket/Barbacoa Drippings & Rich Stock Base", "6 quarts kettle broth", "Smoker Au Jus / Drippings Recovery", 3.60),
            ("Chicken Bouillon, Granulated Garlic, Onion Pwd & Chili Powder", "1/4 cup each (1 cup total)", "US Foods Knorr Bouillon & Spices", 2.15),
            ("Ground Cumin, Cayenne, Mexican Oregano & Cilantro", "1 tbsp each", "US Foods Spice Rack", 0.65),
            ("Fresh Squeezed Limes", "4 whole limes", "US Foods Fresh Limes", 0.80),
        ],
    },
    {
        "category": "🍯 House BBQ Sauces & Broths",
        "recipe_name": "Tablitas Dried-Chile & Chipotle Adobo Marinade",
        "source_row": "Line 6 (Tablitas Marinade)",
        "batch_yield_spec": "~1.2 Quarts marinade (38 fl oz / marinates ~15 lbs beef)",
        "portion_unit": "2.5 oz marinade per lb meat",
        "portions_per_batch": 15.0,
        "half_pan_portions": 0.0,
        "linked_menu_items": "Guisada Taco, Guisada Plate, Street Taco (Barbacoa)",
        "ingredients": [
            ("Dried Pasilla/Pasado, Ancho & Arbol Chiles", "1 pasilla + 2 ancho + 5 arbol", "US Foods Dried Chiles", 1.45),
            ("La Costeña Chipotle Peppers in Adobo", "2.5 oz", "US Foods Chipotle in Adobo", 0.65),
            ("Corn Oil, Kikkoman Soy Sauce, Agave Nectar & Apple Cider Vinegar", "1/2 cup oil + soy/agave/ACV", "US Foods Pantry", 0.95),
            ("White Onion, 4 Garlic Cloves, 2 Limes, Cumin, Black Pepper, Salt", "Blended aromatics", "US Foods Produce & Spices", 0.90),
        ],
    },
    # -------------------------------------------------------------------------
    # 4. HOUSE RUBS & SMOKER SEASONINGS (5 Recipes)
    # -------------------------------------------------------------------------
    {
        "category": "🧂 House Pit Rubs & Seasonings",
        "recipe_name": "Texas Beef Rub (Brisket & Dino Rib Bark Blend — 6.5 QT Batch)",
        "source_row": "Line 34 (Beef Rub)",
        "batch_yield_spec": "6.5 Quarts (~13 lbs / 208 oz — seasons ~52 briskets @ 4 oz/packer)",
        "portion_unit": "4 oz rub per brisket packer",
        "portions_per_batch": 52.0,
        "half_pan_portions": 0.0,
        "linked_menu_items": "Sliced Beef Brisket, Beef Dino Rib, Burnt Ends",
        "ingredients": [
            ("16-Mesh Coarse Black Pepper (2 Quarts)", "2 quarts (~4 lbs)", "US Foods #3184920 16-Mesh Black Pepper", 18.40),
            ("Restaurant Fine Black Pepper (2 Quarts)", "2 quarts (~4 lbs)", "US Foods Restaurant Ground Pepper", 17.60),
            ("Lawry's Seasoned Salt (1 Quart)", "1 quart (~2.5 lbs)", "US Foods Lawry's Seasoned Salt", 5.50),
            ("Morton Kosher Salt (1 Quart)", "1 quart (~2.5 lbs)", "US Foods Kosher Salt", 2.25),
            ("Granulated Garlic (1/2 Quart)", "1/2 quart (~1 lb)", "US Foods Granulated Garlic", 3.85),
        ],
    },
    {
        "category": "🧂 House Pit Rubs & Seasonings",
        "recipe_name": "All-Purpose Pork & Chicken Rub (2.8-Cup Batch)",
        "source_row": "Line 31 (AP Pork & Chkn Rub)",
        "batch_yield_spec": "~2.8 Cups (~22 oz — seasons ~11 rib racks or pork butts @ 2 oz each)",
        "portion_unit": "2 oz rub per butt/rack",
        "portions_per_batch": 11.0,
        "half_pan_portions": 0.0,
        "linked_menu_items": "Pulled Pork, Full/Half Rack Pork Spare Ribs, Smoked Chicken Wings",
        "ingredients": [
            ("Restaurant Black Pepper", "1 cup (~4.5 oz)", "US Foods Black Pepper", 1.35),
            ("Lawry's Seasoned Salt & Brown Sugar", "1/2 cup Lawry's + 1/2 cup brown sugar", "US Foods Lawry's & Sugar", 0.85),
            ("Granulated Garlic, Onion Powder & Chili Powder", "1/4 cup each (3/4 cup total)", "US Foods Spice Rack", 1.15),
            ("Cayenne Pepper & Ground Cumin", "1/2 tbsp each", "US Foods Spice Rack", 0.25),
        ],
    },
    {
        "category": "🧂 House Pit Rubs & Seasonings",
        "recipe_name": "Signature Smoked Paprika BBQ Rub (11-Part Master Ratio)",
        "source_row": "Line 32 (BBQ Rub)",
        "batch_yield_spec": "11 Cups (~88 oz — seasons ~44 rib racks or butts @ 2 oz each)",
        "portion_unit": "2 oz rub per rack/butt",
        "portions_per_batch": 44.0,
        "half_pan_portions": 0.0,
        "linked_menu_items": "Full Rack Pork Spare Ribs, Pulled Pork, Pork Belly Burnt Ends",
        "ingredients": [
            ("16-Mesh Black Pepper & Fine Black Pepper (2.5 Parts)", "2.5 cups", "US Foods Black Pepper", 3.40),
            ("Smoked Paprika & Onion Powder (4 Parts)", "2 cups paprika + 2 cups onion pwd", "US Foods Paprika & Onion Powder", 5.20),
            ("Granulated Garlic & Ground Cumin (2 Parts)", "1 cup garlic + 1 cup cumin", "US Foods Garlic & Cumin", 2.75),
            ("Lawry's Seasoned Salt, Kosher Salt & Cayenne (2.5 Parts)", "1 cup Lawry's + 1 cup salt + 0.5 cup cayenne", "US Foods Salts & Cayenne", 2.15),
        ],
    },
    {
        "category": "🧂 House Pit Rubs & Seasonings",
        "recipe_name": "House Sweet-Savory BBQ Table Seasoning",
        "source_row": "Line 27 (BBQ Seasoning)",
        "batch_yield_spec": "~2.5 Quarts (~80 oz — seasons ~160 fry/side orders @ 0.5 oz)",
        "portion_unit": "0.5 oz fry/side dust",
        "portions_per_batch": 160.0,
        "half_pan_portions": 0.0,
        "linked_menu_items": "Seasoned French Fries, Smoked Corn, Rose Buds",
        "ingredients": [
            ("Base BBQ Seasoning Container", "1 whole container (~64 oz)", "US Foods BBQ Spice Base", 9.60),
            ("White Sugar & Kosher Salt", "1 dip cup sugar + 3 dip cups salt", "US Foods Sugar & Kosher Salt", 1.20),
        ],
    },
    {
        "category": "🧂 House Pit Rubs & Seasonings",
        "recipe_name": "Fiesta Pepper-Garlic Specialty Rub",
        "source_row": "Line 51 (Unknown Recipe 5 - Rub/Seasoning)",
        "batch_yield_spec": "~1.1 Cups (~9 oz — seasons ~9 poultry/taco batches)",
        "portion_unit": "1 oz seasoning",
        "portions_per_batch": 9.0,
        "half_pan_portions": 0.0,
        "linked_menu_items": "Smoked Turkey Breast, Smoked Chicken Wings, Street Tacos",
        "ingredients": [
            ("16-Mesh Coarse Black Pepper", "1/2 cup", "US Foods 16-Mesh Black Pepper", 0.70),
            ("Fiesta Season-It-All & Kosher Salt", "1/4 cup Fiesta + 5 tsp salt", "Fiesta Brand / US Foods", 0.55),
            ("Brown Sugar, Granulated Garlic, Paprika, Onion Pwd, Cumin, Cayenne", "10 tsp blended spices", "US Foods Spice Rack", 0.45),
        ],
    },
    # -------------------------------------------------------------------------
    # 5. SPECIALTY SANDWICHES (1 Recipe from Handwritten Collection)
    # -------------------------------------------------------------------------
    {
        "category": "🥪 Specialty Sandwiches",
        "recipe_name": "Smoked Turkey Club / Bacon Caesar Special",
        "source_row": "Line 37 (Club Sandwich Special)",
        "batch_yield_spec": "1 Single Entrée Sandwich (Floor v3: 6.5–7.0 oz sliced turkey @ 77.8% yield)",
        "portion_unit": "1 sandwich",
        "portions_per_batch": 1.0,
        "half_pan_portions": 0.0,
        "linked_menu_items": "Turkey Bacon Ranch Sandwich, Smoked Turkey Sandwich",
        "ingredients": [
            ("Smoked Turkey Breast (Sliced)", "6.75 oz cooked (2–3 slices, floor v3)", "US Foods #7833213 Turkey Breast (@ 77.8% floor yield)", 1.94),
            ("Smoked Bacon & Cheddar Cheese", "2 strips bacon + 1 slice cheddar", "US Foods Bacon & Cheddar", 0.55),
            ("Fresh Avocado, Romaine Lettuce, Roma Tomato & Caesar Dressing", "Garnish & dressing set", "US Foods Produce & Dressing", 0.55),
            ("Toasted Brioche Bun", "1 bun", "US Foods Brioche Bun", 0.35),
        ],
    },
    # -------------------------------------------------------------------------
    # 6. HOUSE SMOKED SAUSAGE FORMULATIONS (Mild & Jalapeño Cheddar Only)
    # -------------------------------------------------------------------------
    {
        "category": "🌭 House Smoked Sausage Formulations (50-Lb Meat Block)",
        "recipe_name": "Mild Smoked Sausage (Original Texas — 50 lb Meat Block)",
        "source_row": "sausage_calc.js ('mild-sausage') + Floor Audit v3",
        "batch_yield_spec": "~60.0 lbs stuffed (w/ spices, milk & water) -> dried overnight 2-high in flat lugs; 1–3 casing blowouts; link count unverified (~177 net links @ 3.0/lb)",
        "portion_unit": "1 smoked link (~5.33 oz @ 3.0 links/lb; ~177 net links / 60 lb batch)",
        "portions_per_batch": 177.0,
        "half_pan_portions": 0.0,
        "linked_menu_items": "Mild Smoked Sausage (1 lb), Mild Sausage Link, Sausage Sandwich, Two-Step Sandwich",
        "ingredients": [
            ("Lean Beef Base (Brisket Trimmings / Chuck)", "25.5 lbs", "US Foods #6845606 Brisket Trim Recovery", 114.75),
            ("Pork Base (Boston Butt Trimmings)", "16.0 lbs", "US Foods #5396890 Pork Butt Trim", 40.00),
            ("Chilled Hard Fat (Beef/Pork Fatback)", "8.5 lbs", "Brisket Deckle & Trim Fat Recovery", 12.75),
            ("Non-Fat Dry Milk Powder (Binder)", "3.0 cups (~1.2 lbs)", "US Foods Dry Milk Powder", 3.60),
            ("16-Mesh Coarse Black Pepper", "1.5 cups (136.1 g)", "US Foods #3184920 Black Pepper", 2.10),
            ("Pink Curing Salt #1 + Natural Hog Casings + Ice Water", "60 g Cure #1 + 32–35mm hog casings (1–3 blowouts) + water to ~60 lb batch", "US Foods Cure #1 & Natural Casings", 14.30),
        ],
    },
    {
        "category": "🌭 House Smoked Sausage Formulations (50-Lb Meat Block)",
        "recipe_name": "Jalapeño Cheddar Smoked Sausage (50 lb Meat Block)",
        "source_row": "sausage_calc.js ('jalapeno-cheddar') + Floor Audit v3",
        "batch_yield_spec": "~60.0+ lbs stuffed (w/ cheese, jalapeños, spices, milk & water) -> dried overnight 2-high in flat lugs; 1–3 casing blowouts; link count unverified (~178 net links)",
        "portion_unit": "1 smoked link (~5.33 oz @ 3.0 links/lb; ~177 net links / 60 lb batch)",
        "portions_per_batch": 178.0,
        "half_pan_portions": 0.0,
        "linked_menu_items": "Jalapeño Cheddar Sausage (1 lb), Jalapeño Cheddar Sausage Link, Platters",
        "ingredients": [
            ("Lean Beef Base (Brisket Trimmings / Chuck)", "25.5 lbs", "US Foods #6845606 Brisket Trim Recovery", 114.75),
            ("Pork Base (Boston Butt Trimmings)", "16.0 lbs", "US Foods #5396890 Pork Butt Trim", 40.00),
            ("Chilled Hard Fat (Beef/Pork Fatback)", "8.5 lbs", "Brisket Deckle & Trim Fat Recovery", 12.75),
            ("High-Temp Cheddar Cheese Cubes", "5.0 lbs", "US Foods #4373866 Cheddar / High-Temp", 18.50),
            ("Drained & Diced Jalapeños", "8.0 cups (~3.5 lbs drained)", "US Foods #6921415 Jalapeños", 5.25),
            ("Non-Fat Dry Milk Powder (Binder)", "3.0 cups (~1.2 lbs)", "US Foods Dry Milk Powder", 3.60),
            ("16-Mesh Coarse Black Pepper", "1.5 cups (136.1 g)", "US Foods #3184920 Black Pepper", 2.10),
            ("Pink Curing Salt #1 + Natural Hog Casings + Ice Water", "60 g Cure #1 + 32–35mm hog casings (1–3 blowouts) + water", "US Foods Cure #1 & Natural Casings", 15.10),
        ],
    },
]


def build_recipe_cogs_tables() -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """
    Build:
      1. summary_rows: 1 row per recipe (34 Yellow Rose BBQ recipes)
      2. detail_rows: 1 row per ingredient line across all 34 recipes
    """
    summary_rows: List[Dict[str, Any]] = []
    detail_rows: List[Dict[str, Any]] = []

    foil_pan_lid_cost = 1.25  # Deep 1/2 steam pan ($0.76) + flat lid ($0.49)

    for spec in YRBBQ_RECIPES_SPEC:
        cat = spec["category"]
        rname = spec["recipe_name"]
        src = spec["source_row"]
        yield_spec = spec["batch_yield_spec"]
        p_unit = spec["portion_unit"]
        portions = float(spec["portions_per_batch"])
        pan_portions = float(spec["half_pan_portions"])
        linked = spec["linked_menu_items"]
        ing_list = spec["ingredients"]

        batch_cost = round(sum(float(x[3]) for x in ing_list), 2)
        cost_per_portion = round(batch_cost / portions, 2) if portions > 0 else 0.0
        if pan_portions > 0:
            pan_cost = round((cost_per_portion * pan_portions) + foil_pan_lid_cost, 2)
            pan_cost_str = f"{pan_cost:.2f}"
        else:
            pan_cost_str = "N/A"

        math_parts = [f"${float(c):.2f} {ing} ({meas})" for ing, meas, _, c in ing_list]
        math_summary = " + ".join(math_parts)

        summary_rows.append({
            "Recipe_Category": cat,
            "Recipe_Name": rname,
            "Notebook_Source": src,
            "Batch_Yield_Specification": yield_spec,
            "Portion_Unit": p_unit,
            "Portions_Per_Batch": round(portions, 1),
            "Ingredient_Cost_Formula": math_summary,
            "Total_Batch_COGS_USD": batch_cost,
            "Cost_Per_Portion_USD": cost_per_portion,
            "Half_Steam_Pan_COGS_USD": pan_cost_str,
            "Linked_POS_Menu_Items": linked,
        })

        for ing_name, meas, sku_anchor, cost_val in ing_list:
            c_f = round(float(cost_val), 2)
            share_pct = round((c_f / batch_cost) * 100.0, 1) if batch_cost > 0 else 0.0
            detail_rows.append({
                "Recipe_Category": cat,
                "Recipe_Name": rname,
                "Ingredient": ing_name,
                "Recipe_Measurement": meas,
                "US_Foods_MOXE_Anchor": sku_anchor,
                "Ingredient_Cost_USD": c_f,
                "Share_of_Batch_Pct": f"{share_pct:.1f}%",
            })

    return summary_rows, detail_rows


def export_recipe_cogs_csvs() -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    from scripts.csv_security import sanitize_csv_cell
    DATA_DIR.mkdir(exist_ok=True)
    summary_rows, detail_rows = build_recipe_cogs_tables()

    with open(RECIPE_CSV_OUT, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(summary_rows[0].keys()))
        writer.writeheader()
        writer.writerows([{k: sanitize_csv_cell(v) for k, v in r.items()} for r in summary_rows])
    os.chmod(RECIPE_CSV_OUT, 0o600)

    with open(INGREDIENT_CSV_OUT, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(detail_rows[0].keys()))
        writer.writeheader()
        writer.writerows([{k: sanitize_csv_cell(v) for k, v in r.items()} for r in detail_rows])
    os.chmod(INGREDIENT_CSV_OUT, 0o600)

    return summary_rows, detail_rows


if __name__ == "__main__":
    s_rows, d_rows = export_recipe_cogs_csvs()
    print(f"Generated recipe COGS breakdown: {len(s_rows)} recipes, {len(d_rows)} ingredient lines.")
    print(f" - Summary CSV: {RECIPE_CSV_OUT}")
    print(f" - Detail CSV:  {INGREDIENT_CSV_OUT}")
