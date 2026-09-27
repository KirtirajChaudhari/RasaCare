"""A1: landing-page counts come from the database, never a hardcoded fallback."""
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.database import get_db
from app.routers import stats


class _FakeSession:
    def __init__(self, values):
        self._values = iter(values)

    def scalar(self, _stmt):
        return next(self._values)


def _client(values):
    app = FastAPI()
    app.include_router(stats.router, prefix="/stats")
    app.dependency_overrides[get_db] = lambda: _FakeSession(values)
    return TestClient(app)


def test_counts_are_whatever_the_db_returns():
    assert _client([699, 741]).get("/stats/counts").json() == {"herbs": 699, "recipes": 741}


def test_empty_tables_report_zero_not_a_made_up_number():
    assert _client([None, None]).get("/stats/counts").json() == {"herbs": 0, "recipes": 0}
