from __future__ import annotations

from typing import Dict, List, Literal, TypedDict

DoshaName = Literal["Vata", "Pitta", "Kapha"]


class QuestionnaireOption(TypedDict):
    value: int
    label: str
    dosha: DoshaName | None
    feature_overrides: Dict[str, str]


class QuestionnaireQuestion(TypedDict):
    key: str
    title: str
    options: List[QuestionnaireOption]


QUESTIONNAIRE_SPEC: List[QuestionnaireQuestion] = [
    {
        "key": "q1",
        "title": "Body Frame",
        "options": [
            {"value": 1, "label": "Thin, lean, underweight", "dosha": "Vata", "feature_overrides": {"body_frame": "Thin and Lean", "body_weight": "Underweight"}},
            {"value": 2, "label": "Medium, proportionate, muscular", "dosha": None, "feature_overrides": {"body_frame": "Medium"}},
            {"value": 3, "label": "Broad, heavy, well-built", "dosha": "Kapha", "feature_overrides": {"body_frame": "Well Built", "body_weight": "Overweight"}},
            {"value": 4, "label": "Mixed / Variable", "dosha": "Vata", "feature_overrides": {"body_frame": "Medium"}},
        ],
    },
    {
        "key": "q2",
        "title": "Body Weight Trend",
        "options": [
            {"value": 1, "label": "Difficult to gain weight", "dosha": "Vata", "feature_overrides": {"body_weight": "Underweight"}},
            {"value": 2, "label": "Stable with minor fluctuations", "dosha": None, "feature_overrides": {"body_weight": "Normal"}},
            {"value": 3, "label": "Easy weight gain, difficult to lose", "dosha": "Kapha", "feature_overrides": {"body_weight": "Overweight"}},
            {"value": 4, "label": "Seasonal changes", "dosha": "Vata", "feature_overrides": {"body_weight": "Normal"}},
        ],
    },
    {
        "key": "q3",
        "title": "Skin Texture",
        "options": [
            {"value": 1, "label": "Dry, rough, cracked", "dosha": "Vata", "feature_overrides": {"skin": "Dry,Rough"}},
            {"value": 2, "label": "Warm, soft, oily, acne prone", "dosha": "Pitta", "feature_overrides": {"skin": "Soft,Sweating"}},
            {"value": 3, "label": "Thick, oily, smooth, cold", "dosha": "Kapha", "feature_overrides": {"skin": "Moist,Greasy"}},
            {"value": 4, "label": "Combination skin", "dosha": "Vata", "feature_overrides": {"skin": "Dry,Rough"}},
        ],
    },
    {
        "key": "q4",
        "title": "Skin Color / Complexion",
        "options": [
            {"value": 1, "label": "Dusky, uneven", "dosha": "Vata", "feature_overrides": {"complexion": "Dark"}},
            {"value": 2, "label": "Fair, reddish, yellowish", "dosha": "Pitta", "feature_overrides": {"complexion": "Pinkish"}},
            {"value": 3, "label": "Whitish, pale, glowing", "dosha": "Kapha", "feature_overrides": {"complexion": "Glowing"}},
            {"value": 4, "label": "Mixed complexion", "dosha": "Vata", "feature_overrides": {"complexion": "Pinkish"}},
        ],
    },
    {
        "key": "q5",
        "title": "Hair Quality",
        "options": [
            {"value": 1, "label": "Dry, frizzy, thin", "dosha": "Vata", "feature_overrides": {"type_of_hair": "Dry"}},
            {"value": 2, "label": "Soft, fine, early greying", "dosha": "Pitta", "feature_overrides": {"type_of_hair": "Normal", "color_of_hair": "Grey"}},
            {"value": 3, "label": "Thick, oily, lustrous", "dosha": "Kapha", "feature_overrides": {"type_of_hair": "Greasy"}},
            {"value": 4, "label": "Normal", "dosha": None, "feature_overrides": {"type_of_hair": "Normal"}},
        ],
    },
    {
        "key": "q6",
        "title": "Appetite Pattern",
        "options": [
            {"value": 1, "label": "Irregular, variable", "dosha": "Vata", "feature_overrides": {"hunger": "Irregular"}},
            {"value": 2, "label": "Strong, sharp hunger", "dosha": "Pitta", "feature_overrides": {"hunger": "Sudden and Sharp"}},
            {"value": 3, "label": "Slow, steady, less hunger", "dosha": "Kapha", "feature_overrides": {"hunger": "Skips Meal"}},
            {"value": 4, "label": "Season dependent", "dosha": "Vata", "feature_overrides": {"hunger": "Irregular"}},
        ],
    },
    {
        "key": "q7",
        "title": "Digestive Capacity",
        "options": [
            {"value": 1, "label": "Gas, bloating, constipation", "dosha": "Vata", "feature_overrides": {"joints": "Weak"}},
            {"value": 2, "label": "Acidity, loose stools, burning", "dosha": "Pitta", "feature_overrides": {"body_temperature": "More than Normal"}},
            {"value": 3, "label": "Heaviness, sluggish digestion", "dosha": "Kapha", "feature_overrides": {"body_temperature": "Less than Normal"}},
            {"value": 4, "label": "Occasional disturbance", "dosha": None, "feature_overrides": {"body_temperature": "Normal"}},
        ],
    },
    {
        "key": "q8",
        "title": "Food Quantity Preference",
        "options": [
            {"value": 1, "label": "Small & irregular meals", "dosha": "Vata", "feature_overrides": {"eating_habit": "Irregular Chewing"}},
            {"value": 2, "label": "Large meals regularly", "dosha": "Pitta", "feature_overrides": {"eating_habit": "Proper Chewing"}},
            {"value": 3, "label": "Small quantity sufficient", "dosha": "Kapha", "feature_overrides": {"eating_habit": "Improper Chewing"}},
            {"value": 4, "label": "Variable", "dosha": "Vata", "feature_overrides": {"eating_habit": "Irregular Chewing"}},
        ],
    },
    {
        "key": "q9",
        "title": "Taste Preference",
        "options": [
            {"value": 1, "label": "Sweet, sour, salty", "dosha": "Kapha", "feature_overrides": {}},
            {"value": 2, "label": "Sweet, bitter, astringent", "dosha": "Vata", "feature_overrides": {}},
            {"value": 3, "label": "Pungent, bitter, astringent", "dosha": "Pitta", "feature_overrides": {}},
            {"value": 4, "label": "All tastes equally", "dosha": None, "feature_overrides": {}},
        ],
    },
    {
        "key": "q10",
        "title": "Thirst Pattern",
        "options": [
            {"value": 1, "label": "Irregular thirst", "dosha": "Vata", "feature_overrides": {}},
            {"value": 2, "label": "Excessive thirst", "dosha": "Pitta", "feature_overrides": {}},
            {"value": 3, "label": "Low thirst", "dosha": "Kapha", "feature_overrides": {}},
            {"value": 4, "label": "Moderate", "dosha": None, "feature_overrides": {}},
        ],
    },
    {
        "key": "q11",
        "title": "Bowel Habit",
        "options": [
            {"value": 1, "label": "Hard stools, irregular", "dosha": "Vata", "feature_overrides": {"joints": "Weak"}},
            {"value": 2, "label": "Soft, frequent stools", "dosha": "Pitta", "feature_overrides": {"joints": "Healthy"}},
            {"value": 3, "label": "Regular but sluggish", "dosha": "Kapha", "feature_overrides": {"joints": "Heavy"}},
            {"value": 4, "label": "Normal", "dosha": None, "feature_overrides": {"joints": "Healthy"}},
        ],
    },
    {
        "key": "q12",
        "title": "Sweating",
        "options": [
            {"value": 1, "label": "Minimal sweating", "dosha": "Vata", "feature_overrides": {"body_odor": "Negligible"}},
            {"value": 2, "label": "Profuse with odor", "dosha": "Pitta", "feature_overrides": {"body_odor": "Strong"}},
            {"value": 3, "label": "Moderate, no odor", "dosha": "Kapha", "feature_overrides": {"body_odor": "Mild"}},
            {"value": 4, "label": "Seasonal", "dosha": "Vata", "feature_overrides": {"body_odor": "Mild"}},
        ],
    },
    {
        "key": "q13",
        "title": "Sleep Pattern",
        "options": [
            {"value": 1, "label": "Light, disturbed", "dosha": "Vata", "feature_overrides": {"sleep_pattern": "Less"}},
            {"value": 2, "label": "Moderate, interrupted", "dosha": "Pitta", "feature_overrides": {"sleep_pattern": "Moderate"}},
            {"value": 3, "label": "Deep, prolonged", "dosha": "Kapha", "feature_overrides": {"sleep_pattern": "Sleepy"}},
            {"value": 4, "label": "Normal", "dosha": None, "feature_overrides": {"sleep_pattern": "Moderate"}},
        ],
    },
    {
        "key": "q14",
        "title": "Energy Levels",
        "options": [
            {"value": 1, "label": "Quick exhaustion", "dosha": "Vata", "feature_overrides": {"body_energy": "Low"}},
            {"value": 2, "label": "High intensity", "dosha": "Pitta", "feature_overrides": {"body_energy": "High"}},
            {"value": 3, "label": "Steady & enduring", "dosha": "Kapha", "feature_overrides": {"body_energy": "Medium"}},
            {"value": 4, "label": "Variable", "dosha": "Vata", "feature_overrides": {"body_energy": "Low"}},
        ],
    },
    {
        "key": "q15",
        "title": "Mental Activity",
        "options": [
            {"value": 1, "label": "Creative, restless", "dosha": "Vata", "feature_overrides": {"mental_activity": "Restless"}},
            {"value": 2, "label": "Sharp, focused", "dosha": "Pitta", "feature_overrides": {"mental_activity": "Aggressive"}},
            {"value": 3, "label": "Calm, stable", "dosha": "Kapha", "feature_overrides": {"mental_activity": "Stable"}},
            {"value": 4, "label": "Balanced", "dosha": None, "feature_overrides": {"mental_activity": "Stable"}},
        ],
    },
    {
        "key": "q16",
        "title": "Emotional Response",
        "options": [
            {"value": 1, "label": "Fear, anxiety", "dosha": "Vata", "feature_overrides": {"reaction_under_adverse_situations": "Anxiety"}},
            {"value": 2, "label": "Anger, impatience", "dosha": "Pitta", "feature_overrides": {"reaction_under_adverse_situations": "Anger"}},
            {"value": 3, "label": "Attachment, calmness", "dosha": "Kapha", "feature_overrides": {"reaction_under_adverse_situations": "Calm"}},
            {"value": 4, "label": "Balanced emotions", "dosha": None, "feature_overrides": {"reaction_under_adverse_situations": "Calm"}},
        ],
    },
    {
        "key": "q17",
        "title": "Speech Pattern",
        "options": [
            {"value": 1, "label": "Fast, excessive", "dosha": "Vata", "feature_overrides": {"quality_of_voice": "Fast"}},
            {"value": 2, "label": "Sharp, commanding", "dosha": "Pitta", "feature_overrides": {"quality_of_voice": "Deep"}},
            {"value": 3, "label": "Slow, soft", "dosha": "Kapha", "feature_overrides": {"quality_of_voice": "Rough"}},
            {"value": 4, "label": "Normal", "dosha": None, "feature_overrides": {"quality_of_voice": "Deep"}},
        ],
    },
    {
        "key": "q18",
        "title": "Climate Tolerance",
        "options": [
            {"value": 1, "label": "Cold intolerant", "dosha": "Vata", "feature_overrides": {"weather_conditions": "Dislike Cold"}},
            {"value": 2, "label": "Heat intolerant", "dosha": "Pitta", "feature_overrides": {"weather_conditions": "Dislike Heat"}},
            {"value": 3, "label": "Cold & damp intolerant", "dosha": "Kapha", "feature_overrides": {"weather_conditions": "Dislike Moist"}},
            {"value": 4, "label": "Adaptable", "dosha": None, "feature_overrides": {"weather_conditions": "Dislike Cold"}},
        ],
    },
    {
        "key": "q19",
        "title": "Disease Susceptibility",
        "options": [
            {"value": 1, "label": "Joint pain, insomnia", "dosha": "Vata", "feature_overrides": {}},
            {"value": 2, "label": "Skin & acidity disorders", "dosha": "Pitta", "feature_overrides": {}},
            {"value": 3, "label": "Obesity, diabetes", "dosha": "Kapha", "feature_overrides": {}},
            {"value": 4, "label": "Rarely ill", "dosha": None, "feature_overrides": {}},
        ],
    },
    {
        "key": "q20",
        "title": "Post-Meal Response",
        "options": [
            {"value": 1, "label": "Gas, discomfort", "dosha": "Vata", "feature_overrides": {"hunger": "Irregular"}},
            {"value": 2, "label": "Burning, acidity", "dosha": "Pitta", "feature_overrides": {"hunger": "Sudden and Sharp"}},
            {"value": 3, "label": "Heaviness, lethargy", "dosha": "Kapha", "feature_overrides": {"hunger": "Skips Meal"}},
            {"value": 4, "label": "Comfortable", "dosha": None, "feature_overrides": {"hunger": "Irregular"}},
        ],
    },
]


def questionnaire_to_model_features(answers: Dict[str, int]) -> tuple[Dict[str, str | None], Dict[str, int]]:
    scores = {"Vata": 0, "Pitta": 0, "Kapha": 0}
    features: Dict[str, str | None] = {
        "body_frame": None,
        "type_of_hair": None,
        "color_of_hair": None,
        "skin": None,
        "complexion": None,
        "body_weight": None,
        "nails": None,
        "size_and_color_of_the_teeth": None,
        "pace_of_performing_work": None,
        "mental_activity": None,
        "memory": None,
        "sleep_pattern": None,
        "weather_conditions": None,
        "reaction_under_adverse_situations": None,
        "mood": None,
        "eating_habit": None,
        "hunger": None,
        "body_temperature": None,
        "joints": None,
        "nature": None,
        "body_energy": None,
        "quality_of_voice": None,
        "dreams": None,
        "social_relations": None,
        "body_odor": None,
    }

    for question in QUESTIONNAIRE_SPEC:
        key = question["key"]
        selected = answers.get(key)
        option = next((item for item in question["options"] if item["value"] == selected), None)
        if option is None:
            continue

        if option["dosha"] is not None:
            scores[option["dosha"]] += 1

        for feature_name, feature_value in option["feature_overrides"].items():
            features[feature_name] = feature_value

    if features["color_of_hair"] is None:
        features["color_of_hair"] = "Brown"
    if features["nails"] is None:
        features["nails"] = "Pinkish"
    if features["size_and_color_of_the_teeth"] is None:
        features["size_and_color_of_the_teeth"] = "Medium,Yellowish"
    if features["pace_of_performing_work"] is None:
        features["pace_of_performing_work"] = "Medium"
    if features["memory"] is None:
        features["memory"] = "Good Memory"
    if features["mood"] is None:
        features["mood"] = "Changes Slowly"
    if features["nature"] is None:
        features["nature"] = "Forgiving,Grateful"
    if features["dreams"] is None:
        features["dreams"] = "Water"
    if features["social_relations"] is None:
        features["social_relations"] = "Ambivert"

    return features, scores


def dominant_doshas(scores: Dict[str, int], threshold: int = 12) -> List[str]:
    dominant = [dosha for dosha, value in scores.items() if value >= threshold]
    if dominant:
        return dominant

    max_score = max(scores.values())
    return [dosha for dosha, value in scores.items() if value == max_score]


def score_profile_label(scores: Dict[str, int], threshold: int = 12) -> str:
    dominant = dominant_doshas(scores, threshold)
    if len(dominant) == 1:
        return dominant[0]
    return "-".join(sorted(dominant))
