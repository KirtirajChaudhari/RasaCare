"""E3: an override without a rationale is rejected, and the rationale reaches the audit log."""
import uuid

import pytest
from pydantic import ValidationError

from app.routers.diet import _override_audit
from app.schemas.diet_plan import SaveEditedDietPlanRequest, WarningOverrideItem


def test_override_without_rationale_is_rejected():
    for reason in (None, "", "   "):
        with pytest.raises(ValidationError, match="rationale"):
            WarningOverrideItem(index=0, overridden=True, reason=reason)


def test_unoverridden_items_need_no_rationale():
    assert WarningOverrideItem(index=0, overridden=False).reason is None


def test_rationale_is_written_to_the_audit_details():
    payload = SaveEditedDietPlanRequest(
        patient_id=uuid.uuid4(),
        original_plan_id=uuid.uuid4(),
        source_version_id=uuid.uuid4(),
        meals={"breakfast": [], "lunch": [], "dinner": []},
        overrides={
            "kg": [{"index": 0, "overridden": True, "reason": "  Patient tolerates curd in small amounts  "}],
            "viruddha": [{"index": 1, "overridden": False}],
        },
    )
    kg = [{"type": "kg_conflict", "message": "Avoid 'Curd' because it aggravates Kapha (source: KG)"}]
    viruddha = ["Incompatible combination: banana + milk", "Opposing potency in one meal: ..."]
    assert _override_audit(payload, kg, viruddha) == [{
        "kind": "kg",
        "index": 0,
        "warning": "Avoid 'Curd' because it aggravates Kapha (source: KG)",
        "rationale": "Patient tolerates curd in small amounts",
    }]
