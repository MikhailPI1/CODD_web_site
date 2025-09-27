from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi_sqlalchemy import DBSessionMiddleware
from logger_middleware import LoggerMiddleware

from backend import __version__
from backend.routes.admin_document import admin_document
from backend.routes.auth import auth
from backend.routes.document import document
from backend.routes.posts import posts
from backend.routes.section import sections
from backend.settings import Settings, get_settings


settings: Settings = get_settings()
app = FastAPI(
    title='Сайт ЦОДД',
    description='Что-то с чем-то.',
    version=__version__,
    root_path=settings.ROOT_PATH if __version__ != 'dev' else '/',
    docs_url=None if __version__ != 'dev' else '/docs',
    redoc_url=None,
)


app.add_middleware(
    DBSessionMiddleware,
    db_url=str(settings.DB_DSN),
    engine_args={"pool_pre_ping": True, "isolation_level": "AUTOCOMMIT"},
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ALLOW_ORIGINS,
    allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
    allow_methods=settings.CORS_ALLOW_METHODS,
    allow_headers=settings.CORS_ALLOW_HEADERS,
)

app.include_router(auth)
app.include_router(document)
app.include_router(admin_document)
app.include_router(sections)
app.include_router(posts)

if __version__ != 'dev':
    app.add_middleware(LoggerMiddleware, service_id=settings.SERVICE_ID)
