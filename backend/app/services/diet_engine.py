import random
from sqlalchemy.orm import Session
from app.models.food import Food
from app.models.patient import Patient
from app.models.diet_plan import DietPlan, DietPlanVersion
from typing import List, Dict, Optional

class ViruddhaAharaEngine:
    """
    Engine to check for incompatible food combinations (Viruddha Ahara).
    """
    INCOMPATIBLE_PAIRS = [
        {"milk", "fish"},
        {"milk", "salt"},
        {"milk", "sour_fruits"},
        {"honey", "ghee"},  # Equal quantity
        {"honey", "radish"},
        {"yogurt", "hot_drinks"},
        {"eggs", "milk"},
        {"nightshades", "milk"}, # Potatoes, tomatoes, eggplant, peppers -> with milk
        {"banana", "milk"},
        {"lemon", "milk"},
        {"melon", "milk"},
    ]

    @staticmethod
    def check_compatibility(foods: List[Food]) -> List[str]:
        warnings = []
        food_names = {f.name.lower() for f in foods}
        
        # 1. Check Static Incompatible Pairs
        for pair in ViruddhaAharaEngine.INCOMPATIBLE_PAIRS:
            if pair.issubset(food_names):
                warnings.append(f"Incompatible Combination: {', '.join(pair)}")

        # 2. Check Virya (Potency) Conflict
        viryas = [f.virya.lower() for f in foods if f.virya]
        if "hot" in viryas and "cold" in viryas:
            # Simple check: mixed hot and cold potency
            # Refinement: Allow if Vipaka balances, but for MVP flag it.
            warnings.append("Virya Conflict: Mixing Hot and Cold potency foods.")

        # 3. Check Honey + Heat
        if "honey" in food_names:
            # If any food is "Hot" virya or typically served hot (like Tea/Coffee if we had them)
            # For MVP, check if any 'Hot' virya item is present
            if "hot" in viryas:
                 warnings.append("Honey should not be consumed with heating foods or heated.")

        return warnings

class DietGenerator:
    """
    Generates Ayurvedic diet plans based on Patient Prakriti and Attributes.
    """
    def __init__(self, db: Session):
        self.db = db
        self.viruddha_engine = ViruddhaAharaEngine()

    def _get_dosha_balancing_rasas(self, prakriti: str) -> List[str]:
        prakriti = prakriti.lower()
        if "vata" in prakriti:
            return ["Sweet", "Sour", "Salty"]
        elif "pitta" in prakriti:
            return ["Sweet", "Bitter", "Astringent"]
        elif "kapha" in prakriti:
            return ["Pungent", "Bitter", "Astringent"]
        # Dual doshas - simple intersection/union logic for MVP
        # Vata-Pitta -> Sweet is common. 
        if "vata" in prakriti and "pitta" in prakriti:
             return ["Sweet"] 
        return ["Sweet", "Bitter", "Pungent", "Astringent", "Sour", "Salty"]

    def _get_dosha_balancing_virya(self, prakriti: str) -> List[str]:
         prakriti = prakriti.lower()
         if "pitta" in prakriti:
             return ["Cold"]
         elif "vata" in prakriti or "kapha" in prakriti:
             return ["Hot"]
         return ["Hot", "Cold"]

    def generate_plan(self, patient_id: str) -> Dict:
        patient = self.db.query(Patient).filter(Patient.id == patient_id).first()
        if not patient:
            raise ValueError("Patient not found")

        prakriti = patient.prakriti
        if not prakriti:
            raise ValueError("Patient Prakriti is not set. Please update patient profile first.")
            
        target_rasas = self._get_dosha_balancing_rasas(prakriti)
        target_viryas = self._get_dosha_balancing_virya(prakriti)

        # Fetch allowed foods
        # In a real app, this query would be more complex (JSON containment)
        # For MVP, we fetch all and filter in python or basic SQL
        all_foods = self.db.query(Food).all()
        
        allowed_foods = []
        for food in all_foods:
            # 1. Filter by Allergies
            if patient.allergies and food.name in patient.allergies:
                continue
            
            # 2. Filter by Prakriti (Rasa/Virya)
            # attributes are stored as JSON strings list e.g. ["Sweet"]
            # virya is a string
            
            # Check Rasa (Match at least one)
            food_rasas = food.rasa if food.rasa else []
            if not any(r in target_rasas for r in food_rasas):
                continue
                
            # Check Virya (Potency)
            if food.virya and food.virya not in target_viryas:
                continue

            allowed_foods.append(food)

        if not allowed_foods:
            # Fallback if strict filtering leaves nothing
            allowed_foods = all_foods

        # Generate Meals
        breakfast = self._create_meal(allowed_foods, "Breakfast")
        lunch = self._create_meal(allowed_foods, "Lunch")
        dinner = self._create_meal(allowed_foods, "Dinner")
        
        plan = {
            "patient_name": patient.name,
            "prakriti": prakriti,
            "meals": {
                "breakfast": breakfast,
                "lunch": lunch,
                "dinner": dinner
            },
            "viruddha_warnings": []
        }
        
        # Validate Compatibility within meals
        if breakfast['foods']:
           plan['viruddha_warnings'].extend(self.viruddha_engine.check_compatibility(breakfast['foods']))
        if lunch['foods']:
             plan['viruddha_warnings'].extend(self.viruddha_engine.check_compatibility(lunch['foods']))
        if dinner['foods']:
             plan['viruddha_warnings'].extend(self.viruddha_engine.check_compatibility(dinner['foods']))

        # Remove internal 'foods' objects before returning to API
        if 'foods' in breakfast: del breakfast['foods']
        if 'foods' in lunch: del lunch['foods']
        if 'foods' in dinner: del dinner['foods']

        return plan

    def _create_meal(self, foods: List[Food], meal_type: str) -> Dict:
        # Simple random selection for MVP
        # Try to pick 2-3 items
        if not foods:
            return {"items": [], "foods": []}
            
        num_items = random.randint(2, 4)
        selected_foods = random.sample(foods, k=min(num_items, len(foods)))
        
        return {
            "type": meal_type,
            "items": [f.name for f in selected_foods],
            "foods": selected_foods, # Internal use for validation
            "calories": sum(f.calories for f in selected_foods if f.calories),
            "macros": {
                "protein": sum(f.protein for f in selected_foods if f.protein),
                "carbs": sum(f.carbs for f in selected_foods if f.carbs),
                "fats": sum(f.fats for f in selected_foods if f.fats)
            }
        }
