<<<<<<< HEAD
run:
	source ./venv/bin/activate && uvicorn --reload --log-config logging_dev.conf backend.routes.base:app

configure: venv
	source ./venv/bin/activate && pip install -r requirements.dev.txt -r requirements.txt

venv:
	python3.11 -m venv venv

format:
	source ./venv/bin/activate && autoflake -r --in-place --remove-all-unused-imports ./backend
	source ./venv/bin/activate && isort ./backend
	source ./venv/bin/activate && black ./backend
	source ./venv/bin/activate && autoflake -r --in-place --remove-all-unused-imports ./tests
	source ./venv/bin/activate && isort ./tests
	source ./venv/bin/activate && black ./tests
	source ./venv/bin/activate && autoflake -r --in-place --remove-all-unused-imports ./migrations
	source ./venv/bin/activate && isort ./migrations
	source ./venv/bin/activate && black ./migrations

db:
	docker run -d -p 5432:5432 -e POSTGRES_HOST_AUTH_METHOD=trust --name db-backend postgres:15

migrate:
	source ./venv/bin/activate && alembic upgrade head
=======
build:
	docker compose --file ./cicd/docker-compose.yml build

up: start
run: start
start: stop
	docker compose --file ./cicd/docker-compose.yml up --detach

stop:
	docker compose --file ./cicd/docker-compose.yml down

configure:
	cd backend && python3.11 -m venv venv
	cd backend && source ./venv/bin/activate && pip install -r requirements.dev.txt -r requirements.txt
	cd frontend && npm install

format:
	cd backend && source ./venv/bin/activate && autoflake -r --in-place --remove-all-unused-imports ./my_app_api
	cd backend && source ./venv/bin/activate && isort ./my_app_api
	cd backend && source ./venv/bin/activate && black ./my_app_api
	cd frontend && npm run lint
	cd frontend && npm run format
	cd frontend && npm run stylelint
>>>>>>> 7caee3ad6977e3682a01328d35714906a635591b
