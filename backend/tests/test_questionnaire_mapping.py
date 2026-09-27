"""B1: the UI asks 20 questions; the model takes 25 raw features. Pins how the gap is filled
(AUDIT.md B1, PAPER_ERRATA.md). If someone adds questions, these numbers must be revisited."""
from app.ml.questionnaire import QUESTIONNAIRE_SPEC, questionnaire_to_model_features

CONSTANT_DEFAULTS = {
    "nails": "Pinkish",
    "size_and_color_of_the_teeth": "Medium,Yellowish",
    "pace_of_performing_work": "Medium",
    "memory": "Good Memory",
    "mood": "Changes Slowly",
    "nature": "Forgiving,Grateful",
    "dreams": "Water",
    "social_relations": "Ambivert",
}


def _all_first_options():
    return {q["key"]: q["options"][0]["value"] for q in QUESTIONNAIRE_SPEC}


def test_twenty_questions_feed_twenty_five_features():
    assert len(QUESTIONNAIRE_SPEC) == 20
    features, _ = questionnaire_to_model_features(_all_first_options())
    assert len(features) == 25


def test_only_body_temperature_can_reach_the_model_as_missing():
    # Q7 option 1 sets no body_temperature; the model pipeline's SimpleImputer(most_frequent) fills it.
    features, _ = questionnaire_to_model_features(_all_first_options())
    assert [k for k, v in features.items() if v is None] == ["body_temperature"]


def test_eight_features_are_constants_not_answers():
    answer_driven = {
        f for q in QUESTIONNAIRE_SPEC for o in q["options"] for f in o["feature_overrides"]
    }
    features, _ = questionnaire_to_model_features(_all_first_options())
    never_answered = set(features) - answer_driven
    assert never_answered == set(CONSTANT_DEFAULTS)
    for name, value in CONSTANT_DEFAULTS.items():
        assert features[name] == value
