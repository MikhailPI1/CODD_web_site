from typing import Type

from backend.settings import get_settings


setting = get_settings()


class ApiError(Exception):
    eng: str
    ru: str

    def __init__(self, eng: str, ru: str) -> None:
        self.eng = eng
        self.ru = ru
        super().__init__(eng)


class ObjectNotFound(ApiError):
    def __init__(self, obj: type, obj_id_or_name: int | str):
        super().__init__(
            f"Object {obj.__name__} {obj_id_or_name=} not found",
            f"Объект {obj.__name__}  с идентификатором {obj_id_or_name} не найден",
        )


class AlreadyExists(ApiError):
    def __init__(self, obj: type, obj_id_or_name: int | str):
        super().__init__(
            f"Object {obj.__name__}, {obj_id_or_name=} already exists",
            f"Объект {obj.__name__} с идентификатором {obj_id_or_name=} уже существует",
        )


class TypeErrorCSV(ApiError):
    def __init__(self, obj_id_or_name: int | str):
        super().__init__(
            f"Incorrect csv file format {obj_id_or_name=}",
            f"Неверный формат csv файла {obj_id_or_name=}",
        )


class ForbiddenAction(ApiError):
    def __init__(self, type: Type):
        super().__init__(f"Forbidden action with {type.__name__}", f"Запрещенное действие с объектом {type.__name__}")


class ForbiddenSymbol(ApiError):
    def __init__(self):
        super().__init__(
            f"The comment contains forbidden symbols. Letters of English and Russian languages, numbers and punctuation marks are allowed",
            f"Комментарий содержит запрещенный символ. Разрешены буквы английского и русского языков, цифры и знаки препинания",
        )


class UpdateError(ApiError):
    def __init__(self, msg: str):
        super().__init__(
            f"{msg} Conflict with update a resource that already exists or has conflicting information.",
            f"{msg} Конфликт с обновлением ресурса, который уже существует или имеет противоречивую информацию.",
        )


class ErrorTypeFormat(ApiError):
    def __init__(self, type: str):
        super().__init__(
            f"The {type=} format is not supported.{', '.join(setting.ALLOWED_EDITOR_FILE_TYPES)}",
            f"Формат {type=} не поддерживается. {', '.join(setting.ALLOWED_EDITOR_FILE_TYPES)}",
        )


class LoginAlreadyExist(ApiError):
    def __init__(self, type: str):
        super().__init__(
            f"Login {type} already exist.",
            f"Логин {type} уже существует.",
        )


class WrongLoginOrPassword(ApiError):
    def __init__(self):
        super().__init__(
            f"Wrong Login or Password",
            f"Неверный Логин или Пароль.",
        )


class UserIsNotActive(ApiError):
    def __init__(self, type: str):
        super().__init__(
            f"User {type} is not active.",
            f"Пользователь {type} отключен.",
        )


class UserNotHaveDocument(ApiError):
    def __init__(self, type: int):
        super().__init__(
            f"User {type} have't documents.",
            f"Пользователь {type} добавлял документов.",
        )


class LowToleranceLevel(ApiError):
    def __init__(
        self,
    ):
        super().__init__(
            f"You have insufficient security level.",
            f"У вас недостаточный уровень допуска.",
        )


class TooLargeSize(ApiError):
    def __init__(
        self,
    ):
        super().__init__(
            f'Content too large, {setting.MAX_FILE_SIZE} bytes allowed',
            f'Слишком большой размер файла, допустимый {setting.MAX_FILE_SIZE}',
        )
