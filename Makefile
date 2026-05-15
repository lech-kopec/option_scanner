.PHONY: build scanner dashboard down logs clean rebuild full help

# ========================= CONFIG =========================
IMAGE_NAME = options-scanner

help:
	@echo "=== Available Commands ==="
	@echo "make build          - Build/Update Docker image"
	@echo "make scanner        - Run scanner only (fetch new options)"
	@echo "make dashboard      - Start Streamlit dashboard"
	@echo "make down           - Stop all containers"
	@echo "make logs           - Show logs"
	@echo "make rebuild        - Rebuild image + run scanner"
	@echo "make full           - Rebuild + scanner + dashboard"

build:
	docker compose build

scanner:
	docker compose run --rm options-scanner python scanner.py

dashboard:
	docker compose run --rm -p 8501:8501 options-scanner streamlit run dashboard.py --server.port=8501 --server.address=0.0.0.0

rebuild: build scanner

full: build scanner dashboard

down:
	docker compose down

logs:
	docker compose logs -f

clean:
	docker compose down -v --rmi all --remove-orphans
