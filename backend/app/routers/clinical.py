from fastapi import APIRouter, HTTPException
from app.data.conditions_registry import CONDITION_REGISTRY

router = APIRouter()


@router.get("/conditions")
def list_conditions():
    """
    Returns the canonical list of 13 Joshi-PDF-backed clinical conditions.
    Used by the frontend MedicalConditionsStep to render the condition selector.
    """
    return {
        "conditions": CONDITION_REGISTRY,
        "total": len(CONDITION_REGISTRY),
        "source": "Dr. Kedar Joshi (BAMS MD), Shree Arogyam Ayurved Healthcare, Nashik",
        "evidence_level": "clinical_expert",
    }


@router.get("/conditions/{condition_code}/rules")
def get_condition_rules(condition_code: str):
    """Returns pathya/apathya rule list for a specific condition (used for UI detail view)."""
    from app.services.pathya_loader import load_rules
    rules = load_rules()
    code = condition_code.upper()
    if code not in rules:
        raise HTTPException(status_code=404, detail=f"Condition {code} not found")
    return {
        "condition_code": code,
        "pathya_count":  len(rules[code]["pathya"]),
        "apathya_count": len(rules[code]["apathya"]),
        "pathya":  rules[code]["pathya"],
        "apathya": rules[code]["apathya"],
    }
