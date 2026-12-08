# Fresher Job Feed

This FastAPI service serves the 325 fictional listings from the Beep starter dataset in `data/jobs.json`. It loads the dataset when the app starts.

## Run locally

From this directory with Python 3.10 or newer:

```sh
python -m pip install -r requirements.txt
python -m uvicorn main:app
```

Open `http://127.0.0.1:8000/docs` to try `GET /jobs`. The endpoint accepts `city`, `q` (a case-insensitive title substring), and `fresher_only` (default `true`). It keeps the first occurrence of each company, role, and city combination before filtering, then returns the newest matches first.

```text
GET /jobs?city=Pune&q=analyst
GET /jobs?fresher_only=false
```

## Test

```sh
python -m pytest -q
```

The test suite includes the original starter tests and added tests for search and the HTTP endpoint.
