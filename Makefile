.PHONY: setup sample etl dashboard test lint fmt db-up db-down

setup: db-up
	pip install -e ".[dev]"
	glowup init-db

db-up:
	docker compose up -d db

db-down:
	docker compose down

sample:
	glowup sample-data

etl:
	glowup run-all

dashboard:
	streamlit run dashboard/app.py

test:
	pytest -v

lint:
	ruff check .
	black --check .

fmt:
	ruff check --fix .
	black .
