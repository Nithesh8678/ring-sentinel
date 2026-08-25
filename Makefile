.PHONY: setup data train eval test api snapshot clean all

PY := .venv/bin/python
PIP := .venv/bin/pip

setup:
	python3.11 -m venv .venv
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements.in
	$(PIP) freeze > requirements.txt
	@echo "Pinned deps written to requirements.txt"

data:
	$(PY) -m src.data.generate

train:
	$(PY) -m src.model.train

eval:
	$(PY) scripts/evaluate.py

test:
	.venv/bin/pytest -q

api:
	.venv/bin/uvicorn src.api.main:app --reload --port 8000

snapshot:
	$(PY) scripts/export_snapshot.py

all: data train eval test

clean:
	rm -rf data/*.duckdb artifacts/* reports/*.json
