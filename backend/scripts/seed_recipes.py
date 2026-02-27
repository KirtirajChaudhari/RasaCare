"""
seed_recipes.py
===============
Comprehensive seeding of the `recipes` table from three data sources:

1. Classical Ayurvedic Therapeutic Preparations (hard-coded, traditional sources)
2. AyurGenixAI Dataset  — disease-specific Ayurvedic formulations
   File: Dataset/AyurGenixAI_Dataset/AyurGenixAI_Dataset_2_csv.csv
3. Ayurvedic Food Dishes Dataset (Kaggle)
   File: Dataset/smtg from kaggle/ayurvedic_food_dishes_dataset_large.csv

Run from the DEV root:
    (.venv) python backend/scripts/seed_recipes.py

Or from backend/ dir:
    (.venv) python scripts/seed_recipes.py
"""

import asyncio
import csv
import logging
import re
import sys
from pathlib import Path

# ── Path bootstrap ─────────────────────────────────────────────────────────────
BACKEND_ROOT = Path(__file__).resolve().parents[1]
DEV_ROOT     = BACKEND_ROOT.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from sqlalchemy import select
from app.database_async import AsyncSessionLocal
from app.models.recipe import Recipe

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("seed_recipes")

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 1.  CLASSICAL PREPARATIONS  (traditional sources + AYUSH)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

CLASSICAL_RECIPES: list[dict] = [
    {
        "name": "Tridosha Khichdi",
        "recipe_type": "Meal",
        "dosha_indicated": ["Vata", "Pitta", "Kapha"],
        "herbs_used": ["Ginger", "Turmeric", "Asafoetida (Hing)", "Cumin"],
        "ingredients": [
            "½ cup split yellow moong dal",
            "½ cup basmati rice",
            "1 tbsp ghee",
            "½ tsp turmeric",
            "1 tsp cumin seeds",
            "½ tsp fresh grated ginger",
            "Pinch of asafoetida (hing)",
            "Rock salt to taste",
            "4 cups water",
        ],
        "method": (
            "Wash rice and dal together. Heat ghee, add cumin and let it splutter. "
            "Add hing, ginger, turmeric. Add rice-dal mix, water and salt. "
            "Cover and cook on low flame for 25–30 min until soft."
        ),
        "benefits": (
            "The classical Ayurvedic one-pot meal. Easy to digest, restores the digestive "
            "fire (Agni), and pacifies all three doshas. Ideal during illness, seasonal "
            "transition, or detox."
        ),
        "prep_time": "35 min",
        "serves": "2",
        "source": "Traditional/AYUSH",
        "disease_context": ["Indigestion", "Post-illness recovery", "Detox"],
        "rasa": "Madhura",
        "virya": "Ushna",
        "vipaka": "Madhura",
    },
    {
        "name": "Haldi Doodh (Golden Milk)",
        "recipe_type": "Beverage",
        "dosha_indicated": ["Vata", "Kapha"],
        "herbs_used": ["Turmeric", "Ashwagandha", "Ginger", "Cardamom"],
        "ingredients": [
            "1 cup full-fat milk (or almond milk)",
            "½ tsp turmeric powder",
            "¼ tsp ashwagandha powder",
            "Pinch of black pepper",
            "⅛ tsp dry ginger powder",
            "2 cardamom pods (crushed)",
            "1 tsp honey (add after cooling)",
        ],
        "method": (
            "Warm milk on low heat. Add turmeric, ashwagandha, black pepper, ginger and "
            "cardamom. Simmer 5 minutes. Cool slightly, stir in honey."
        ),
        "benefits": (
            "Anti-inflammatory, immunomodulatory, and nervine tonic. Piperine in black "
            "pepper enhances curcumin absorption. Ideal before sleep to calm Vata and "
            "reduce Kapha."
        ),
        "prep_time": "10 min",
        "serves": "1",
        "source": "Traditional/AYUSH",
        "disease_context": ["Insomnia", "Arthritis", "Immunity", "Anxiety"],
        "rasa": "Madhura, Tikta",
        "virya": "Ushna",
        "vipaka": "Madhura",
    },
    {
        "name": "Triphala Detox Decoction",
        "recipe_type": "Decoction",
        "dosha_indicated": ["Vata", "Pitta", "Kapha"],
        "herbs_used": ["Amla (Amalaki)", "Haritaki", "Bibhitaki"],
        "ingredients": [
            "½ tsp Triphala churna (equal parts Amla + Haritaki + Bibhitaki)",
            "1 cup warm water (not boiling)",
            "½ tsp raw honey (optional, add when lukewarm)",
        ],
        "method": (
            "Dissolve Triphala churna in warm water. Stir well. "
            "Drink at night before bed or first thing in the morning on an empty stomach. "
            "Never add honey to hot liquid — wait until lukewarm."
        ),
        "benefits": (
            "Rejuvenating Rasayana. Improves digestion, detoxifies the colon, regulates "
            "bowel movement, supports vision, and is a powerful antioxidant. "
            "Tridoshic — pacifies all three doshas."
        ),
        "prep_time": "5 min",
        "serves": "1",
        "source": "Traditional/AYUSH",
        "disease_context": ["Constipation", "Obesity", "Diabetes", "Acidity", "Eye health"],
        "rasa": "Amla, Tikta, Kashaya",
        "virya": "Sheeta",
        "vipaka": "Madhura",
    },
    {
        "name": "Ashwagandha Ksheerapaka (Milk Decoction)",
        "recipe_type": "Beverage",
        "dosha_indicated": ["Vata"],
        "herbs_used": ["Ashwagandha", "Shatavari", "Cardamom"],
        "ingredients": [
            "1 tsp ashwagandha root powder",
            "½ tsp shatavari powder (optional)",
            "1½ cups milk",
            "½ cup water",
            "2 cardamom pods",
            "1 tsp ghee",
            "Honey to taste (add when lukewarm)",
        ],
        "method": (
            "Combine milk, water, ashwagandha, shatavari and cardamom in a saucepan. "
            "Simmer until reduced to 1 cup. Add ghee. Cool to lukewarm, stir in honey."
        ),
        "benefits": (
            "Powerful adaptogenic tonic. Builds Ojas (vital essence), reduces stress and "
            "cortisol, supports reproductive and nervous systems, strengthens muscles. "
            "Best for Vata-type fatigue and anxiety."
        ),
        "prep_time": "20 min",
        "serves": "1",
        "source": "Traditional/AYUSH",
        "disease_context": ["Anxiety", "Insomnia", "Adrenal Insufficiency", "Arthritis", "Fatigue"],
        "rasa": "Tikta, Kashaya",
        "virya": "Ushna",
        "vipaka": "Madhura",
    },
    {
        "name": "Ginger Tulsi Kapha Kadha",
        "recipe_type": "Decoction",
        "dosha_indicated": ["Kapha"],
        "herbs_used": ["Tulsi (Ocimum sanctum)", "Ginger (Shunthi)", "Black Pepper (Maricha)", "Cinnamon"],
        "ingredients": [
            "8–10 fresh Tulsi (Holy Basil) leaves",
            "1-inch piece fresh ginger (sliced)",
            "4–5 black peppercorns",
            "1 small cinnamon stick",
            "2 cups water",
            "1 tsp raw honey",
        ],
        "method": (
            "Bring water to boil, add ginger, pepper, and cinnamon. Simmer 10 min. "
            "Turn off flame, add tulsi leaves. Cover and steep 5 min. Strain and add honey."
        ),
        "benefits": (
            "Classic respiratory and immunity decoction. Breaks up Kapha accumulation, "
            "clears sinuses, relieves cough and cold, boosts Agni, and fights infection. "
            "Ideal in winter and monsoon."
        ),
        "prep_time": "20 min",
        "serves": "2",
        "source": "Traditional/AYUSH",
        "disease_context": ["Cough", "Common Cold", "Asthma", "Fever", "Immunity"],
        "rasa": "Katu, Tikta",
        "virya": "Ushna",
        "vipaka": "Katu",
    },
    {
        "name": "Pitta-Cooling Coriander Mint Lassi",
        "recipe_type": "Beverage",
        "dosha_indicated": ["Pitta"],
        "herbs_used": ["Coriander (Dhanyaka)", "Mint (Pudina)", "Cardamom", "Fennel (Shatapushpa)"],
        "ingredients": [
            "1 cup plain yoghurt (room temperature)",
            "1 cup water",
            "10 fresh mint leaves",
            "1 tbsp fresh coriander leaves",
            "¼ tsp fennel seed powder",
            "2 cardamom pods",
            "Pinch of rock salt",
        ],
        "method": (
            "Blend all ingredients until smooth. Serve at room temperature — "
            "avoid ice cold, which dampens Agni."
        ),
        "benefits": (
            "Deeply cooling and calming for Pitta. Reduces acidity, heartburn, and liver "
            "heat. Mint and coriander are classic Pitta-pacifiers. Excellent after meals "
            "in summer."
        ),
        "prep_time": "5 min",
        "serves": "2",
        "source": "Traditional/AYUSH",
        "disease_context": ["Acidity", "Fever", "Skin Allergy", "Hypertension"],
        "rasa": "Madhura, Tikta",
        "virya": "Sheeta",
        "vipaka": "Madhura",
    },
    {
        "name": "Amla Amalaki Rasayana Juice",
        "recipe_type": "Beverage",
        "dosha_indicated": ["Vata", "Pitta", "Kapha"],
        "herbs_used": ["Amla (Emblica officinalis)"],
        "ingredients": [
            "3–4 fresh Amla (Indian Gooseberry) or 1 tsp Amla powder",
            "1 cup warm water",
            "½ tsp honey",
            "Pinch of rock salt",
        ],
        "method": (
            "If using fresh Amla, juice the fruit. Mix with warm water, honey, and rock "
            "salt. Drink first thing in the morning on an empty stomach."
        ),
        "benefits": (
            "Highest natural Vitamin C source. Potent Rasayana that rejuvenates all "
            "tissues, improves eyesight, promotes hair and skin health, and balances all "
            "three doshas. Anti-ageing, anti-diabetic, and hepatoprotective."
        ),
        "prep_time": "5 min",
        "serves": "1",
        "source": "Traditional/AYUSH",
        "disease_context": ["Diabetes", "Acidity", "Obesity", "Alopecia", "Skin Allergy", "Atherosclerosis"],
        "rasa": "Amla",
        "virya": "Sheeta",
        "vipaka": "Madhura",
    },
    {
        "name": "Trikatu Spice Blend",
        "recipe_type": "Churna / Blend",
        "dosha_indicated": ["Vata", "Kapha"],
        "herbs_used": ["Ginger (Shunthi)", "Black Pepper (Maricha)", "Long Pepper (Pippali)"],
        "ingredients": [
            "1 part dry ginger powder (Shunthi)",
            "1 part black pepper powder (Maricha)",
            "1 part long pepper powder (Pippali)",
        ],
        "method": (
            "Mix equal parts of all three powders and store in an airtight glass jar. "
            "Take ¼–½ tsp with warm water or honey before meals."
        ),
        "benefits": (
            "The three-pepper formula that kindles Agni (digestive fire), metabolises "
            "Ama (toxins), relieves congestion, and enhances bioavailability of other "
            "herbs. Foundation of Ayurvedic pharmacology."
        ),
        "prep_time": "5 min",
        "serves": "Many (stored blend)",
        "source": "Traditional/AYUSH",
        "disease_context": ["Indigestion", "Obesity", "Constipation", "Asthma", "Cough"],
        "rasa": "Katu",
        "virya": "Ushna",
        "vipaka": "Katu",
    },
    {
        "name": "Giloy Immunity Kadha",
        "recipe_type": "Decoction",
        "dosha_indicated": ["Vata", "Pitta", "Kapha"],
        "herbs_used": ["Giloy (Tinospora cordifolia)", "Tulsi", "Ginger", "Black Pepper"],
        "ingredients": [
            "6-inch fresh Giloy stem (or 1 tsp Giloy powder)",
            "5 Tulsi leaves",
            "½ inch fresh ginger",
            "3 black peppercorns",
            "2 cups water",
            "Honey to taste",
        ],
        "method": (
            "Crush Giloy stem and add to water with other ingredients. "
            "Boil until reduced to 1 cup. Strain and drink warm with honey."
        ),
        "benefits": (
            "Renowned immunomodulator, antipyretic, and detoxifier. Reduces chronic "
            "fever, boosts immunity, purifies blood, and addresses autoimmune conditions. "
            "Tridoshic — balanced for all constitutions."
        ),
        "prep_time": "25 min",
        "serves": "1",
        "source": "Traditional/AYUSH",
        "disease_context": ["Fever", "COVID-19", "Diabetes", "Arthritis", "Allergies"],
        "rasa": "Tikta",
        "virya": "Ushna",
        "vipaka": "Madhura",
    },
    {
        "name": "Brahmi Ghee (Medicated Clarified Butter)",
        "recipe_type": "Rasayana",
        "dosha_indicated": ["Vata", "Pitta"],
        "herbs_used": ["Brahmi (Bacopa monnieri)", "Shankhpushpi"],
        "ingredients": [
            "250 g pure cow ghee",
            "2 tbsp Brahmi powder",
            "1 tbsp Shankhpushpi powder",
            "½ cup water",
        ],
        "method": (
            "Combine herb powders with water to make a paste. Add to ghee in a heavy pan. "
            "Cook on very low flame, stirring occasionally, until water evaporates and "
            "paste turns golden/crisp. Strain into glass jar. Use ½–1 tsp daily."
        ),
        "benefits": (
            "Classical Medhya Rasayana (neurological tonic). Enhances memory, "
            "concentration and intelligence, reduces anxiety, promotes deep sleep. "
            "Beneficial in Alzheimer prevention and stress disorders."
        ),
        "prep_time": "45 min",
        "serves": "Many (stored preparation)",
        "source": "Traditional/AYUSH",
        "disease_context": ["Alzheimer's Disease", "Anxiety", "Insomnia", "Migraine", "Anxiety"],
        "rasa": "Tikta, Kashaya",
        "virya": "Sheeta",
        "vipaka": "Madhura",
    },
    {
        "name": "Shatavari Milk Tonic",
        "recipe_type": "Beverage",
        "dosha_indicated": ["Vata", "Pitta"],
        "herbs_used": ["Shatavari (Asparagus racemosus)"],
        "ingredients": [
            "1 tsp Shatavari powder",
            "1 cup warm milk",
            "½ tsp ghee",
            "2 crushed cardamom pods",
            "Honey or jaggery to taste",
        ],
        "method": (
            "Warm milk with cardamom. Whisk in Shatavari powder and ghee. "
            "Cool to lukewarm, sweeten with honey."
        ),
        "benefits": (
            "Prime female reproductive tonic. Balances hormones, supports lactation, "
            "treats menstrual disorders, and is a rejuvenating adaptogen for both men and "
            "women. Builds Ojas and nourishes Pitta."
        ),
        "prep_time": "8 min",
        "serves": "1",
        "source": "Traditional/AYUSH",
        "disease_context": ["Adrenal Insufficiency", "Anxiety", "Insomnia"],
        "rasa": "Madhura",
        "virya": "Sheeta",
        "vipaka": "Madhura",
    },
    {
        "name": "Vata-Pacifying Sesame Ginger Rice",
        "recipe_type": "Meal",
        "dosha_indicated": ["Vata"],
        "herbs_used": ["Ginger (Shunthi)", "Sesame (Tila)", "Asafoetida (Hing)", "Cumin"],
        "ingredients": [
            "1 cup cooked basmati rice (warm)",
            "2 tsp roasted sesame seeds",
            "1 tbsp sesame oil or ghee",
            "½ tsp freshly grated ginger",
            "¼ tsp cumin seeds",
            "Pinch of asafoetida",
            "Rock salt to taste",
            "1 tbsp fresh coriander leaves",
        ],
        "method": (
            "Heat oil, add cumin and hing. Add ginger and sauté 30 seconds. "
            "Mix with warm rice. Garnish with roasted sesame and coriander."
        ),
        "benefits": (
            "Warm, unctuous, grounding — all qualities that pacify excess Vata. Sesame "
            "is deeply nourishing to the nervous system, joints, and reproductive tissues."
        ),
        "prep_time": "15 min",
        "serves": "2",
        "source": "Traditional/AYUSH",
        "disease_context": ["Arthritis", "Back Pain", "Constipation", "Insomnia"],
        "rasa": "Madhura",
        "virya": "Ushna",
        "vipaka": "Madhura",
    },
    {
        "name": "Kapha Detox Warm Spiced Water",
        "recipe_type": "Beverage",
        "dosha_indicated": ["Kapha"],
        "herbs_used": ["Ginger (Shunthi)", "Cinnamon (Twak)", "Turmeric (Haridra)", "Long Pepper (Pippali)"],
        "ingredients": [
            "1 litre water",
            "½ tsp dry ginger powder",
            "¼ tsp cinnamon powder",
            "¼ tsp turmeric",
            "Pinch of long pepper (Pippali) powder",
        ],
        "method": (
            "Bring water to boil, add all spices. Simmer 5 min. "
            "Pour into a thermos and sip warm throughout the day."
        ),
        "benefits": (
            "The Ayurvedic alternative to plain water for Kapha types. Stimulates Agni, "
            "melts Ama, promotes lymphatic circulation, reduces water retention, and "
            "supports weight management."
        ),
        "prep_time": "10 min",
        "serves": "4 cups",
        "source": "Traditional/AYUSH",
        "disease_context": ["Obesity", "Diabetes", "Asthma", "Common Cold"],
        "rasa": "Katu",
        "virya": "Ushna",
        "vipaka": "Katu",
    },
    {
        "name": "Nagarmotha Digestive Powder",
        "recipe_type": "Churna / Blend",
        "dosha_indicated": ["Kapha", "Pitta"],
        "herbs_used": ["Nagarmotha (Cyprus rotundus)", "Ginger (Shunthi)", "Black Pepper (Maricha)", "Cumin (Jeeraka)"],
        "ingredients": [
            "2 parts Nagarmotha powder",
            "1 part dry ginger powder",
            "1 part black pepper powder",
            "2 parts roasted cumin powder",
            "Rock salt to taste",
        ],
        "method": (
            "Mix all powders in correct ratios. Store in an airtight container. "
            "Take ½ tsp with warm water after meals."
        ),
        "benefits": (
            "Deepana (appetizer) and Pachana (digestive) action. Relieves indigestion, "
            "bloating, gas, and nausea. Nagarmotha's Ushna Virya helps burn Ama and "
            "restore gut motility."
        ),
        "prep_time": "10 min",
        "serves": "Many (stored blend)",
        "source": "Traditional/AYUSH",
        "disease_context": ["Indigestion", "Constipation", "Obesity", "Diabetes"],
        "rasa": "Tikta, Katu",
        "virya": "Ushna",
        "vipaka": "Katu",
    },
    {
        "name": "Arjuna Heart Tonic Tea",
        "recipe_type": "Decoction",
        "dosha_indicated": ["Pitta", "Kapha"],
        "herbs_used": ["Arjuna (Terminalia arjuna)", "Cinnamon (Twak)", "Cardamom (Ela)"],
        "ingredients": [
            "1 tsp Arjuna bark powder (or 2-inch bark piece)",
            "1 small cinnamon stick",
            "2 cardamom pods",
            "2 cups milk (or water)",
            "Honey to taste",
        ],
        "method": (
            "Simmer Arjuna bark, cinnamon, and cardamom in milk/water for 15 minutes "
            "until reduced. Strain, cool to lukewarm, add honey."
        ),
        "benefits": (
            "Classical Hridaya (cardiac) tonic. Strengthens myocardial function, reduces "
            "LDL cholesterol, manages hypertension, and soothes Pitta in the heart. "
            "Prescribed for heart disease prevention."
        ),
        "prep_time": "20 min",
        "serves": "2",
        "source": "Traditional/AYUSH",
        "disease_context": ["Hypertension", "Arrhythmia", "Atherosclerosis", "Cardiomyopathy"],
        "rasa": "Kashaya",
        "virya": "Sheeta",
        "vipaka": "Katu",
    },
    {
        "name": "Neem Aloe Purification Drink",
        "recipe_type": "Beverage",
        "dosha_indicated": ["Pitta", "Kapha"],
        "herbs_used": ["Neem (Nimba)", "Aloe Vera (Kumari)", "Turmeric (Haridra)"],
        "ingredients": [
            "2 tbsp fresh aloe vera gel (inner leaf only)",
            "5 fresh neem leaves (or ¼ tsp powder)",
            "Pinch of turmeric",
            "1 cup warm water",
            "½ tsp honey",
        ],
        "method": (
            "Blend aloe gel with warm water. Add neem powder/leaves and turmeric. "
            "Stir and drink first thing in the morning on an empty stomach."
        ),
        "benefits": (
            "Raktashodhaka (blood purifier). Clears acne, eczema, and other skin "
            "disorders. Detoxifies the liver and lymphatic system. Neem's Tikta Rasa "
            "combats microbial skin pathogens."
        ),
        "prep_time": "5 min",
        "serves": "1",
        "source": "Traditional/AYUSH",
        "disease_context": ["Acne", "Skin Allergy", "Diabetes", "Fever", "Obesity"],
        "rasa": "Tikta",
        "virya": "Sheeta",
        "vipaka": "Katu",
    },
    {
        "name": "Jatamansi Nervine Tea",
        "recipe_type": "Decoction",
        "dosha_indicated": ["Vata", "Pitta"],
        "herbs_used": ["Jatamansi (Nardostachys jatamansi)", "Brahmi (Bacopa monnieri)", "Shankhpushpi"],
        "ingredients": [
            "½ tsp Jatamansi powder",
            "¼ tsp Brahmi powder",
            "¼ tsp Shankhpushpi powder",
            "1½ cups water",
            "Honey to taste",
        ],
        "method": "Simmer herbs in water for 10 minutes. Strain, cool, add honey.",
        "benefits": (
            "Nervine sedative and Medhya Rasayana. Reduces anxiety, insomnia, "
            "restlessness, and PTSD symptoms. Jatamansi's Ushna Virya calms Vata "
            "aggravation in the nervous system."
        ),
        "prep_time": "15 min",
        "serves": "1",
        "source": "Traditional/AYUSH",
        "disease_context": ["Anxiety", "Insomnia", "Migraine"],
        "rasa": "Tikta, Kashaya",
        "virya": "Ushna",
        "vipaka": "Madhura",
    },
    {
        "name": "Bhringraj Hair & Liver Tonic",
        "recipe_type": "Rasayana",
        "dosha_indicated": ["Vata", "Pitta"],
        "herbs_used": ["Bhringraj (Eclipta alba)", "Amla (Amalaki)", "Sesame Oil (Tila Taila)"],
        "ingredients": [
            "2 tbsp Bhringraj powder",
            "1 tbsp Amla powder",
            "100 ml sesame oil",
        ],
        "method": (
            "Internal: mix ½ tsp Bhringraj + ¼ tsp Amla powder in warm water/milk daily. "
            "Oil preparation: heat sesame oil with herb powders on very low flame for "
            "30 min, cool and strain into a glass jar."
        ),
        "benefits": (
            "Revered Keshya (hair tonic) and liver rejuvenator. Prevents premature "
            "greying and hair fall, supports liver detoxification and biliary function. "
            "Excellent for Pitta-type hair loss."
        ),
        "prep_time": "35 min (oil) / 5 min (decoction)",
        "serves": "Many (stored preparation)",
        "source": "Traditional/AYUSH",
        "disease_context": ["Alopecia", "Skin Allergy"],
        "rasa": "Tikta, Kashaya",
        "virya": "Ushna",
        "vipaka": "Katu",
    },
    {
        "name": "Kanchanar Thyroid & Lymph Decoction",
        "recipe_type": "Decoction",
        "dosha_indicated": ["Kapha"],
        "herbs_used": ["Kanchanar (Bauhinia variegata)", "Triphala (Amla+Haritaki+Bibhitaki)", "Ginger"],
        "ingredients": [
            "1 tsp Kanchanar Guggulu powder (or Kanchanar bark powder)",
            "½ tsp Triphala churna",
            "¼ tsp dry ginger",
            "Pinch of black pepper",
            "1½ cups water",
        ],
        "method": "Boil all ingredients until reduced by half. Strain and drink warm twice daily.",
        "benefits": (
            "Key herb for lymphatic disorders, goitre, hypothyroid, lipomas, and cysts. "
            "Kanchanar scrapes away excess Kapha from channels, supports thyroid "
            "metabolism, reduces inflammation."
        ),
        "prep_time": "20 min",
        "serves": "2",
        "source": "Traditional/AYUSH",
        "disease_context": ["Obesity", "Constipation"],
        "rasa": "Kashaya, Tikta",
        "virya": "Ushna",
        "vipaka": "Katu",
    },
    {
        "name": "Chyawanprash Herbal Jam",
        "recipe_type": "Rasayana",
        "dosha_indicated": ["Vata", "Pitta", "Kapha"],
        "herbs_used": [
            "Amla (Amalaki)", "Ashwagandha", "Shatavari", "Giloy (Guduchi)",
            "Tulsi", "Brahmi", "Shankhpushpi", "Cinnamon (Twak)", "Cardamom (Ela)", "Pippali",
        ],
        "ingredients": [
            "500 g fresh Amla pulp",
            "1 tbsp each: Ashwagandha, Shatavari, Giloy, Brahmi, Shankhpushpi powder",
            "250 g jaggery or raw sugar",
            "4 tbsp ghee",
            "2 tbsp sesame oil",
            "Spices: cinnamon, cardamom, cloves, bay leaf, long pepper",
        ],
        "method": (
            "Cook Amla until soft, remove seeds and mash. Cook jaggery to syrup, add "
            "Amla paste and all herb powders. Stir well. Add ghee and oil. Cook until "
            "thick jam consistency. Store in glass jar. Take 1–2 tsp daily with warm milk."
        ),
        "benefits": (
            "The grandmaster of all Ayurvedic Rasayanas. Rejuvenates all seven Dhatus, "
            "boosts immunity, improves respiratory health, enhances cognitive function, "
            "and promotes longevity. Tridoshic."
        ),
        "prep_time": "2–3 hours",
        "serves": "Many (large batch stored)",
        "source": "Traditional/AYUSH",
        "disease_context": ["Asthma", "Common Cold", "Cough", "Immunity", "Alzheimer's Disease", "Anxiety"],
        "rasa": "Amla, Madhura",
        "virya": "Ushna",
        "vipaka": "Madhura",
    },
    # ── Additional classical preparations ────────────────────────────────────
    {
        "name": "Dashmool Vata Bala Kashaya",
        "recipe_type": "Decoction",
        "dosha_indicated": ["Vata"],
        "herbs_used": ["Bala (Sida cordifolia)", "Shatavari", "Dashmool (ten roots)"],
        "ingredients": [
            "1 tsp Dashmool churna (ten root blend)",
            "½ tsp Bala powder",
            "2 cups water",
            "1 tsp ghee",
        ],
        "method": "Boil herbs in water until reduced to 1 cup. Add ghee. Drink warm.",
        "benefits": (
            "Strengthens the musculoskeletal system, relieves chronic Vata diseases, "
            "neurological weakness, and post-fever debility."
        ),
        "prep_time": "20 min",
        "serves": "1",
        "source": "Traditional/AYUSH",
        "disease_context": ["Arthritis", "Back Pain", "Amyotrophic Lateral Sclerosis (ALS)"],
        "rasa": "Tikta",
        "virya": "Ushna",
        "vipaka": "Madhura",
    },
    {
        "name": "Guggulu Anti-Obesity Blend",
        "recipe_type": "Churna / Blend",
        "dosha_indicated": ["Kapha"],
        "herbs_used": ["Guggulu (Commiphora mukul)", "Triphala", "Trikatu"],
        "ingredients": [
            "500 mg Shuddha Guggulu (purified resin)",
            "¼ tsp Triphala churna",
            "¼ tsp Trikatu powder",
            "Warm water to swallow",
        ],
        "method": "Take 500 mg Guggulu with warm water after meals twice a day.",
        "benefits": (
            "Scrapes deep-seated Kapha and Meda Dhatu (fat tissue). Reduces LDL "
            "cholesterol, triglycerides, and excess body weight. Anti-inflammatory "
            "and thyroid-stimulating."
        ),
        "prep_time": "5 min",
        "serves": "1",
        "source": "Traditional/AYUSH",
        "disease_context": ["Obesity", "Atherosclerosis", "Diabetes", "Arthritis"],
        "rasa": "Tikta, Katu",
        "virya": "Ushna",
        "vipaka": "Katu",
    },
    {
        "name": "Varuna Kidney Stone Decoction",
        "recipe_type": "Decoction",
        "dosha_indicated": ["Kapha", "Pitta"],
        "herbs_used": ["Varuna (Crataeva nurvala)", "Pashanabheda", "Gokshura"],
        "ingredients": [
            "1 tsp Varuna bark powder",
            "½ tsp Pashanabheda powder",
            "½ tsp Gokshura powder",
            "2 cups water",
        ],
        "method": "Boil all herbs in water, reduce to 1 cup. Filter and drink warm twice daily.",
        "benefits": (
            "Lithotriptic (stone-breaking) action. Dissolves kidney and bladder calculi, "
            "relieves urinary tract obstructions, reduces inflammation of the urinary "
            "mucosa, and supports renal function."
        ),
        "prep_time": "20 min",
        "serves": "2",
        "source": "Traditional/AYUSH",
        "disease_context": ["Acute Kidney Injury", "Autosomal Dominant Polycystic Kidney Disease"],
        "rasa": "Tikta, Kashaya",
        "virya": "Ushna",
        "vipaka": "Katu",
    },
    {
        "name": "Nimba Haldi Skin Paste (Lepam)",
        "recipe_type": "Rasayana",
        "dosha_indicated": ["Pitta", "Kapha"],
        "herbs_used": ["Neem (Nimba)", "Turmeric (Haridra)", "Chandana (Sandalwood)"],
        "ingredients": [
            "1 tbsp neem powder",
            "½ tsp turmeric powder",
            "½ tsp sandalwood powder",
            "Rose water or plain water to make paste",
        ],
        "method": (
            "Mix all powders with enough rose water to form a smooth paste. "
            "Apply to affected skin areas. Leave for 15–20 min. Wash off gently."
        ),
        "benefits": (
            "External Lepam (herbal paste) for inflammatory skin conditions, acne, "
            "eczema, and psoriasis. Neem is antibacterial, turmeric anti-inflammatory, "
            "sandalwood cooling and analgesic."
        ),
        "prep_time": "5 min",
        "serves": "1 application",
        "source": "Traditional/AYUSH",
        "disease_context": ["Acne", "Skin Allergy", "Allergies"],
        "rasa": "Tikta",
        "virya": "Sheeta",
        "vipaka": "Katu",
    },
    {
        "name": "Shilajit Rasayana Preparation",
        "recipe_type": "Rasayana",
        "dosha_indicated": ["Vata", "Kapha"],
        "herbs_used": ["Shilajit (purified)", "Ashwagandha", "Shatavari"],
        "ingredients": [
            "250 mg Shuddha Shilajit resin",
            "¼ tsp Ashwagandha powder",
            "¼ cup warm milk or water",
        ],
        "method": (
            "Dissolve Shilajit in warm milk along with Ashwagandha. "
            "Take on an empty stomach in the morning."
        ),
        "benefits": (
            "Considered the most potent Rasayana in Ayurveda. Accelerates "
            "cellular metabolism, delivers fulvic acid and humic substances, "
            "improves mitochondrial function, fertility, and anti-ageing."
        ),
        "prep_time": "5 min",
        "serves": "1",
        "source": "Traditional/AYUSH",
        "disease_context": ["Diabetes", "Obesity", "Arthritis", "Alzheimer's Disease"],
        "rasa": "Tikta, Kashaya",
        "virya": "Ushna",
        "vipaka": "Katu",
    },
    {
        "name": "Mulethi (Licorice) Throat Syrup",
        "recipe_type": "Decoction",
        "dosha_indicated": ["Vata", "Pitta"],
        "herbs_used": ["Yashtimadhu / Mulethi (Glycyrrhiza glabra)", "Honey", "Ginger"],
        "ingredients": [
            "1 tsp Mulethi (licorice root) powder",
            "½ tsp dry ginger powder",
            "1 cup water",
            "1 tsp raw honey",
        ],
        "method": (
            "Boil Mulethi and ginger in water for 10 minutes. Strain, cool to "
            "lukewarm, add honey. Sip slowly for throat issues."
        ),
        "benefits": (
            "Demulcent, expectorant, and anti-inflammatory for the respiratory tract. "
            "Relieves sore throat, hoarseness, and chronic cough. Also supports "
            "adrenal function and has mild cortisol-sparing effects."
        ),
        "prep_time": "15 min",
        "serves": "1",
        "source": "Traditional/AYUSH",
        "disease_context": ["Cough", "Asthma", "Common Cold", "Addison's Disease", "Adrenal Insufficiency"],
        "rasa": "Madhura",
        "virya": "Sheeta",
        "vipaka": "Madhura",
    },
    {
        "name": "Punarnava Kidney Rejuvenator",
        "recipe_type": "Decoction",
        "dosha_indicated": ["Kapha", "Vata"],
        "herbs_used": ["Punarnava (Boerhavia diffusa)", "Gokshura", "Varuna"],
        "ingredients": [
            "1 tsp Punarnava powder",
            "½ tsp Gokshura powder",
            "2 cups water",
            "Pinch of rock salt",
        ],
        "method": "Boil in water until reduced to 1 cup. Filter and drink.",
        "benefits": (
            "Diuretic, anti-inflammatory, and hepato-renal rejuvenator. Reduces "
            "oedema, albuminuria, and supports chronic kidney disease management. "
            "Punarnava literally means 'that which renews the body'."
        ),
        "prep_time": "20 min",
        "serves": "1",
        "source": "Traditional/AYUSH",
        "disease_context": ["Acute Kidney Injury", "Hypertension", "Obesity"],
        "rasa": "Tikta, Kashaya",
        "virya": "Ushna",
        "vipaka": "Madhura",
    },
    {
        "name": "Mahanarayan Tail (Medicated Oil for Pain)",
        "recipe_type": "Rasayana",
        "dosha_indicated": ["Vata"],
        "herbs_used": [
            "Ashwagandha", "Shatavari", "Bala (Sida cordifolia)",
            "Dashmool", "Sesame Oil (Tila Taila)",
        ],
        "ingredients": [
            "100 ml cold-pressed sesame oil",
            "1 tbsp Dashmool powder",
            "1 tsp Ashwagandha powder",
            "1 tsp Bala powder",
            "½ cup water",
        ],
        "method": (
            "Combine all herb powders with water to make a paste. Add to sesame oil "
            "in a heavy-bottomed pan. Heat on very low flame until moisture evaporates "
            "and oil remains fragrant. Strain into a glass bottle. Apply warm to joints."
        ),
        "benefits": (
            "Classical external Vatahara oil. Relieves joint pain, muscle stiffness, "
            "sciatica, paralysis, and rheumatic conditions. Penetrates deep tissues, "
            "nourishes nerves, and restores mobility."
        ),
        "prep_time": "60 min",
        "serves": "Many (stored oil)",
        "source": "Traditional/AYUSH",
        "disease_context": ["Arthritis", "Back Pain", "Carpal Tunnel Syndrome"],
        "rasa": "Madhura",
        "virya": "Ushna",
        "vipaka": "Madhura",
    },
    {
        "name": "Amalaki Ghrita (Amla Medicated Ghee)",
        "recipe_type": "Rasayana",
        "dosha_indicated": ["Vata", "Pitta"],
        "herbs_used": ["Amla (Emblica officinalis)", "Ghee (Sarpi)"],
        "ingredients": [
            "200 g pure cow ghee",
            "50 g Amla powder",
            "½ cup Amla juice (fresh)",
        ],
        "method": (
            "Mix Amla powder with ghee in a pan. Add Amla juice. Cook on low flame "
            "until liquid evaporates and ghee turns clear green-tinged. Strain and store. "
            "Take ½–1 tsp daily with warm water."
        ),
        "benefits": (
            "Rich in Vitamin C preserved in lipid form for superior absorption. "
            "Powerful Chakshushya (eye tonic), Hridaya (cardiac) tonic, anti-ageing, "
            "and anti-diabetic preparation."
        ),
        "prep_time": "30 min",
        "serves": "Many (stored preparation)",
        "source": "Traditional/AYUSH",
        "disease_context": ["Diabetes", "Atherosclerosis", "Alzheimer's Disease", "Acidity"],
        "rasa": "Amla, Madhura",
        "virya": "Sheeta",
        "vipaka": "Madhura",
    },
]


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 2.  AyurGenixAI Disease Formulations
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

AYURGENIXAI_CSV = (
    DEV_ROOT
    / "Dataset"
    / "AyurGenixAI_Dataset"
    / "AyurGenixAI_Dataset_2_csv.csv"
)


def _split_list(value: str) -> list[str]:
    """Split a comma-separated string into a clean list."""
    if not value or not value.strip():
        return []
    return [item.strip() for item in value.split(",") if item.strip()]


def _clean_doshas(value: str) -> list[str]:
    known = {"Vata", "Pitta", "Kapha"}
    return [d for d in _split_list(value) if d in known]


def _clean_name_for_db(disease: str, formulation: str) -> str:
    """Create a unique recipe name from disease + formulation."""
    # Normalise
    form_short = formulation[:60].rstrip(",; ")
    return f"{disease} — {form_short}"


def load_ayurgenixai_recipes() -> list[dict]:
    if not AYURGENIXAI_CSV.exists():
        logger.warning("AyurGenixAI CSV not found: %s", AYURGENIXAI_CSV)
        return []

    recipes: list[dict] = []
    seen: set[str] = set()

    with AYURGENIXAI_CSV.open(encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            disease    = (row.get("Disease") or "").strip()
            herbs_raw  = (row.get("Ayurvedic Herbs") or "").strip()
            form_raw   = (row.get("Formulation") or "").strip()
            doshas_raw = (row.get("Doshas") or row.get("Dosha") or "").strip()
            remed_raw  = (row.get("Herbal/Alternative Remedies") or "").strip()
            diet_raw   = (row.get("Diet and Lifestyle Recommendations") or "").strip()

            if not disease or not form_raw:
                continue

            name = _clean_name_for_db(disease, form_raw)
            if name in seen:
                continue
            seen.add(name)

            doshas = _clean_doshas(doshas_raw)
            herbs  = _split_list(herbs_raw)
            # ingredients = individual items in the formulation string
            # e.g. "Ginger (2g), Honey (1 tsp)"  ->  ["Ginger (2g)", "Honey (1 tsp)"]
            ingredients = _split_list(form_raw)

            benefits = diet_raw or f"Ayurvedic formulation for {disease}."

            recipes.append(
                {
                    "name": name,
                    "recipe_type": "Formulation",
                    "dosha_indicated": doshas,
                    "herbs_used": herbs,
                    "ingredients": ingredients,
                    "method": (
                        f"Prepare as indicated: {form_raw}. "
                        "Consult Ayurvedic practitioner for exact dosage."
                    ),
                    "benefits": benefits,
                    "prep_time": None,
                    "serves": None,
                    "source": "AyurGenixAI",
                    "disease_context": [disease],
                    "rasa": None,
                    "virya": None,
                    "vipaka": None,
                    "region": None,
                    "calories": None,
                }
            )

    logger.info("Loaded %d formulations from AyurGenixAI CSV", len(recipes))
    return recipes


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 3.  Ayurvedic Food Dishes (Kaggle dataset)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

FOOD_CSV = (
    DEV_ROOT
    / "Dataset"
    / "smtg from kaggle"
    / "ayurvedic_food_dishes_dataset_large.csv"
)

# Known multi-word dish names to include as "Meal" type
KNOWN_DISHES = {
    "Dal Makhani", "Khichdi", "Masala Dosa", "Dosa", "Idli", "Upma",
    "Palak Dal", "Chole Kulche", "Mutton Curry", "Malai Kofta",
    "Sev Puri", "Thali", "Dal Tadka", "Sambar", "Rasam", "Poha",
    "Biryani", "Pulao", "Rajma", "Kadhi", "Dal Baati",
    "Pav Bhaji", "Vada Pav", "Misal Pav", "Dhokla", "Khandvi",
    "Poha", "Shrikhand", "Peda", "Halwa", "Rasgulla",
    "Gulab Jamun", "Jalebi", "Ladoo", "Kheer", "Payasam",
    "Lassi", "Chaas", "Buttermilk", "Coconut Milk", "Almond Milk",
    "Sugarcane Juice", "Coconut Water",
    "Jasmine Rice", "Brown Rice", "Quinoa",
    "Jowar Roti", "Bajra Roti", "Ragi Roti",
}


def _infer_recipe_type(name: str) -> str:
    n = name.lower()
    if any(w in n for w in ("juice", "water", "milk", "lassi", "chai", "tea", "kanji")):
        return "Beverage"
    if any(w in n for w in ("roti", "rice", "khichdi", "biryani", "pulao", "dosa", "idli",
                             "thali", "curry", "dal", "sabzi", "bhaji", "upma")):
        return "Meal"
    if any(w in n for w in ("churna", "powder", "chutney", "pickle")):
        return "Churna / Blend"
    if any(w in n for w in ("halwa", "kheer", "ladoo", "peda", "barfi", "rasayana")):
        return "Rasayana"
    return "Food Item"


def _dosha_from_recommendations(vata: str, pitta: str, kapha: str) -> list[str]:
    """Return doshas for which this food is beneficial (Favor)."""
    result = []
    if vata.strip().lower() == "favor":
        result.append("Vata")
    if pitta.strip().lower() == "favor":
        result.append("Pitta")
    if kapha.strip().lower() == "favor":
        result.append("Kapha")
    return result


def _parse_health_conditions(raw: str) -> list[str]:
    """Parse health conditions like ['Weight_Loss', 'Digestion'] into a list."""
    items = re.findall(r"'([^']+)'", raw)
    return [i.replace("_", " ") for i in items]


def load_food_recipes() -> list[dict]:
    if not FOOD_CSV.exists():
        logger.warning("Food CSV not found: %s", FOOD_CSV)
        return []

    recipes: list[dict] = []
    seen: set[str] = set()

    with FOOD_CSV.open(encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            raw_name = (row.get("Food_Item") or "").strip()
            if not raw_name or raw_name in seen:
                continue

            # Include if known dish OR appears to be a compound food name (>=2 words)
            words = raw_name.split()
            is_dish = raw_name in KNOWN_DISHES or len(words) >= 2

            if not is_dish:
                # Include all items — single-word items get recipe_type = "Food Item"
                pass  # include everything; just set correct type

            seen.add(raw_name)

            vata_rec  = (row.get("Vata_Recommendation") or "").strip()
            pitta_rec = (row.get("Pitta_Recommendation") or "").strip()
            kapha_rec = (row.get("Kapha_Recommendation") or "").strip()
            doshas    = _dosha_from_recommendations(vata_rec, pitta_rec, kapha_rec)

            rasa_raw  = (row.get("Rasa") or "").strip()
            # Strip parenthetical e.g. "Tikta (Bitter)" -> "Tikta"
            rasa_clean = re.sub(r"\s*\(.*?\)", "", rasa_raw).strip()

            virya_raw  = (row.get("Virya") or "").strip()
            virya_clean = re.sub(r"\s*\(.*?\)", "", virya_raw).strip()

            vipaka_raw  = (row.get("Vipaka") or "").strip()
            vipaka_clean = re.sub(r"\s*\(.*?\)", "", vipaka_raw).strip()

            region    = (row.get("Regional_Cuisine") or "").strip() or None
            health    = _parse_health_conditions(row.get("Health_Conditions") or "")

            try:
                cal = float(row.get("Calories") or 0) or None
            except ValueError:
                cal = None

            recipe_type = _infer_recipe_type(raw_name) if is_dish else "Food Item"

            recipes.append(
                {
                    "name": raw_name,
                    "recipe_type": recipe_type,
                    "dosha_indicated": doshas,
                    "herbs_used": [],
                    "ingredients": [raw_name],
                    "method": None,
                    "benefits": (
                        f"Ayurvedic properties — Rasa: {rasa_raw}, Virya: {virya_raw}, "
                        f"Vipaka: {vipaka_raw}. "
                        f"Recommended for: {', '.join(health) or 'General Wellness'}."
                    ),
                    "prep_time": None,
                    "serves": None,
                    "source": "Kaggle/Ayurvedic",
                    "disease_context": health,
                    "rasa": rasa_clean or None,
                    "virya": virya_clean or None,
                    "vipaka": vipaka_clean or None,
                    "region": region,
                    "calories": cal,
                }
            )

    logger.info("Loaded %d unique food items from Kaggle CSV", len(recipes))
    return recipes


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# DATABASE UPSERT
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def seed_recipes(all_records: list[dict]) -> None:
    inserted = 0
    skipped  = 0
    failed   = 0

    async with AsyncSessionLocal() as session:
        async with session.begin():
            for rec in all_records:
                name = rec.get("name", "").strip()
                if not name:
                    failed += 1
                    continue
                try:
                    existing = await session.scalar(
                        select(Recipe).where(Recipe.name == name)
                    )
                    if existing:
                        skipped += 1
                        continue

                    obj = Recipe(
                        name             = name,
                        recipe_type      = rec.get("recipe_type"),
                        dosha_indicated  = rec.get("dosha_indicated", []),
                        herbs_used       = rec.get("herbs_used", []),
                        ingredients      = rec.get("ingredients", []),
                        method           = rec.get("method"),
                        benefits         = rec.get("benefits"),
                        prep_time        = rec.get("prep_time"),
                        serves           = rec.get("serves"),
                        source           = rec.get("source"),
                        disease_context  = rec.get("disease_context", []),
                        rasa             = rec.get("rasa"),
                        virya            = rec.get("virya"),
                        vipaka           = rec.get("vipaka"),
                        region           = rec.get("region"),
                        calories         = rec.get("calories"),
                    )
                    session.add(obj)
                    inserted += 1

                except Exception as exc:
                    logger.error("Failed to insert '%s': %s", name, exc)
                    failed += 1

    logger.info(
        "Seed complete — inserted: %d | skipped (already exists): %d | failed: %d",
        inserted, skipped, failed,
    )


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENTRY POINT
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def main() -> None:
    logger.info("=== RasaCare Recipe Seeder ===")

    all_records: list[dict] = []

    # Source 1: Classical preparations
    logger.info("Loading classical Ayurvedic preparations…")
    all_records.extend(CLASSICAL_RECIPES)
    logger.info("  → %d classical preparations loaded", len(CLASSICAL_RECIPES))

    # Source 2: AyurGenixAI formulations
    logger.info("Loading AyurGenixAI formulations…")
    ayur_recs = load_ayurgenixai_recipes()
    all_records.extend(ayur_recs)

    # Source 3: Kaggle food/dish dataset
    logger.info("Loading Kaggle Ayurvedic food items…")
    food_recs = load_food_recipes()
    all_records.extend(food_recs)

    logger.info("Total records to seed: %d", len(all_records))

    await seed_recipes(all_records)


if __name__ == "__main__":
    asyncio.run(main())
