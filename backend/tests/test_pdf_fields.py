"""E4/F1: what the prescription PDF prints."""
import io

from pypdf import PdfReader

from app.services.pdf_service import PdfService
from app.services.recommendation.EXPLAINABILITY_ENGINE import RECOMMENDATION_DISCLAIMER

PLAN = {
    "prakriti": "Kapha",
    "meals": {"breakfast": {"items": ["Moong dal chilla"], "item_scores": [], "effective_calories": 210}},
    "nutritional_summary": {"total_daily_calories": 210, "total_macros": {"protein": 12, "carbs": 25, "fats": 6, "fiber": 4}},
}


def _pdf_text(doctor_info=None, patient_info=None) -> str:
    service = PdfService.__new__(PdfService)  # no Supabase client needed to render
    pdf = service.generate_diet_pdf(PLAN, doctor_info=doctor_info or {}, patient_info=patient_info or {})
    text = " ".join(page.extract_text() for page in PdfReader(io.BytesIO(pdf)).pages)
    return " ".join(text.split())


def test_pdf_has_disclaimer():
    text = _pdf_text()
    assert " ".join(RECOMMENDATION_DISCLAIMER.split()[:12]) in text


def test_pdf_prints_gender_condition_names_and_demo_marker():
    from app.data.conditions_registry import condition_display_name

    text = _pdf_text(
        doctor_info={"name": "Dummy", "registration_number": "MH-2019-12345"},
        patient_info={"name": "Demo Patient B", "gender": "Female", "age": "47",
                      "conditions": condition_display_name("KESHAVYADHI")},
    )
    assert "Female" in text
    assert "Hair & Scalp Disorders (Keshavyadhi)" in text
    assert "KESHAVYADHI" not in text
    assert "DEMO" in text and "not a real registration" in text


def test_real_registration_gets_no_demo_marker():
    text = _pdf_text(doctor_info={"name": "A Real Doctor", "registration_number": "MMC-2011-4471", "email": "dr@clinic.in"})
    assert "not a real registration" not in text


def test_condition_display_names():
    from app.data.conditions_registry import condition_display_name

    assert condition_display_name("keshavyadhi") == "Hair & Scalp Disorders (Keshavyadhi)"
    assert condition_display_name("VATA") == "Vata Prakriti"          # ayurvedic name already in the English name
    assert condition_display_name("UNKNOWN_CODE") == "UNKNOWN_CODE"


def test_pdf_route_passes_gender():
    import inspect
    from app.routers import diet

    src = inspect.getsource(diet.generate_pdf)
    assert '"gender": patient.gender' in src
    assert "condition_display_name" in src
