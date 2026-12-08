"""Tiny job feed for freshers. Read data/jobs.json, clean it, and filter it."""
import json
import re

CITY_ALIASES = {
    "bangalore": "Bengaluru",
    "gurgaon": "Gurugram",
    "delhi": "New Delhi",
    "navi mumbai": "Mumbai",
}


def load(path="data/jobs.json"):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def normalize_city(city):
    name = city.strip().lower()
    return CITY_ALIASES.get(name, name.title())


def min_years(experience):
    """Smallest number of years a post accepts. 'Fresher'/'Internship' = 0."""
    if experience is None:
        return None
    wording = experience.casefold()
    if "fresher" in wording or "intern" in wording:
        return 0
    return min(map(int, re.findall(r"\d+", wording)), default=None)


def is_fresher(job):
    """A post is for freshers if it accepts 0 or 1 years."""
    years = min_years(job.get("experience"))
    return years is not None and years <= 1


def dedupe(jobs):
    """Remove the same post listed twice (same company + title + city)."""
    unique = {}
    for job in jobs:
        city = job.get("city")
        if city is None:
            continue
        key = (
            job["company"].strip().casefold(),
            job["title"].strip().casefold(),
            normalize_city(city).casefold(),
        )
        unique.setdefault(key, job)
    return list(unique.values())


def fresher_feed(jobs):
    return [dict(j, city=normalize_city(j["city"])) for j in dedupe(jobs) if is_fresher(j)]


def search(jobs, city=None, role_contains=None, fresher_only=True):
    city_filter = normalize_city(city) if city is not None else None
    role_filter = (role_contains or "").strip().casefold()

    matches = []
    for job in dedupe(jobs):
        if city_filter is not None and normalize_city(job["city"]) != city_filter:
            continue
        if role_filter and role_filter not in job["title"].strip().casefold():
            continue
        if fresher_only and not is_fresher(job):
            continue
        matches.append(job)

    return sorted(matches, key=lambda job: job["posted_on"], reverse=True)
