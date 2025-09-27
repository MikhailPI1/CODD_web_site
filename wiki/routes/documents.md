# Documents API (`routes/document.py`)

Эндпоинты FastAPI для работы с документами. Позволяют загружать, хранить, получать, удалять и скачивать файлы для пользователей с ролями `admin` и `editor`.

---

## Общая информация
- **Префикс маршрутов:** `/documents`
- **Тег:** `documents`
- **Авторизация:** через `Depends(get_current_user)`
- **Хранилище:** PostgreSQL (через SQLAlchemy)
- **Максимальный размер файла:** `settings.MAX_FILE_SIZE`
- **Разрешённые типы файлов:**  
  - Админ: `settings.ALLOWED_ADMIN_FILE_TYPES`  
  - Редактор: `settings.ALLOWED_EDITOR_FILE_TYPES`

---

## Функции утилит

### `get_file_type(filename: str) -> FileType`
Определяет тип файла по расширению.  
**Выбрасывает:** `ErrorTypeFormat`, если тип неизвестен.

### `validate_file_type(filename: str, user_role: str) -> bool`
Проверяет, разрешён ли тип файла для роли пользователя.

### `get_allowed_file_types(user_role: str) -> list`
Возвращает список разрешённых типов файлов для указанной роли.

---

## Эндпоинты

### 📤 Загрузка документа

#### `POST /upload`
Загрузка документа (`admin` или `editor`).  

**Параметры формы:**
- `file` — файл (обязательно)  
- `description` — описание (опц.)  

**Логика:**
- Проверка типа и размера файла
- Сохранение на диск
- Создание записи в `Document`
- Создание записи в `AdminDocument` (для admin) или `EditorDocument` (для editor)

**Возврат:** `DocumentResponse`

---

### 📄 Получение документов

#### `GET /`
Получить все документы текущего пользователя.  

**Возврат:** `ListDocumentResponse`

#### `GET /{document_id}`
Получить конкретный документ по ID.  

**Возврат:** `DocumentResponse`  
**Ошибки:** `ObjectNotFound` если документ не найден.

#### `GET /all/{user_id}`
Получить документы конкретного пользователя (для админов/редакторов с доступом).  

**Возврат:** `ListDocumentResponse`  
**Ошибки:** `UserNotHaveDocument` если документов нет.

#### `GET /admin/all`
Получить все документы (только для админов).  

**Возврат:** `ListDocumentResponse`  
**Ошибки:** `LowToleranceLevel` при отсутствии прав.

---

### 🗑 Удаление документа

#### `DELETE /{document_id}`
Удаляет документ пользователя.  
- Удаляет файл с диска  
- Удаляет записи в `Document`, `AdminDocument` или `EditorDocument`

**Возврат:** `StatusResponseModel`  

**Ошибки:**  
- `ObjectNotFound` — если документ не найден  
- `HTTP 500` — при ошибке удаления

---

### 📥 Скачивание документа

#### `GET /download/{document_id}`
Скачивание документа.  
- Пользователь может скачать только свои документы  
- Админ может скачать любой документ  

**Возврат:** `FileResponse` с оригинальным именем файла  
**Ошибки:**  
- `ObjectNotFound` — если документ не найден  
- `HTTP 404` — если файл отсутствует на диске

---

## Ошибки
- `ErrorTypeFormat` — неподдерживаемый тип файла  
- `TooLargeSize` — превышен лимит размера файла  
- `ObjectNotFound` — документ не найден  
- `UserNotHaveDocument` — у пользователя нет документов  
- `LowToleranceLevel` — недостаточно прав  

---

## Примеры запросов

### Загрузка документа
```bash
curl -X POST "http://localhost:8000/documents/upload" \
  -H "Authorization: Bearer <token>" \
  -F "file=@report.pdf" \
  -F "description=Monthly report"
```

## Получение своих документов
```bash
curl -X GET "http://localhost:8000/documents/" \
  -H "Authorization: Bearer <token>"
```

## Скачивание документа
```bash
curl -X GET "http://localhost:8000/documents/download/1" \
  -H "Authorization: Bearer <token>" \
  --output report.pdf
```

## Удаление документа
```bash
curl -X DELETE "http://localhost:8000/documents/1" \
  -H "Authorization: Bearer <token>"
```

## Получение документов другого пользователя (только для админов)
```bash
curl -X GET "http://localhost:8000/documents/all/123" \
  -H "Authorization: Bearer <token>"
```

## Получение всех документов (только админ)
```bash
curl -X GET "http://localhost:8000/documents/admin/all" \
  -H "Authorization: Bearer <token>"
```

