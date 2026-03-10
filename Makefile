### Local developement

.PHONY: dev tests lint checkstyle coverage docs

build:
	uv build
run:
	@echo 🚀 Starting application...
	FLASK_ENV=development FLASK_APP=lib/glow uv run flask run -h 0.0.0.0

dev:
	@echo ⚙️ Setting up dev environment and dependencies...
	uv sync --extra dev

tests:
	$(MAKE) lint
	$(MAKE) checkstyle
	$(MAKE) coverage

lint:
	@echo 💠 Linting code...
	uv run tox -e lint

checkstyle:
	@echo ✅ Validating checkstyle...
	uv run tox -e checkstyle

coverage:
	@echo 🔍️  Run test coverage...
	uv run tox -e coverage

docs:
	@echo 📚 Generate documentation using sphinx...
	uv run tox -e docs
