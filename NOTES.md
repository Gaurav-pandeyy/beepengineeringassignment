## What broke
- City alias lookup was case-sensitive.
- Experience parsing used the last number in a range.
- Duplicate matching was case-sensitive.

## What changed
- City lookup trims and lowercases names. Experience parsing uses the smallest number. Deduplication uses casefolded keys and normalized cities, keeping the first record. `search()` powers `GET /jobs`, which serves newest matches first from data loaded at startup.

## What was discarded
- Stripping URL tracking parameters was dropped because the dedupe key uses company, title, and city.
