.PHONY: help build run test clean docker-build docker-run docker-stop

help:
	@echo "Available commands:"
	@echo "  make build        - Build the project"
	@echo "  make run          - Run the service locally"
	@echo "  make test         - Run tests"
	@echo "  make clean        - Clean build artifacts"
	@echo "  make docker-build - Build Docker image"
	@echo "  make docker-run   - Run with Docker Compose"
	@echo "  make docker-stop  - Stop Docker Compose"

build:
	cargo build --release

run:
	cargo run --release

test:
	cargo test

clean:
	cargo clean
	rm -rf converted/*.csv

docker-build:
	docker build -t json-to-csv-service:latest .

docker-run:
	docker-compose up -d

docker-stop:
	docker-compose down

docker-logs:
	docker-compose logs -f
