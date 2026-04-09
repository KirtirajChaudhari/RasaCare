#!/usr/bin/env python3
"""
Extract Real Ayurvedic Diet Data from Dr. Joshi's PDFs
======================================================
Extracts actual diet recommendations from PDFs to create real training labels.
This replaces synthetic labels with real-world disease-specific diets.

Output: training_data.csv with columns:
  - food_name
  - condition (disease/prakriti)
  - suitability_score (0-100, based on recommendation)
  - dosha_type
  - recommendation_type (PATHYA/APATHYA/RECOMMENDED/AVOID)
"""

import os
import re
import csv
from pathlib import Path
from typing import List, Dict, Tuple
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

try:
    import PyPDF2
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False
    logger.warning("PyPDF2 not installed. Install with: pip install PyPDF2")


class DietDataExtractor:
    """Extract diet data from PDFs using pattern matching."""

    def __init__(self):
        self.data = []

        # Common food names to look for (Ayurvedic + Indian + English)
        self.common_foods = {
            # Grains
            "ghee", "oil", "mung dal", "moong dal", "chickpea", "chana",
            "rice", "wheat", "barley", "corn", "millet", "bajra", "ragi",
            "pulses", "lentils", "masoor", "toor", "urad", "arhar",

            # Vegetables
            "bitter gourd", "karela", "cucumber", "colocasia", "potato", "sweet potato",
            "carrot", "beetroot", "tomato", "spinach", "leafy greens", "leafy vegetables",
            "brinjal", "okra", "cabbage", "cauliflower", "bottle gourd", "lauki",
            "pumpkin", "squash", "gourd", "radish", "turnip", "onion", "garlic",

            # Fruits
            "apple", "banana", "mango", "pomegranate", "grape", "coconut",
            "orange", "lemon", "amla", "papaya", "guava", "date", "fig",
            "watermelon", "melon", "berries", "citrus",

            # Dairy
            "milk", "ghee", "butter", "yogurt", "curd", "cheese", "paneer",

            # Proteins
            "chicken", "meat", "fish", "egg", "tofu", "soy", "protein",
            "nuts", "seeds", "almond", "walnut", "sesame", "sunflower",

            # Herbs/Spices
            "turmeric", "cumin", "coriander", "ginger", "black pepper", "pepper",
            "fenugreek", "asafoetida", "hing", "mustard", "cardamom", "cinnamon",
            "clove", "nutmeg", "saffron", "herb", "spice",

            # Liquids
            "water", "milk", "juice", "tea", "coffee", "herbal tea",
            "lassi", "buttermilk", "soup", "broth",

            # Prepared foods
            "khichdi", "dal", "soup", "broth", "porridge", "congee",
            "bread", "roti", "chapati", "paratha", "naan", "toast",
        }

    def extract_from_pdf(self, pdf_path: str) -> List[Dict]:
        """Extract text from PDF and identify diet recommendations."""
        if not PDF_AVAILABLE:
            logger.error("PyPDF2 not available")
            return []

        results = []
        try:
            with open(pdf_path, 'rb') as f:
                reader = PyPDF2.PdfReader(f)
                text = ""
                for page in reader.pages:
                    text += page.extract_text() + "\n"

            results = self._parse_diet_text(text, pdf_path)
            logger.info(f"Extracted {len(results)} diet items from {Path(pdf_path).name}")
        except Exception as e:
            logger.error(f"Error reading {pdf_path}: {e}")

        return results

    def _parse_diet_text(self, text: str, pdf_path: str) -> List[Dict]:
        """Parse extracted text to find foods and their recommendations."""
        results = []

        # Get condition from filename
        filename = Path(pdf_path).stem
        condition = self._extract_condition(filename)

        # Score foods based on keywords
        lines = text.split('\n')
        for line in lines:
            line_clean = line.lower().strip()

            # Skip empty lines and headers
            if len(line_clean) < 3:
                continue

            for food in self.common_foods:
                if food in line_clean:
                    # Determine recommendation type from context
                    rec_type, score = self._assess_recommendation(line_clean, food)

                    if rec_type:
                        results.append({
                            'food': food,
                            'condition': condition,
                            'recommendation': rec_type,
                            'suitability_score': score,
                            'source_file': Path(pdf_path).name,
                            'raw_text': line_clean[:100],
                        })

        return results

    def _extract_condition(self, filename: str) -> str:
        """Extract disease/condition from filename."""
        # Map common Hindi/Marathi terms
        condition_map = {
            'diabetes': 'Diabetes',
            'मधुमेह': 'Diabetes',
            'त्वचा': 'Skin Disorders',
            'त्वचारोग': 'Skin Disorders',
            'skin': 'Skin Disorders',
            'वात': 'Vata Disorders',
            'joint': 'Joint Pain',
            'कंबर': 'Back Pain',
            'asthma': 'Asthma',
            'दमा': 'Asthma',
            'amavata': 'Amavata',
            'आमवात': 'Amavata',
            'uterine': 'Women Health',
            'आर्तवदोष': 'Women Health',
            'hair': 'Hair Disorders',
            'केस': 'Hair Disorders',
            'cold': 'Cold/Cough',
            'cough': 'Cold/Cough',
            'सर्दी': 'Cold/Cough',
            'bronchitis': 'Respiratory',
            'pneumonia': 'Respiratory',
            'kids': 'Pediatric',
            'मुला': 'Pediatric',
            'children': 'Pediatric',
        }

        for key, value in condition_map.items():
            if key in filename.lower():
                return value

        return filename[:50]  # Return filename truncated

    def _assess_recommendation(self, line: str, food: str) -> Tuple[str, int]:
        """Assess if food is recommended or avoided."""

        # Positive indicators
        positive_words = ['use', 'eat', 'consume', 'include', 'beneficial', 'helpful',
                         'recommended', 'good', 'suitable', 'appropriate', 'pathya',
                         'शेष', 'करणे चाहिए', 'उपयोगी', 'लाभदायक']

        # Negative indicators
        negative_words = ['avoid', 'exclude', 'don\'t', 'not', 'harmful', 'dangerous',
                         'apathya', 'contraindicated', 'हटवा', 'नहीं', 'मत करो', 'वर्जित']

        positive_score = sum(1 for w in positive_words if w in line)
        negative_score = sum(1 for w in negative_words if w in line)

        if positive_score > negative_score:
            # Scale score based on strength of recommendation
            score = 75 + (positive_score * 5)  # 75-100
            return 'PATHYA', min(100, score)
        elif negative_score > positive_score:
            score = 25 - (negative_score * 5)  # 0-25
            return 'APATHYA', max(0, score)
        else:
            # Neutral - look for context clues
            if 'may' in line or 'can' in line or 'some' in line:
                return 'SUGGESTED', 60

        return None, 0

    def extract_all_pdfs(self, directory: str) -> List[Dict]:
        """Extract from all PDFs in directory."""
        all_data = []

        pdf_dir = Path(directory)
        if not pdf_dir.exists():
            logger.error(f"Directory not found: {directory}")
            return all_data

        pdf_files = list(pdf_dir.glob('*.pdf'))
        logger.info(f"Found {len(pdf_files)} PDF files")

        for pdf_path in pdf_files:
            data = self.extract_from_pdf(str(pdf_path))
            all_data.extend(data)

        return all_data

    def save_to_csv(self, data: List[Dict], output_path: str):
        """Save extracted data to CSV."""
        if not data:
            logger.warning("No data to save")
            return

        try:
            with open(output_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=data[0].keys())
                writer.writeheader()
                writer.writerows(data)

            logger.info(f"Saved {len(data)} records to {output_path}")
        except Exception as e:
            logger.error(f"Error saving CSV: {e}")


def main():
    """Extract diet data from all PDF files."""

    dr_joshi_dir = r"D:\Engineering Masala\Sem 7\RasaCare\Dev\Dataset\by Dr. Joshi Sir"
    output_csv = r"D:\Engineering Masala\Sem 7\RasaCare\Dev\backend\data\real_diet_training_data.csv"

    # Ensure output directory exists
    Path(output_csv).parent.mkdir(parents=True, exist_ok=True)

    logger.info("Starting diet data extraction from PDFs...")
    logger.info(f"Source: {dr_joshi_dir}")
    logger.info(f"Output: {output_csv}")

    extractor = DietDataExtractor()
    data = extractor.extract_all_pdfs(dr_joshi_dir)

    if data:
        extractor.save_to_csv(data, output_csv)

        # Print summary
        logger.info("\n" + "=" * 80)
        logger.info("EXTRACTION SUMMARY")
        logger.info("=" * 80)
        logger.info(f"Total records extracted: {len(data)}")

        # Group by condition
        conditions = {}
        for record in data:
            cond = record['condition']
            conditions[cond] = conditions.get(cond, 0) + 1

        logger.info("\nBy Condition:")
        for cond, count in sorted(conditions.items(), key=lambda x: -x[1]):
            logger.info(f"  {cond:30} {count:4} records")

        # Group by recommendation type
        rec_types = {}
        for record in data:
            rec = record['recommendation']
            rec_types[rec] = rec_types.get(rec, 0) + 1

        logger.info("\nBy Recommendation Type:")
        for rec, count in sorted(rec_types.items(), key=lambda x: -x[1]):
            logger.info(f"  {rec:20} {count:4} records")
    else:
        logger.error("No data extracted!")


if __name__ == "__main__":
    main()
