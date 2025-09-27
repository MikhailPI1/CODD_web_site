# Документация: `statsdb/stats_db_service.py`

## Класс `StatsDBService`
Сервис для работы со статистическими данными, включая загрузку, хранение, управление таблицами и шаблонами.

### Инициализация
```python
service = StatsDBService(session)
```

* `session` — SQLAlchemy `Session`.
* Создаёт экземпляр `DynamicTableService` для работы с динамическими таблицами.

---

## Методы

### `process_file`

```python
template, registry, inserted_count = service.process_file(
    file_path: str,
    created_by_id: int,
    custom_table_name: Optional[str],
    custom_display_name: Optional[str],
    is_public: bool = False
)
```

Обрабатывает CSV/XLSX файл:

1. Анализирует структуру файла (`fields_db`, `field_types`, `fields_natural`).
2. Находит подходящий шаблон или создаёт новый.
3. Генерирует имя таблицы.
4. Создаёт запись в реестре (`StatsDBRegistry`).
5. Создаёт таблицу в БД.
6. Загружает данные.

* **Возвращает:** `(Template, StatsDBRegistry, int)` — шаблон, запись реестра, количество загруженных записей.

---

### `add_data_to_existing_table`

```python
inserted_count = service.add_data_to_existing_table(
    registry_id: int,
    file_path: str,
    updated_by_id: int,
    check_duplicates: bool = True
)
```

Добавляет данные в существующую таблицу.

* Проверяет шаблон через реестр.
* Загружает данные через `DynamicTableService`.
* Обновляет `updated_at` и `updated_by_id`.
* **Возвращает:** количество добавленных записей.

---

### `get_table_data`

```python
data = service.get_table_data(
    registry_id: int,
    user_id: int,
    limit: int = 1000,
    offset: int = 0
)
```

Возвращает данные таблицы.

* Проверяет доступ: если таблица не публичная, только `admin` может получить данные.
* Преобразует строки в словари с ключами `fields_natural`.
* **Возвращает:** словарь с данными:

```json
{
  "registry_id": int,
  "display_name": str,
  "offset": int,
  "limit": int,
  "fields": list[str],
  "data": list[dict]
}
```

---

### `delete_registry_and_data`

```python
success = service.delete_registry_and_data(
    registry_id: int,
    user_id: int
)
```

Удаляет таблицу и запись в реестре.

* Только администратор может удалять.
* Удаляет таблицу через `DynamicTableService.drop_table`.
* Удаляет запись из `StatsDBRegistry`.
* **Возвращает:** `True` при успешном удалении, иначе `False`.

---

### `get_available_registries`

```python
registries = service.get_available_registries(include_private: bool = False)
```

Возвращает список доступных таблиц.

* `include_private=False` — только публичные.
* Возвращает список словарей с ключами:

```json
{
  "id": int,
  "display_name": str,
  "created_at": datetime,
  "is_public": bool,
  "template_name": str,
  "fields": list[str]
}
```

---

### Вспомогательный метод `_clean_name`

```python
clean_name = service._clean_name(name: str)
```

Очищает имя для использования в качестве названия таблицы:

* Преобразует в нижний регистр.
* Заменяет пробелы и дефисы на `_`.
* Убирает недопустимые символы.
* Убирает множественные подчеркивания.

---

## Связанные компоненты

* **DynamicTableService** — работа с динамическими таблицами и шаблонами.
* **StatsDBRegistry** — модель реестра таблиц.
* **Template** — модель шаблона таблицы.
* **User** — проверка прав доступа к приватным таблицам.

---

## Исключения

* `PermissionError` — при попытке доступа к приватной таблице пользователем без прав.
* `ValueError` — если реестр не найден.
* Пробрасываются все ошибки работы с БД с откатом транзакции.
