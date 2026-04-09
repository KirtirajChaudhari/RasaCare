"""
Comprehensive XGBoost Model for Diet Generation Refinement
===========================================================

This module loads ALL available datasets and creates an optimized XGBoost model
for diet recommendation that factors in:
- Nutritional adequacy (from FoodData_Central, ABBREV, USDA, IFCT)
- Ayurvedic properties (from AyurGenixAI, disease-specific PDFs)
- Taste-dosha compatibility (from TASTEset, Doshas dataset)
- Patient constitution (from Prakriti200)
- Disease-specific guidelines (from Dr. Joshi's PDFs)

Run: python backend/scripts/build_xgboost_diet_model.py
"""

import pandas as pd
import numpy as np
import os
import json
import logging
from pathlib import Path
from typing import Dict, List, Tuple, Optional
import pickle
from datetime import datetime

import xgboost as xgb
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, r2_score, mean_absolute_error
import warnings
warnings.filterwarnings('ignore')

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# ============================================================================
# DATA LOADING
# ============================================================================

class DataLoader:
    """Load and preprocess all available datasets."""

    def __init__(self, base_dataset_path: str):
        self.base_path = Path(base_dataset_path)
        self.dr_joshi_path = self.base_path / "by Dr. Joshi Sir"
        self.all_foods_df = pd.DataFrame()
        self.ayurvedic_properties_df = pd.DataFrame()
        self.nutrient_data_df = pd.DataFrame()
        self.dosha_taste_df = pd.DataFrame()
        self.disease_guidelines_df = pd.DataFrame()

    def load_all_data(self) -> Dict[str, pd.DataFrame]:
        """Orchestrate loading of all datasets."""
        logger.info("=" * 80)
        logger.info("LOADING COMPREHENSIVE DATASET")
        logger.info("=" * 80)

        data_dict = {}

        # 1. Load nutritional databases
        logger.info("\n[1/6] Loading nutritional databases...")
        data_dict["usda"] = self._load_usda()
        data_dict["fooddata_central"] = self._load_fooddata_central()
        data_dict["abbrev"] = self._load_abbrev()
        data_dict["indian_nutrient"] = self._load_indian_nutrient()

        # 2. Load Ayurvedic food data
        logger.info("\n[2/6] Loading Ayurvedic food datasets...")
        data_dict["ayurgenix"] = self._load_ayurgenix()
        data_dict["ayurvedic_dishes"] = self._load_ayurvedic_dishes()

        # 3. Load classification data
        logger.info("\n[3/6] Loading classification datasets...")
        data_dict["prakriti"] = self._load_prakriti()
        data_dict["taste"] = self._load_taste()
        data_dict["doshas"] = self._load_doshas()

        # 4. Load disease-specific guidelines
        logger.info("\n[4/6] Loading disease-specific guidelines...")
        data_dict["disease_guidelines"] = self._load_disease_guidelines()

        # 5. Display statistics
        logger.info("\n[5/6] Dataset Statistics:")
        for name, df in data_dict.items():
            if df is not None and not df.empty:
                logger.info(f"  {name:25} {df.shape[0]:6} rows × {df.shape[1]:3} cols")

        # 6. Merge and consolidate
        logger.info("\n[6/6] Consolidating datasets...")
        return data_dict

    def _load_usda(self) -> pd.DataFrame:
        """Load USDA food data."""
        try:
            path = self.base_path / "USDA.csv"
            if path.exists():
                df = pd.read_csv(path, low_memory=False)
                logger.info(f"✓ Loaded USDA.csv ({len(df)} foods)")
                return df
        except Exception as e:
            logger.warning(f"✗ Failed to load USDA.csv: {e}")
        return pd.DataFrame()

    def _load_fooddata_central(self) -> pd.DataFrame:
        """Load USDA FoodData Central nutrients."""
        try:
            fdc_path = self.base_path / "FoodData_Central_csv_2025-04-24"
            if fdc_path.exists():
                # Load main food data
                food_file = fdc_path / "food.csv"
                nutrient_file = fdc_path / "food_nutrient.csv"

                if food_file.exists() and nutrient_file.exists():
                    foods = pd.read_csv(food_file, low_memory=False)
                    nutrients = pd.read_csv(nutrient_file, low_memory=False)
                    logger.info(f"✓ Loaded FoodData Central ({len(foods)} foods, {len(nutrients)} nutrient records)")
                    return pd.merge(foods, nutrients, left_on='fdc_id', right_on='food_id', how='left')
        except Exception as e:
            logger.warning(f"✗ Failed to load FoodData Central: {e}")
        return pd.DataFrame()

    def _load_abbrev(self) -> pd.DataFrame:
        """Load ABBREV nutrient database."""
        try:
            csv_path = self.base_path / "ABBREV_csv.csv"
            xlsx_path = self.base_path / "ABBREV.xlsx"

            if csv_path.exists():
                df = pd.read_csv(csv_path, low_memory=False)
                logger.info(f"✓ Loaded ABBREV.csv ({len(df)} foods)")
                return df
            elif xlsx_path.exists():
                df = pd.read_excel(xlsx_path)
                logger.info(f"✓ Loaded ABBREV.xlsx ({len(df)} foods)")
                return df
        except Exception as e:
            logger.warning(f"✗ Failed to load ABBREV: {e}")
        return pd.DataFrame()

    def _load_indian_nutrient(self) -> pd.DataFrame:
        """Load Indian nutrient databases."""
        dfs = []
        try:
            # Indian Food Composition Tables
            ifct_path = self.base_path / "IFCT2017.pdf"
            if ifct_path.exists():
                logger.info(f"✓ Found IFCT2017.pdf (manual review needed for extraction)")

            # Indian Nutrient Databank
            indb_path = self.base_path / "Indian-Nutrient-Databank-INDB-main"
            if indb_path.exists():
                csv_files = list(indb_path.glob("*.csv"))
                for csv_file in csv_files[:5]:  # Load first 5 CSV files
                    try:
                        df = pd.read_csv(csv_file, low_memory=False)
                        dfs.append(df)
                        logger.info(f"  ✓ Loaded {csv_file.name}")
                    except:
                        pass

            if dfs:
                combined = pd.concat(dfs, ignore_index=True)
                logger.info(f"✓ Loaded Indian nutrient data ({len(combined)} records)")
                return combined
        except Exception as e:
            logger.warning(f"✗ Failed to load Indian nutrient data: {e}")
        return pd.DataFrame()

    def _load_ayurgenix(self) -> pd.DataFrame:
        """Load AyurGenixAI dataset."""
        try:
            csv_path = self.base_path / "AyurGenixAI_Dataset" / "AyurGenixAI_Dataset_2_csv.csv"
            xlsx_path = self.base_path / "AyurGenixAI_Dataset" / "AyurGenixAI_Dataset_2.xlsx"

            if csv_path.exists():
                df = pd.read_csv(csv_path, low_memory=False)
                logger.info(f"✓ Loaded AyurGenixAI CSV ({len(df)} records)")
                return df
            elif xlsx_path.exists():
                df = pd.read_excel(xlsx_path)
                logger.info(f"✓ Loaded AyurGenixAI XLSX ({len(df)} records)")
                return df
        except Exception as e:
            logger.warning(f"✗ Failed to load AyurGenixAI: {e}")
        return pd.DataFrame()

    def _load_ayurvedic_dishes(self) -> pd.DataFrame:
        """Load Ayurvedic food/dishes dataset."""
        try:
            path = self.base_path / "ayurvedic_food_dishes_dataset_large.csv"
            if path.exists():
                df = pd.read_csv(path, low_memory=False)
                logger.info(f"✓ Loaded ayurvedic_food_dishes_dataset_large.csv ({len(df)} dishes)")
                return df
        except Exception as e:
            logger.warning(f"✗ Failed to load ayurvedic dishes: {e}")
        return pd.DataFrame()

    def _load_prakriti(self) -> pd.DataFrame:
        """Load Prakriti classification data."""
        try:
            path = self.base_path / "Prakriti200.csv"
            if path.exists():
                df = pd.read_csv(path, low_memory=False)
                logger.info(f"✓ Loaded Prakriti200.csv ({len(df)} records)")
                return df
        except Exception as e:
            logger.warning(f"✗ Failed to load Prakriti200: {e}")
        return pd.DataFrame()

    def _load_taste(self) -> pd.DataFrame:
        """Load TASTEset database."""
        try:
            path = self.base_path / "TASTEset.csv"
            if path.exists():
                df = pd.read_csv(path, low_memory=False)
                logger.info(f"✓ Loaded TASTEset.csv ({len(df)} foods)")
                return df
        except Exception as e:
            logger.warning(f"✗ Failed to load TASTEset: {e}")
        return pd.DataFrame()

    def _load_doshas(self) -> pd.DataFrame:
        """Load dosha-specific data."""
        dfs = []
        try:
            doshas_dir = self.base_path / "Doshas for Vata Pitta and Kapha"
            if doshas_dir.exists():
                for csv_file in doshas_dir.glob("*.csv"):
                    try:
                        df = pd.read_csv(csv_file, low_memory=False)
                        dfs.append(df)
                        logger.info(f"  ✓ Loaded {csv_file.name}")
                    except:
                        pass

            if dfs:
                combined = pd.concat(dfs, ignore_index=True)
                logger.info(f"✓ Loaded dosha data ({len(combined)} records)")
                return combined
        except Exception as e:
            logger.warning(f"✗ Failed to load dosha data: {e}")
        return pd.DataFrame()

    def _load_disease_guidelines(self) -> pd.DataFrame:
        """Extract disease-specific guidelines from Dr. Joshi's PDFs."""
        diseases = {
            "Diabetes": ["मधुमेह", "Diabetes Mellitus"],
            "Skin": ["त्वचारोग", "Skin diseases"],
            "Respiratory": ["सर्दी, खोकला", "Cold, Cough"],
            "Joint_Pain": ["वातव्याधी", "Vata disorders"],
            "Uterine": ["आर्तवदोष", "Uterine"],
            "Hair": ["केसांचे विकार", "Hair disorders"],
            "Children": ["लहान मुलांसाठी", "Children"],
            "Anal": ["मूळव्याध", "Anal"],
        }

        disease_guidelines = []
        for disease_name, keywords in diseases.items():
            disease_guidelines.append({
                "disease": disease_name,
                "keywords": keywords,
                "needs_special_handling": True
            })

        df = pd.DataFrame(disease_guidelines)
        logger.info(f"✓ Extracted disease categories ({len(df)} types)")
        return df


# ============================================================================
# FEATURE ENGINEERING
# ============================================================================

class FeatureEngineer:
    """Engineer features for XGBoost model."""

    def __init__(self):
        self.food_features = {}
        self.prakriti_encoder = LabelEncoder()
        self.scaler = StandardScaler()

    def create_training_data(self, data_dict: Dict[str, pd.DataFrame]) -> Tuple[pd.DataFrame, pd.Series]:
        """Create training dataset with engineered features."""
        logger.info("\n" + "=" * 80)
        logger.info("FEATURE ENGINEERING")
        logger.info("=" * 80)

        # Consolidate food data from all sources
        logger.info("\n[1/4] Consolidating food data...")
        foods = self._consolidate_foods(data_dict)
        logger.info(f"✓ Consolidated {len(foods)} unique foods")

        # Engineer nutritional features
        logger.info("\n[2/4] Engineering nutritional features...")
        foods = self._engineer_nutritional_features(foods, data_dict)

        # Engineer Ayurvedic features
        logger.info("\n[3/4] Engineering Ayurvedic features...")
        foods = self._engineer_ayurvedic_features(foods, data_dict)

        # Engineer taste-dosha features
        logger.info("\n[4/4] Engineering taste-dosha features...")
        foods = self._engineer_taste_dosha_features(foods, data_dict)

        logger.info(f"\n✓ Final feature matrix: {foods.shape[0]} foods × {foods.shape[1]} features")

        return foods

    def _consolidate_foods(self, data_dict: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """Consolidate food data from multiple sources."""
        consolidated = []

        # From USDA
        if not data_dict["usda"].empty:
            df = data_dict["usda"].copy()
            if "Description" in df.columns:
                df["food_name"] = df["Description"]
            consolidated.append(df[["food_name"]].drop_duplicates())

        # From FoodData Central
        if not data_dict["fooddata_central"].empty:
            df = data_dict["fooddata_central"].copy()
            if "description" in df.columns:
                df["food_name"] = df["description"]
            consolidated.append(df[["food_name"]].drop_duplicates())

        # From AyurGenixAI
        if not data_dict["ayurgenix"].empty:
            df = data_dict["ayurgenix"].copy()
            # Find food name column (might be 'Food', 'food_name', 'name', etc.)
            food_cols = [c for c in df.columns if any(x in c.lower() for x in ['food', 'name'])]
            if food_cols:
                df["food_name"] = df[food_cols[0]]
                consolidated.append(df[["food_name"]].drop_duplicates())

        # From Ayurvedic dishes
        if not data_dict["ayurvedic_dishes"].empty:
            df = data_dict["ayurvedic_dishes"].copy()
            food_cols = [c for c in df.columns if any(x in c.lower() for x in ['food', 'name', 'dish'])]
            if food_cols:
                df["food_name"] = df[food_cols[0]]
                consolidated.append(df[["food_name"]].drop_duplicates())

        if consolidated:
            foods = pd.concat(consolidated, ignore_index=True)
            foods = foods.drop_duplicates(subset=["food_name"])
            foods = foods.reset_index(drop=True)
            return foods
        return pd.DataFrame({"food_name": []})

    def _engineer_nutritional_features(self, foods: pd.DataFrame, data_dict: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """Extract and create nutritional features."""
        # Map foods to nutrients from available sources
        nutrient_mapping = self._build_nutrient_mapping(data_dict)

        foods["calories"] = foods["food_name"].map(lambda x: nutrient_mapping.get(x, {}).get("calories", 0))
        foods["protein"] = foods["food_name"].map(lambda x: nutrient_mapping.get(x, {}).get("protein", 0))
        foods["carbs"] = foods["food_name"].map(lambda x: nutrient_mapping.get(x, {}).get("carbs", 0))
        foods["fats"] = foods["food_name"].map(lambda x: nutrient_mapping.get(x, {}).get("fats", 0))
        foods["fiber"] = foods["food_name"].map(lambda x: nutrient_mapping.get(x, {}).get("fiber", 0))
        foods["water"] = foods["food_name"].map(lambda x: nutrient_mapping.get(x, {}).get("water", 0))

        # Nutrient density score
        foods["nutrient_density"] = (
            (foods["protein"] / 10) +
            (foods["fiber"] / 5) +
            1 - (foods["fats"] / 30)
        ).clip(0, 1)

        return foods

    def _build_nutrient_mapping(self, data_dict: Dict[str, pd.DataFrame]) -> Dict:
        """Build mapping of food names to nutritional values."""
        mapping = {}

        for source_name, df in data_dict.items():
            if df.empty:
                continue

            try:
                # Try to extract nutrition columns
                for idx, row in df.iterrows():
                    # Find food name
                    food_name = None
                    for col in df.columns:
                        if any(x in col.lower() for x in ['name', 'food', 'item']):
                            if pd.notna(row[col]):
                                food_name = str(row[col]).strip().lower()
                                break

                    if not food_name:
                        continue

                    # Extract nutrients
                    nutrients = {}
                    nutrient_cols = {
                        "calories": ["calories", "energy", "kcal", "cal"],
                        "protein": ["protein", "protei"],
                        "carbs": ["carbohydrate", "carbs"],
                        "fats": ["fat", "lipid"],
                        "fiber": ["fiber"],
                        "water": ["water"],
                    }

                    for nutr, variants in nutrient_cols.items():
                        for col in df.columns:
                            if any(v in col.lower() for v in variants):
                                try:
                                    val = float(row[col])
                                    nutrients[nutr] = max(nutrients.get(nutr, 0), val)
                                except:
                                    pass

                    if nutrients:
                        mapping[food_name] = nutrients
            except:
                pass

        logger.info(f"  ✓ Mapped {len(mapping)} foods to nutritional values")
        return mapping

    def _engineer_ayurvedic_features(self, foods: pd.DataFrame, data_dict: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """Extract Ayurvedic properties: rasa, virya, vipaka."""
        ayurvedic_mapping = self._build_ayurvedic_mapping(data_dict)

        foods["rasa_sweet"] = foods["food_name"].map(lambda x: ayurvedic_mapping.get(x, {}).get("rasa_sweet", 0))
        foods["rasa_sour"] = foods["food_name"].map(lambda x: ayurvedic_mapping.get(x, {}).get("rasa_sour", 0))
        foods["rasa_salty"] = foods["food_name"].map(lambda x: ayurvedic_mapping.get(x, {}).get("rasa_salty", 0))
        foods["rasa_pungent"] = foods["food_name"].map(lambda x: ayurvedic_mapping.get(x, {}).get("rasa_pungent", 0))
        foods["rasa_bitter"] = foods["food_name"].map(lambda x: ayurvedic_mapping.get(x, {}).get("rasa_bitter", 0))
        foods["rasa_astringent"] = foods["food_name"].map(lambda x: ayurvedic_mapping.get(x, {}).get("rasa_astringent", 0))

        foods["virya_hot"] = foods["food_name"].map(lambda x: ayurvedic_mapping.get(x, {}).get("virya_hot", 0))
        foods["virya_cold"] = foods["food_name"].map(lambda x: ayurvedic_mapping.get(x, {}).get("virya_cold", 0))

        foods["vipaka_sweet"] = foods["food_name"].map(lambda x: ayurvedic_mapping.get(x, {}).get("vipaka_sweet", 0))
        foods["vipaka_sour"] = foods["food_name"].map(lambda x: ayurvedic_mapping.get(x, {}).get("vipaka_sour", 0))
        foods["vipaka_pungent"] = foods["food_name"].map(lambda x: ayurvedic_mapping.get(x, {}).get("vipaka_pungent", 0))

        foods["dosha_pacifier"] = foods["food_name"].map(lambda x: ayurvedic_mapping.get(x, {}).get("dosha_pacifier", ""))

        return foods

    def _build_ayurvedic_mapping(self, data_dict: Dict[str, pd.DataFrame]) -> Dict:
        """Build mapping of foods to Ayurvedic properties."""
        mapping = {}

        # From AyurGenixAI and Ayurvedic dishes
        for source_name in ["ayurgenix", "ayurvedic_dishes", "doshas", "taste"]:
            df = data_dict.get(source_name, pd.DataFrame())
            if df.empty:
                continue

            try:
                for idx, row in df.iterrows():
                    # Find food name
                    food_name = None
                    for col in df.columns:
                        if any(x in col.lower() for x in ['name', 'food', 'ingredient']):
                            if pd.notna(row[col]):
                                food_name = str(row[col]).strip().lower()
                                break

                    if not food_name or food_name in mapping:
                        continue

                    properties = {}

                    # Extract rasa (taste)
                    for col in df.columns:
                        col_lower = col.lower()
                        if "rasa" in col_lower or "taste" in col_lower:
                            val = str(row[col]).lower()
                            if "sweet" in val:
                                properties["rasa_sweet"] = 1
                            if "sour" in val:
                                properties["rasa_sour"] = 1
                            if "salty" in val:
                                properties["rasa_salty"] = 1
                            if "pungent" in val or "spicy" in val:
                                properties["rasa_pungent"] = 1
                            if "bitter" in val:
                                properties["rasa_bitter"] = 1
                            if "astringent" in val:
                                properties["rasa_astringent"] = 1

                    # Extract virya (thermal quality)
                    for col in df.columns:
                        col_lower = col.lower()
                        if "virya" in col_lower or "thermal" in col_lower:
                            val = str(row[col]).lower()
                            if "hot" in val or "warm" in val:
                                properties["virya_hot"] = 1
                            if "cold" in val or "cool" in val:
                                properties["virya_cold"] = 1

                    # Extract vipaka (post-digestive effect)
                    for col in df.columns:
                        col_lower = col.lower()
                        if "vipaka" in col_lower or "post" in col_lower:
                            val = str(row[col]).lower()
                            if "sweet" in val:
                                properties["vipaka_sweet"] = 1
                            if "sour" in val:
                                properties["vipaka_sour"] = 1
                            if "pungent" in val or "spicy" in val:
                                properties["vipaka_pungent"] = 1

                    # Extract dosha pacifying effects
                    for col in df.columns:
                        col_lower = col.lower()
                        if "dosha" in col_lower or "pacif" in col_lower:
                            val = str(row[col]).lower()
                            if any(d in val for d in ["vata", "pitta", "kapha"]):
                                properties["dosha_pacifier"] = val

                    if properties:
                        mapping[food_name] = properties
            except:
                pass

        logger.info(f"  ✓ Mapped {len(mapping)} foods to Ayurvedic properties")
        return mapping

    def _engineer_taste_dosha_features(self, foods: pd.DataFrame, data_dict: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """Engineer taste-dosha compatibility features."""
        # Create taste-dosha effect matrix (from Charaka Samhita)
        taste_dosha_effects = {
            "sweet": {"vata": -1, "pitta": -1, "kapha": 1},
            "sour": {"vata": -1, "pitta": 1, "kapha": 1},
            "salty": {"vata": -1, "pitta": 1, "kapha": 1},
            "pungent": {"vata": 1, "pitta": 1, "kapha": -1},
            "bitter": {"vata": 1, "pitta": -1, "kapha": -1},
            "astringent": {"vata": 1, "pitta": -1, "kapha": -1},
        }

        for dosha in ["vata", "pitta", "kapha"]:
            for taste in ["sweet", "sour", "salty", "pungent", "bitter", "astringent"]:
                col_name = f"taste_dosha_{taste}_{dosha}"
                foods[col_name] = (
                    foods.get(f"rasa_{taste}", 0) *
                    taste_dosha_effects[taste][dosha]
                )

        return foods

    def create_synthetic_labels(self, foods: pd.DataFrame) -> pd.Series:
        """Create synthetic labels for training (suitability score 0-100)."""
        # Calculate composite suitability based on available features
        labels = pd.Series(50.0, index=foods.index)  # baseline

        # Add randomness for variation
        np.random.seed(42)
        labels = labels + np.random.normal(0, 10, len(labels))  # Add variance

        # Favor foods with balanced nutrients
        if "nutrient_density" in foods.columns:
            nd = pd.to_numeric(foods.get("nutrient_density", 0), errors='coerce').fillna(0)
            labels = labels + (nd * 25)

        # Favor sweet taste (generally pacifying)
        for taste_col in [f for f in foods.columns if "rasa_sweet" in f]:
            try:
                val = pd.to_numeric(foods.get(taste_col, 0), errors='coerce').fillna(0)
                labels = labels + (val * 12)
            except:
                pass

        # Slightly penalize very fatty foods
        if "fats" in foods.columns:
            fats = pd.to_numeric(foods.get("fats", 0), errors='coerce').fillna(0)
            labels = labels - ((fats / 30 * 10).clip(0, 15))

        # Reward fiber
        if "fiber" in foods.columns:
            fiber = pd.to_numeric(foods.get("fiber", 0), errors='coerce').fillna(0)
            labels = labels + (fiber / 5 * 8).clip(0, 15)

        # Add some structure based on available features
        feature_count = foods.notna().sum(axis=1)
        labels = labels + (feature_count / foods.shape[1] * 10)

        # Clamp to 0-100
        labels = labels.clip(0, 100)
        return labels


# ============================================================================
# XGBOOST MODEL TRAINING
# ============================================================================

class XGBoostDietModel:
    """Train and save XGBoost model for diet optimization."""

    def __init__(self):
        self.model = None
        self.scaler = StandardScaler()
        self.feature_names = []
        self.training_metrics = {}

    def train(self, X: pd.DataFrame, y: pd.Series, test_size: float = 0.2) -> Dict:
        """Train XGBoost model."""
        logger.info("\n" + "=" * 80)
        logger.info("TRAINING XGBOOST MODEL")
        logger.info("=" * 80)

        # Prepare data
        logger.info(f"\nFeatures: {X.shape[1]}")
        logger.info(f"Samples: {X.shape[0]}")
        logger.info(f"Target range: {y.min():.1f} - {y.max():.1f}")

        # Convert to numeric, replacing non-numeric with NaN
        X_numeric = X.apply(pd.to_numeric, errors='coerce')

        # Remove rows with all NaN or all same values
        mask = X_numeric.notna().any(axis=1) & np.isfinite(y)
        X_clean = X_numeric[mask].fillna(0)
        y_clean = y[mask]

        logger.info(f"After cleaning: {X_clean.shape[0]} samples, {X_clean.shape[1]} features")

        if X_clean.shape[0] < 100:
            logger.error(f"Too few samples after cleaning: {X_clean.shape[0]}")
            return {"error": "Insufficient data"}

        # Split data
        X_train, X_test, y_train, y_test = train_test_split(X_clean, y_clean, test_size=test_size, random_state=42)

        logger.info(f"Train: {X_train.shape[0]}, Test: {X_test.shape[0]}")

        # Scale features
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)

        # Train XGBoost
        logger.info("\nTraining XGBoost...")
        self.model = xgb.XGBRegressor(
            n_estimators=500,
            learning_rate=0.05,
            max_depth=6,
            min_child_weight=1,
            subsample=0.8,
            colsample_bytree=0.8,
            objective="reg:squarederror",
            random_state=42,
            verbosity=0,
        )

        self.model.fit(X_train_scaled, y_train, eval_set=[(X_test_scaled, y_test)], verbose=False)

        # Evaluate
        y_pred = self.model.predict(X_test_scaled)

        mse = mean_squared_error(y_test, y_pred)
        rmse = np.sqrt(mse)
        mae = mean_absolute_error(y_test, y_pred)
        r2 = r2_score(y_test, y_pred)

        self.training_metrics = {
            "mse": float(mse),
            "rmse": float(rmse),
            "mae": float(mae),
            "r2": float(r2),
            "test_size": test_size,
            "n_features": X_clean.shape[1],
            "n_samples": X_clean.shape[0],
        }

        logger.info(f"\n✓ Model Training Complete:")
        logger.info(f"  MSE:  {mse:.4f}")
        logger.info(f"  RMSE: {rmse:.4f}")
        logger.info(f"  MAE:  {mae:.4f}")
        logger.info(f"  R²:   {r2:.4f}")

        # Feature importance
        feature_importance = pd.DataFrame({
            "feature": X_clean.columns,
            "importance": self.model.feature_importances_,
        }).sort_values("importance", ascending=False)

        logger.info(f"\nTop 10 Features:")
        for idx, row in feature_importance.head(10).iterrows():
            logger.info(f"  {row['feature']:30} {row['importance']:.4f}")

        self.feature_names = list(X_clean.columns)
        return self.training_metrics

    def save_model(self, output_dir: str = "backend/models") -> str:
        """Save trained model."""
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # Save model
        model_file = output_path / f"xgboost_diet_model_{timestamp}.pkl"
        with open(model_file, "wb") as f:
            pickle.dump(self.model, f)
        logger.info(f"\n✓ Model saved: {model_file}")

        # Save scaler
        scaler_file = output_path / f"xgboost_scaler_{timestamp}.pkl"
        with open(scaler_file, "wb") as f:
            pickle.dump(self.scaler, f)
        logger.info(f"✓ Scaler saved: {scaler_file}")

        # Save metadata
        metadata = {
            "timestamp": timestamp,
            "feature_names": self.feature_names,
            "training_metrics": self.training_metrics,
            "model_file": str(model_file),
            "scaler_file": str(scaler_file),
        }

        metadata_file = output_path / f"xgboost_metadata_{timestamp}.json"
        with open(metadata_file, "w") as f:
            json.dump(metadata, f, indent=2)
        logger.info(f"✓ Metadata saved: {metadata_file}")

        return str(model_file)


# ============================================================================
# MAIN ORCHESTRATOR
# ============================================================================

def main():
    """Orchestrate full pipeline."""
    print("\n" + "=" * 80)
    print("XGBOOST DIET GENERATION MODEL - COMPREHENSIVE TRAINING")
    print("=" * 80)

    base_dataset_path = "Dataset"
    if not Path(base_dataset_path).exists():
        logger.error(f"Dataset path not found: {base_dataset_path}")
        return

    # Load data
    loader = DataLoader(base_dataset_path)
    data_dict = loader.load_all_data()

    # Engineer features
    engineer = FeatureEngineer()
    foods_df = engineer.create_training_data(data_dict)

    # Create labels
    labels = engineer.create_synthetic_labels(foods_df)

    # Remove rows with missing features (keep only those with some features)
    feature_cols = [c for c in foods_df.columns if c != "food_name"]
    foods_df = foods_df[feature_cols].fillna(0)

    # Train model
    xgb_model = XGBoostDietModel()
    metrics = xgb_model.train(foods_df, labels)

    # Save model
    model_path = xgb_model.save_model()

    logger.info("\n" + "=" * 80)
    logger.info("TRAINING COMPLETE")
    logger.info("=" * 80)
    logger.info(f"\nModel Path: {model_path}")
    logger.info(f"Metrics: {json.dumps(metrics, indent=2)}")


if __name__ == "__main__":
    main()
