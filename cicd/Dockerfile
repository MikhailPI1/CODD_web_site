FROM node:18 AS build-docs
WORKDIR /app

ADD ./docs /app/input-folder
RUN npm i @doc-tools/docs -g && \
    yfm -i /app/input-folder -o /app/output-folder


FROM node:18 AS build-ui
WORKDIR /app

COPY ./frontend/package.json ./frontend/package-lock.json ./
RUN npm ci

COPY ./frontend ./
RUN npm run build


FROM tiangolo/uvicorn-gunicorn-fastapi:python3.11

ARG APP_VERSION=dev
ENV APP_VERSION=${APP_VERSION}
ENV APP_NAME=backend
ENV APP_MODULE=backend.routes:app
ENV MAX_WORKERS=1


RUN apt-get update && apt-get install -y nginx


COPY ./backend/requirements.txt ./back_end/pyproject.toml /app/
RUN pip install -U -r /app/requirements.txt


COPY ./backend/backend /app/backend
COPY ./backend/alembic.ini /app/
COPY ./backend/migrations /app/migrations/


COPY --from=build-docs /app/output-folder /app/docs
COPY --from=build-ui /app/dist /app/ui


ADD ./cicd/nginx.conf /etc/nginx/nginx.conf
RUN mkdir -p /usr/share/nginx/logs/ && \
    touch /usr/share/nginx/logs/error.log


RUN echo "#!/usr/bin/env sh\nnginx" > /app/prestart.sh && \
    chmod +x /app/prestart.sh

ENV GUNICORN_CMD_ARGS="-b 0.0.0.0:8000 --log-level debug"
