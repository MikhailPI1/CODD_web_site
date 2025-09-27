# Admin Data API (`routes/admin_documents.py`)

Набор административных эндпоинтов для работы с пользовательскими наборами данных (CSV/XLSX), их хранением в базе, шаблонами и статистикой.  
Все маршруты доступны только администраторам, если явно не указано иное.

---

## Общая информация
- **Префикс:** `/admin/data`
- **Тег:** `admin-data`
- **Авторизация:** через `Depends(get_current_user)`
- **Хранилище:** PostgreSQL (через SQLAlchemy)
- **Сервис:** `StatsDBService` — обработка данных и управление реестрами

---

## Эндпоинты

### 📂 Загрузка и обработка файлов

#### `POST /process-file`
Загрузка и первичная обработка CSV/XLSX файла.  

**Параметры формы:**
- `file` — CSV/XLSX файл (обязательно)  
- `table_name` — кастомное имя таблицы (опц.)  
- `display_name` — отображаемое имя (опц.)  
- `is_public` — публичная таблица (по умолчанию `false`)  

**Возврат:**  
`StatusResponseModel` с количеством загруженных записей.

---

#### `POST /add-data/{registry_id}`
Добавление данных в существующую таблицу.  

**Параметры:**
- `registry_id` — ID таблицы  
- `file` — CSV/XLSX файл  

**Возврат:**  
Количество добавленных строк.

---

### 📑 Шаблоны таблиц

#### `GET /templates`
Получить список всех шаблонов.  

**Возврат:**  
JSON со схемами и типами полей.

---

#### `POST /template`
Создать пользовательский шаблон.  

**Параметры формы:**
- `template_name` — название  
- `fields_db` — JSON схема полей БД  
- `field_types` — JSON типов полей  
- `fields_natural` — JSON читаемых названий  

**Возврат:**  
`StatusResponseModel`.

---

### 📊 Реестры данных

#### `GET /registries/public`
Список всех публичных таблиц данных.  
(Доступен без роли админа)

---

#### `GET /registries`
Список всех реестров (можно включить приватные).  

**Параметры:**
- `include_private` (bool, по умолчанию `true`)  

**Только для админов.**

---

#### `GET /registry/{registry_id}/data`
Получить данные из конкретной таблицы.  

**Параметры:**
- `limit` (по умолчанию `100`)  
- `offset` (по умолчанию `0`)  

---

#### `DELETE /registry/{registry_id}`
Удалить таблицу и запись из реестра.  

**Возврат:**  
`StatusResponseModel`.

---

#### `PUT /registry/{registry_id}/visibility`
Изменить видимость таблицы (публичная/приватная).  

**Параметры формы:**
- `is_public` (bool)  

**Возврат:**  
`StatusResponseModel`.

---

#### `GET /registry/{registry_id}/export`
Экспортировать таблицу.  

**Параметры:**
- `format` — `csv` или `excel`  

**Возврат:**  
Файл через `StreamingResponse`.

---

### 🔍 Аналитика


#### `GET /registry/{registry_id}/statistics`
Получить статистику по таблице.  

**Возврат:**
- общее количество записей  
- количество полей  
- статистика по каждому полю (тип, null_count, unique_count, min/max/mean/std для числовых).

---

## Ошибки
- `403 Forbidden` — отсутствие прав  
- `400 Bad Request` — неверные параметры или тип файла  
- `500 Internal Server Error` — ошибка обработки, добавления или экспорта данных  

---

## Примеры запросов

### Загрузка файла
```bash
curl -X POST "http://localhost:8000/admin/data/process-file" \
  -H "Authorization: Bearer <token>" \
  -F "file=@data.csv" \
  -F "table_name=my_table" \
  -F "display_name=My Data" \
  -F "is_public=true"
```

## Получение статистики
```bash
curl -X GET "http://localhost:8000/admin/data/registry/1/statistics" \
  -H "Authorization: Bearer <token>"
```
