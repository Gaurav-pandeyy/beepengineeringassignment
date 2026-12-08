import json
from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

import main
from jobfeed import feed


def make_job(job_id, title, city, experience, date):
    return {
        "id": job_id,
        "title": title,
        "company": "Example Labs",
        "city": city,
        "experience": experience,
        "posted_on": date,
        "url": f"https://jobs.example.com/{job_id}",
    }


@pytest.fixture
def listings():
    return [
        make_job("pune", " Data Analyst ", "PUNE", "0-2 yrs", "2026-11-16"),
        make_job("bengaluru", "Backend Intern", "Bengaluru", "Intern", "2026-11-20"),
        make_job("senior", "Senior Data Analyst", "Pune", "5+ years", "2026-11-23"),
    ]


@pytest.mark.parametrize(
    ("city", "expected"),
    [
        (" BANGALORE ", "Bengaluru"),
        (" delhi ", "New Delhi"),
        ("GURGAON", "Gurugram"),
        ("Navi Mumbai", "Mumbai"),
        ("PUNE", "Pune"),
    ],
)
def test_normalize_city(city, expected):
    assert feed.normalize_city(city) == expected


@pytest.mark.parametrize(
    ("experience", "expected"),
    [
        ("1 year", 1),
        ("5+ years", 5),
        ("0-2 yrs", 0),
        ("1-3 years", 1),
        ("0 to 1 year", 0),
        ("3 or 1 year", 1),
        ("Open to FRESHERS; 2 years preferred", 0),
        ("Previously an Intern, 2 years preferred", 0),
        ("unknown", None),
        (None, None),
    ],
)
def test_min_years(experience, expected):
    assert feed.min_years(experience) == expected


@pytest.mark.parametrize(("experience", "expected"), [("1 year", True), ("2 years", False), (None, False)])
def test_is_fresher(experience, expected):
    assert feed.is_fresher({"experience": experience}) is expected


def test_dedupe_keeps_first_across_case_aliases_and_dates(listings):
    original = listings[1]
    duplicate = {
        **original,
        "company": " EXAMPLE LABS ",
        "title": " BACKEND INTERN ",
        "city": " Bangalore ",
        "posted_on": "2026-11-24",
        "url": original["url"] + "?source=tracking",
    }
    assert feed.dedupe([original, duplicate]) == [original]


def test_search_dedupes_before_filtering():
    original = make_job("first", "Analyst", "Delhi", "3 years", "2026-11-16")
    duplicate = make_job("second", "Analyst", "New Delhi", "0 years", "2026-11-20")
    missing_city = {key: value for key, value in duplicate.items() if key != "city"}
    assert feed.search([original, duplicate, missing_city]) == []
    assert feed.search([original, duplicate, missing_city], fresher_only=False) == [original]


def test_search_filters_and_sorts_without_mutating_input(listings):
    original = deepcopy(listings)
    assert feed.search([]) == []
    assert feed.search(listings, city="Unknown") == []
    assert feed.search(listings, city="Pune", role_contains="aNaLySt") == [listings[0]]
    assert feed.search(listings) == [listings[1], listings[0]]
    assert feed.search(listings, fresher_only=False) == [listings[2], listings[1], listings[0]]
    assert listings == original


def test_fresher_feed_keeps_input_order_and_normalizes_city(listings):
    assert feed.fresher_feed(listings) == [{**listings[0], "city": "Pune"}, listings[1]]
    assert listings[0]["city"] == "PUNE"


def test_jobs_api_loads_once_and_supports_filters(listings, tmp_path, monkeypatch):
    path = tmp_path / "jobs.json"
    path.write_text(json.dumps(listings), encoding="utf-8")
    monkeypatch.setattr(main, "_JOBS_PATH", path)

    with TestClient(main.app) as client:
        path.unlink()
        cases = [
            ("", ["bengaluru", "pune"]),
            ("?city=Pune&q=analyst", ["pune"]),
            ("?city=Bangalore", ["bengaluru"]),
            ("?q=ANALYST", ["pune"]),
            ("?fresher_only=false", ["senior", "bengaluru", "pune"]),
            ("?city=Unknown", []),
            ("?q=", ["bengaluru", "pune"]),
        ]
        for query, expected_ids in cases:
            response = client.get(f"/jobs{query}")
            assert response.status_code == 200
            assert response.headers["content-type"].startswith("application/json")
            assert [job["id"] for job in response.json()] == expected_ids
