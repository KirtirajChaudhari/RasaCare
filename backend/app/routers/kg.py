from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.services.kg_service import KGService, normalize_dosha

router = APIRouter()


# ---------------------------------------------------------------------------
# Food endpoints (all 4 relation types)
# ---------------------------------------------------------------------------

@router.get("/foods/aggravating/{dosha}")
def foods_aggravating_dosha(dosha: str):
    try:
        normalized = normalize_dosha(dosha)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    service = KGService()
    try:
        items = service.get_foods_aggravating_dosha(normalized)
        return {"dosha": normalized, "relation": "aggravates", "foods": items}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"KG query failed: {exc}") from exc
    finally:
        service.close()


@router.get("/foods/pacifying/{dosha}")
def foods_pacifying_dosha(dosha: str):
    try:
        normalized = normalize_dosha(dosha)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    service = KGService()
    try:
        items = service.get_foods_pacifying_dosha(normalized)
        return {"dosha": normalized, "relation": "pacifies", "foods": items}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"KG query failed: {exc}") from exc
    finally:
        service.close()


@router.get("/foods/increasing/{dosha}")
def foods_increasing_dosha(dosha: str):
    try:
        normalized = normalize_dosha(dosha)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    service = KGService()
    try:
        items = service.get_foods_increasing_dosha(normalized)
        return {"dosha": normalized, "relation": "increases", "foods": items}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"KG query failed: {exc}") from exc
    finally:
        service.close()


@router.get("/foods/reducing/{dosha}")
def foods_reducing_dosha(dosha: str):
    try:
        normalized = normalize_dosha(dosha)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    service = KGService()
    try:
        items = service.get_foods_reducing_dosha(normalized)
        return {"dosha": normalized, "relation": "reduces", "foods": items}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"KG query failed: {exc}") from exc
    finally:
        service.close()


# ---------------------------------------------------------------------------
# Herb endpoints (all 4 relation types)
# ---------------------------------------------------------------------------

@router.get("/herbs/pacifying/{dosha}")
def herbs_pacifying_dosha(dosha: str):
    try:
        normalized = normalize_dosha(dosha)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    service = KGService()
    try:
        items = service.get_herbs_pacifying_dosha(normalized)
        return {"dosha": normalized, "relation": "pacifies", "herbs": items}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"KG query failed: {exc}") from exc
    finally:
        service.close()


@router.get("/herbs/aggravating/{dosha}")
def herbs_aggravating_dosha(dosha: str):
    try:
        normalized = normalize_dosha(dosha)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    service = KGService()
    try:
        items = service.get_herbs_aggravating_dosha(normalized)
        return {"dosha": normalized, "relation": "aggravates", "herbs": items}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"KG query failed: {exc}") from exc
    finally:
        service.close()


@router.get("/herbs/increasing/{dosha}")
def herbs_increasing_dosha(dosha: str):
    try:
        normalized = normalize_dosha(dosha)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    service = KGService()
    try:
        items = service.get_herbs_increasing_dosha(normalized)
        return {"dosha": normalized, "relation": "increases", "herbs": items}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"KG query failed: {exc}") from exc
    finally:
        service.close()


@router.get("/herbs/reducing/{dosha}")
def herbs_reducing_dosha(dosha: str):
    try:
        normalized = normalize_dosha(dosha)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    service = KGService()
    try:
        items = service.get_herbs_reducing_dosha(normalized)
        return {"dosha": normalized, "relation": "reduces", "herbs": items}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"KG query failed: {exc}") from exc
    finally:
        service.close()


# ---------------------------------------------------------------------------
# Explanation & scoring endpoints
# ---------------------------------------------------------------------------

@router.get("/explain/{food}/{dosha}")
def explain_food_dosha(food: str, dosha: str):
    """Return all KG relations between a food/herb and a dosha with sources."""
    try:
        normalized = normalize_dosha(dosha)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    service = KGService()
    try:
        records = service.explain_food_dosha(food, normalized)
        return {"food": food, "dosha": normalized, "relations": records}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"KG query failed: {exc}") from exc
    finally:
        service.close()


@router.get("/score/{food}/{prakriti}")
def score_food(food: str, prakriti: str):
    """Return KG compatibility score for a food given a prakriti string."""
    service = KGService()
    try:
        score = service.score_food(food, prakriti)
        return {"food": food, "prakriti": prakriti, "kg_score": score}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"KG query failed: {exc}") from exc
    finally:
        service.close()


@router.get("/stats")
def graph_stats():
    """Return node and relationship counts from the Knowledge Graph."""
    service = KGService()
    try:
        stats = service.graph_stats()
        return stats
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"KG query failed: {exc}") from exc
    finally:
        service.close()
