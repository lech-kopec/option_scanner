.PHONY: build up down logs shell clean rebuild help

IMAGE_NAME = ib-options-scanner
CONTAINER_NAME = options-scanner

help:
	@echo "=== IB Options Scanner Docker Commands ==="
	@echo "make build	 - Build the Docker image"
	@echo "make up		- Start the scanner"
	@echo "make down	  - Stop the container"
	@echo "make logs	  - View logs"
	@echo "make shell	 - Open shell in container"
	@echo "make clean	 - Remove container + image"
	@echo "make rebuild   - Rebuild and run"

build:
	docker compose build --no-cache

up:
	docker compose up --build

down:
	docker compose down

logs:
	docker compose logs -f

shell:
	docker compose exec options-scanner bash || echo "Container not running. Use 'make up' first."

clean:
	docker compose down -v --rmi all --remove-orphans 2>/dev/null || true

rebuild: clean build up

# One-shot run (build + run then remove)
run:
	docker compose run --rm --build options-scanner

# Alternative for older Docker Compose
up-legacy:
	docker-compose up --build
