#!/usr/bin/env python3
"""
Extract Indian food nutrient profiles from INDB.xlsx
to calibrate Ayurvedic nutrient targets by prakriti.
"""

import pandas as pd
from pathlib import Path

INDB_PATH = Path("Dataset/Indian-Nutrient-Databank-INDB--main/INDB.xlsx")

def extract_indb_foods():
    """Extract food nutrient data from INDB.xlsx"""
    if not INDB_PATH.exists():
        print(f"INDB file not found: {INDB_PATH}")
        return pd.DataFrame()

    try:
        print(f"Reading INDB from {INDB_PATH}...")
        df = pd.read_excel(INDB_PATH, sheet_name=0)

        print(f"Shape: {df.shape}")
        print(f"Columns: {list(df.columns)}\n")

        # Display first few rows
        print("First 5 rows:")
        print(df.head())

        return df
    except Exception as e:
        print(f"Error reading INDB: {e}")
        return pd.DataFrame()

def analyze_prakriti_patterns():
    """Analyze which foods suit which prakritis based on INDB data"""
    df = extract_indb_foods()

    if df.empty:
        print("No data extracted from INDB")
        return

    # Find nutrient columns (protein, carbs, fat, fiber)
    nutrient_cols = [col for col in df.columns if any(x in col.lower() for x in ['protein', 'carb', 'fat', 'fiber', 'energy'])]
    print(f"\nNutrient columns found: {nutrient_cols}\n")

if __name__ == "__main__":
    analyze_prakriti_patterns()

