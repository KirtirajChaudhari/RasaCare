#!/usr/bin/env python3
"""
Enrich missing foods with approximate nutrition data for Indian composite dishes.

Sources: NIN Hyderabad (Nutritive Value of Indian Foods), IFCT-2017 recipe data,
CalorieKing India, and Ayurvedic nutrition references. Values are per 100g.

Run:
  python scripts/enrich_missing_nutrition.py           # dry-run
  python scripts/enrich_missing_nutrition.py --commit  # actually update DB
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.database import SessionLocal
from app.models.food import Food

# ───────────────────────────────────────────────
# NUTRITION DATA:  per 100g
# (calories, protein, carbs, fats, fiber)
# Sources: NIN India, IFCT-2017, CalorieKing India
# ───────────────────────────────────────────────

NUTRITION_MAP = {
    # === INDIAN BREADS & STAPLES ===
    "Naan":                (260, 8.0, 45.0, 5.5, 1.8),
    "Idli":                (129, 3.3, 22.2, 2.8, 0.8),
    "Masala Dosa":         (165, 3.3, 19.4, 8.1, 1.2),
    "Appam":               (195, 2.8, 28.0, 8.0, 0.5),
    "Uttapam":             (136, 3.8, 22.0, 3.5, 1.0),
    "Thepla":              (280, 7.0, 35.0, 12.0, 3.5),
    "Jowar Roti":          (290, 7.5, 60.0, 1.8, 4.0),
    "Poha":                (246, 4.2, 45.0, 5.2, 2.0),
    "Upma":                (147, 3.7, 23.0, 4.5, 1.5),
    "Pongal":              (175, 4.5, 24.0, 6.5, 1.2),
    "basmati rice":        (348, 7.5, 76.0, 0.8, 0.8),
    
    # === DALS & CURRIES ===
    "Dal Makhani":         (143, 6.0, 10.5, 8.5, 3.0),
    "Dal Tadka":           (130, 6.5, 14.0, 5.5, 3.5),
    "Palak Dal":           (118, 6.2, 12.0, 5.0, 3.5),
    "Chana Dal":           (106, 5.5, 13.0, 3.5, 4.2),
    "Rasam":               (25,  0.8, 3.5,  0.8, 0.5),
    "Rajma Chawal":        (184, 6.5, 28.0, 5.0, 5.0),
    "Chole Kulche":        (235, 7.0, 33.0, 8.5, 4.5),
    "Chhole Bhature":      (320, 8.0, 35.0, 16.0, 3.5),
    
    # === VEGETABLE CURRIES ===
    "Aloo Gobi":           (95,  2.5, 12.0, 4.5, 2.5),
    "Baingan Bharta":      (80,  2.0, 9.0,  4.0, 3.0),
    "Bhindi Masala":       (90,  2.5, 8.0,  5.5, 3.5),
    "Malai Kofta":         (195, 5.5, 14.0, 13.5, 2.0),
    "Vegetable Korma":     (140, 3.5, 14.0, 8.0, 2.5),
    "Dum Aloo":            (142, 3.0, 17.0, 7.0, 2.0),
    "Avial":               (85,  2.5, 8.0,  5.0, 3.0),
    "Pav Bhaji":           (205, 5.5, 28.0, 8.5, 3.5),
    "Puri Bhaji":          (280, 6.0, 35.0, 13.0, 3.0),
    
    # === NON-VEG CURRIES ===
    "Mutton Curry":        (165, 14.0, 4.0, 10.5, 0.5),
    "Rogan Josh":          (155, 15.0, 3.5, 9.0, 0.8),
    "Chicken Tikka Masala":(145, 13.0, 6.5, 7.5, 0.8),
    "Tandoori Chicken":    (152, 20.5, 2.0, 7.0, 0.3),
    "Vindaloo":            (140, 12.0, 5.5, 8.5, 1.0),
    
    # === RICE DISHES ===
    "Biryani":             (200, 6.5, 28.0, 7.0, 1.5),
    "Kashmiri Pulao":      (205, 4.5, 32.0, 7.0, 1.0),
    "Thali":               (180, 7.0, 25.0, 6.0, 3.0),  # approximate mixed plate
    
    # === SNACKS & STREET FOOD ===
    "Pakora":              (275, 5.5, 25.0, 17.0, 2.0),
    "Samosa Chaat":        (260, 5.0, 30.0, 13.5, 2.5),
    "Vada":                (290, 7.5, 28.0, 16.5, 2.5),
    "Bhel Puri":           (210, 4.5, 30.0, 8.5, 2.0),
    "Sev Puri":            (250, 4.0, 28.0, 14.0, 1.5),
    "Pani Puri":           (185, 3.5, 28.0, 7.0, 1.5),
    "Dahi Puri":           (195, 4.0, 25.0, 8.5, 1.5),
    "Raj Kachori":         (310, 6.5, 32.0, 17.5, 2.5),
    "Misal Pav":           (225, 8.5, 30.0, 8.0, 4.5),
    "Fafda":               (445, 8.0, 42.0, 27.0, 2.0),
    "Dhokla":              (160, 5.0, 22.0, 5.5, 1.5),
    "Handvo":              (180, 5.5, 25.0, 6.5, 2.5),
    "Dal Bati Churma":     (380, 10.0, 48.0, 16.0, 4.0),
    
    # === INDIAN SWEETS/DESSERTS ===
    "Gulab Jamun":         (325, 3.5, 50.0, 12.5, 0.3),
    "Rasgulla":            (186, 5.0, 30.0, 5.5, 0.0),
    "Rasmalai":            (195, 5.5, 25.0, 8.5, 0.0),
    "Jalebi":              (385, 2.5, 62.0, 14.0, 0.2),
    "Mysore Pak":          (445, 5.5, 42.0, 28.0, 0.5),
    "Kheer":               (138, 3.5, 20.0, 5.0, 0.3),
    "Besan Ladoo":         (420, 7.5, 45.0, 23.0, 3.0),
    "Gajar ka Halwa":      (210, 3.0, 30.0, 9.0, 2.0),
    "Sooji ka Halwa":      (310, 4.0, 42.0, 14.0, 1.0),
    "Puran Poli":          (280, 5.5, 45.0, 8.5, 2.5),
    "Shahi Tukda":         (295, 5.0, 38.0, 14.0, 0.5),
    "White Chocolate":     (539, 5.9, 59.2, 32.1, 0.2),
    
    # === DAIRY & BEVERAGES ===
    "Lassi":               (72,  3.0, 10.0, 2.0, 0.0),
    "Chaas":               (18,  0.8, 2.5,  0.5, 0.0),
    "cottage cheese":      (98,  11.1, 3.4, 4.3, 0.0),
    "Raita":               (60,  2.5, 5.0,  3.0, 0.3),
    "Cheddar":             (403, 24.9, 1.3, 33.1, 0.0),
    "Mozzarella":          (280, 22.2, 2.2, 17.1, 0.0),
    "Feta":                (264, 14.2, 4.1, 21.3, 0.0),
    
    # === JUICES & DRINKS ===
    "Aloe Vera Juice":     (8,   0.1, 1.5,  0.0, 0.1),
    "Amla Juice":          (44,  0.9, 10.2, 0.1, 3.4),
    "Karela Juice":        (16,  1.0, 3.7,  0.2, 2.8),
    "cold drinks":         (42,  0.0, 10.6, 0.0, 0.0),
    "sweetened drinks":    (50,  0.0, 12.5, 0.0, 0.0),
    
    # === CONDIMENTS / SPICES ===
    "Chutney":             (68,  1.0, 14.0, 1.0, 1.5),
    "Rock Salt":           (0,   0.0, 0.0,  0.0, 0.0),
    "Black Salt":          (0,   0.0, 0.0,  0.0, 0.0),
    "Salt (Table)":        (0,   0.0, 0.0,  0.0, 0.0),
    "Bay Leaf":            (313, 7.6, 48.7, 8.4, 26.3),
    "Oregano":             (265, 9.0, 68.9, 4.3, 42.5),
    "mint":                (44,  3.3, 8.4,  0.7, 6.8),
    "Cilantro":            (23,  2.1, 3.7,  0.5, 2.8),
    
    # === OILS ===
    "Sunflower Oil":       (884, 0.0, 0.0,  100.0, 0.0),
    "Peanut Oil":          (884, 0.0, 0.0,  100.0, 0.0),
    
    # === FRUITS & MISC ===
    "Blueberry":           (57,  0.7, 14.5, 0.3, 2.4),
    "Cherry":              (63,  1.1, 16.0, 0.2, 2.1),
    "Kiwi":                (61,  1.1, 14.7, 0.5, 3.0),
    "Passion Fruit":       (97,  2.2, 23.4, 0.7, 10.4),
    "citrus":              (47,  0.9, 11.8, 0.1, 2.4),
    "Giloy":               (25,  1.5, 4.0,  0.2, 1.0),  # dried stem estimate
    "Maple Syrup":         (260, 0.0, 67.0, 0.1, 0.0),
    "Agave Nectar":        (310, 0.1, 76.0, 0.5, 0.2),
    
    # === LEGUMES / VEGETABLES ===
    "Kidney Beans":        (127, 8.7, 22.8, 0.5, 6.4),
    "Black-eyed Peas":     (116, 7.7, 20.8, 0.5, 6.5),
    "Soya Chunks":         (345, 52.0, 33.0, 0.5, 13.0),
    "green beans":         (31,  1.8, 7.0,  0.2, 2.7),
    "leafy greens":        (23,  2.9, 3.6,  0.4, 2.1),
    "Bok Choy":            (13,  1.5, 2.2,  0.2, 1.0),
}


def main():
    commit = "--commit" in sys.argv
    db = SessionLocal()
    
    updated = 0
    skipped = 0
    not_found = 0
    already_has = 0
    
    print("--- ENRICH MISSING NUTRITION ---")
    print(f"Mode: {'COMMIT' if commit else 'DRY-RUN'}\n")
    
    for food_name, (cal, prot, carbs, fats, fiber) in NUTRITION_MAP.items():
        food = db.query(Food).filter(Food.name == food_name).first()
        if not food:
            # Try case-insensitive
            food = db.query(Food).filter(Food.name.ilike(food_name)).first()
        
        if not food:
            print(f"  NOT FOUND: {food_name}")
            not_found += 1
            continue
        
        if food.calories and food.calories > 0:
            already_has += 1
            continue
        
        # Update
        food.calories = cal
        food.protein = prot
        food.carbs = carbs
        food.fats = fats
        if fiber > 0 and (not food.fiber or food.fiber == 0):
            food.fiber = fiber
        
        print(f"  UPDATE: {food.name:30} cal={cal:6.0f}  prot={prot:5.1f}  carbs={carbs:5.1f}  fats={fats:5.1f}  fiber={fiber:4.1f}")
        updated += 1
    
    if commit and updated > 0:
        db.commit()
    
    db.close()
    
    total_in_map = len(NUTRITION_MAP)
    print(f"\n--- SUMMARY ---")
    print(f"  Foods in map:       {total_in_map}")
    print(f"  Updated:            {updated}")
    print(f"  Already had data:   {already_has}")
    print(f"  Not found in DB:    {not_found}")
    print(f"  Mode:               {'COMMITTED' if commit else 'DRY-RUN (use --commit)'}")


if __name__ == "__main__":
    main()
