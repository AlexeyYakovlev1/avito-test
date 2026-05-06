up:
	docker-compose up --build

down:
	docker-compose down -v

test:
	docker-compose exec app pytest

seed:
	docker-compose exec app python seed.py

lint:
	docker-compose exec app ruff check src/

lint_fix:
	docker-compose exec app ruff check src/ --fix
