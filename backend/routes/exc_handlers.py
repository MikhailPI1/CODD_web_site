import starlette.requests
from starlette.responses import JSONResponse

from backend.exceptions import AlreadyExists, ErrorTypeFormat, LoginAlreadyExist, ObjectNotFound, TypeErrorCSV, WrongLoginOrPassword, UserIsNotActive
from backend.schemas.base import StatusResponseModel

from .base import app


@app.exception_handler(ObjectNotFound)
async def not_found_handler(req: starlette.requests.Request, exc: ObjectNotFound):
    return JSONResponse(
        content=StatusResponseModel(status="Error", message=exc.eng, ru=exc.ru).model_dump(), status_code=404
    )


@app.exception_handler(AlreadyExists)
async def already_exists(req: starlette.requests.Request, exc: ObjectNotFound):
    return JSONResponse(
        content=StatusResponseModel(status="Error", message=exc.eng, ru=exc.ru).model_dump(), status_code=409
    )


@app.exception_handler(TypeErrorCSV)
async def type_error_csv(req: starlette.requests.Request, exc: TypeErrorCSV):
    return JSONResponse(
        content=StatusResponseModel(status="Error", message=exc.eng, ru=exc.ru).model_dump(), status_code=400
    )


@app.exception_handler(ErrorTypeFormat)
async def error_type_format(req: starlette.requests.Request, exc: ErrorTypeFormat):
    return JSONResponse(
        content=StatusResponseModel(status="Error", message=exc.eng, ru=exc.ru).model_dump(), status_code=400
    )


@app.exception_handler(LoginAlreadyExist)
async def login_already_exist(req: starlette.requests.Request, exc: LoginAlreadyExist):
    return JSONResponse(
        content=StatusResponseModel(status="Error", message=exc.eng, ru=exc.ru).model_dump(), status_code=400
    )


@app.exception_handler(WrongLoginOrPassword)
async def wrong_login_or_password(req: starlette.requests.Request, exc: WrongLoginOrPassword):
    return JSONResponse(
        content=StatusResponseModel(status="Error", message=exc.eng, ru=exc.ru).model_dump(), status_code=401
    )


@app.exception_handler(UserIsNotActive)
async def user_is_not_active(req: starlette.requests.Request, exc: UserIsNotActive):
    return JSONResponse(
        content=StatusResponseModel(status="Error", message=exc.eng, ru=exc.ru).model_dump(), status_code=400
    )