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
