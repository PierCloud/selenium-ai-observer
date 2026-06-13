.PHONY: install test compile compose-config build run smoke

install:
	pip install -r requirements.txt
	pip install -r requirements-dev.txt

test:
	pytest -q

compile:
	python -m compileall app tests

compose-config:
	docker compose config

build:
	docker build -t selenium-ai-observer:local .

run:
	docker compose up --build

smoke:
	pwsh ./scripts/smoke.ps1
