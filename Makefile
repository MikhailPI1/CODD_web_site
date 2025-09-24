PHONY: backend admin_panel run stop

back:
	uvicorn --reload --log-config logging_dev.conf backend.routes.base:app

admin:
	cd admin_panel && python app.py

run:
	uvicorn --reload --log-config logging_dev.conf backend.routes.base:app &
	sleep 3
	cd admin_panel && python app.py

stop:
	pkill -f "uvicorn" || true
	pkill -f "python app.py" || true


configure: venv
	source ./venv/bin/activate && pip install -r requirements.dev.txt -r requirements.txt

venv:
	python3.11 -m venv venv

format:
	autoflake -r --in-place --remove-all-unused-imports ./admin_panel
	isort ./admin_panel
	black ./admin_panel
	autoflake -r --in-place --remove-all-unused-imports ./backend
	isort ./backend
	black ./backend
	autoflake -r --in-place --remove-all-unused-imports ./tests
	isort ./tests
	black ./tests
	autoflake -r --in-place --remove-all-unused-imports ./migrations
	isort ./migrations
	black ./migrations

db:
	docker run -d -p 5432:5432 -e POSTGRES_HOST_AUTH_METHOD=trust --name db-backend postgres:15

migrate:
	./venv/bin/activate && alembic upgrade head
