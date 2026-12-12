# Лабораторная №6 — REST API на Python

Работа продолжает игру из лабораторных №3–5. Игровые классы остаются в
`labs/lab3`, HTTP-слой находится в `labs/lab6`.

Источник задания:
[требования и вопросы](https://github.com/tidbid-kt/tech-prog-2026/blob/main/labs/laba6/laba6.md),
[пошаговая практика Python](https://github.com/tidbid-kt/tech-prog-2026/blob/main/labs/laba6/practice/python.md).

## 1. Подготовка существующей игры

- `labs/lab3/core/game_errors.py`: ошибки отсутствующего героя, занятого имени и нехватки золота.
  Они наследуются от `ValueError`, поэтому консоль по-прежнему их обрабатывает.
- `GameFacade`: выбрасывает отдельные ошибки при поиске и создании героя.
- `Hero`: использует `InsufficientGoldError`; свойство `level_damage_bonus` переиспользуется в бою и DTO.
- `HeroClass`: методы `evasion(level)` и `barrier(level)` дают характеристики для интерфейса и цепочки защиты.
- `Bow.critical_chance`, `Staff.min_damage`, `Staff.max_damage`: открывают числовые характеристики оружия.

Формулы боя, цены, награды и файловый формат сохранений остаются прежними.

## 2. Зависимости и запуск

Нужен Python 3.12 или новее. Открой PowerShell и перейди в проект:

```powershell
cd "C:\Users\Samir\OneDrive\Документы\GitHub\python_labs\2 kurs\lab3_python"
```

При первом запуске, если виртуального окружения ещё нет:

```powershell
py -3 -m venv .venv
```

Установи зависимости и запусти сервер:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
.\.venv\Scripts\python.exe -m uvicorn labs.lab6.app:app --host localhost --port 8080
```

Оставь это окно открытым. Остановка сервера — `Ctrl+C`.

- Swagger UI: <http://localhost:8080/docs>
- OpenAPI: <http://localhost:8080/openapi>

Версии взяты из практики: FastAPI 0.129.2, Pydantic 2.14.4, Uvicorn 0.55.0,
pytest 9.2.0, HTTPX 0.28.1. Старый `requirements-dev.txt` подключает
`requirements-test.txt`, поэтому прежняя команда установки тоже работает.

## 3. DTO, сервис и контроллеры

| Файл в `labs/lab6` | Назначение |
|---|---|
| `requests.py` | Входные DTO и ограничения полей |
| `responses.py` | DTO героев, предметов, боя, наград и журналов |
| `api_error.py` | Единый JSON ошибки |
| `mapper.py` | Преобразование игровых объектов в DTO |
| `service.py` | Вызовы фасада и проверка актуального индекса инвентаря |
| `inventory_errors.py` | Ошибка отсутствующего предмета по индексу |
| `dependencies.py` | Передача сервиса обработчикам через FastAPI Depends |
| `controllers/catalog.py` | Классы, локации, тактики, магазин |
| `controllers/heroes.py` | Создание, список и чтение героев |
| `controllers/gameplay.py` | Покупки, продажи, экипировка и экспедиции |
| `handlers.py` | Преобразование исключений в HTTP-ошибки |
| `app.py` | Сборка приложения, Swagger UI, общий сервис и блокировка |

Путь запроса: клиент → контроллер → `GameApiService` → `GameFacade` → игра и репозиторий.
Ответ проходит через `ApiMapper` и DTO. Контроллеры не рассчитывают бой.

## 4. Все операции контракта

| Метод | Путь | Результат |
|---|---|---|
| GET | `/api/v1/hero-classes` | Классы и стартовое снаряжение |
| GET | `/api/v1/locations` | Локации |
| GET | `/api/v1/tactics` | Тактики |
| GET | `/api/v1/shop/items` | Магазин |
| GET | `/api/v1/heroes` | Сохранённые герои |
| POST | `/api/v1/heroes` | Создание, статус 201 и Location |
| GET | `/api/v1/heroes/{heroName}` | Герой, инвентарь и достижения |
| POST | `/api/v1/heroes/{heroName}/purchases` | Покупка |
| POST | `/api/v1/heroes/{heroName}/sales` | Продажа |
| POST | `/api/v1/heroes/{heroName}/equipment-changes` | Экипировка |
| POST | `/api/v1/heroes/{heroName}/expeditions` | Поход и состояние героя |
| GET | `/api/v1/heroes/{heroName}/expeditions` | Журнал |

Имена героев уникальны, регистр и пробелы значимы. API разрешает 1–20 символов:
буквы, числа, пробелы, дефис и подчёркивание; только пробелы запрещены.
Кириллица и пробелы кодируются в `Location` через `urllib.parse.quote`.
JSON использует camelCase. Пустые коллекции — `[]`; неприменимые характеристики — `null`.
Лишние входные поля игнорируются: передача `gold` не меняет стартовое золото.

## 5. Ошибки

Формат каждого предусмотренного игрового сбоя:

```json
{"code": "HERO_NOT_FOUND", "message": "Герой с именем Merlin не существует", "fields": []}
```

| Статус | Код | Причина |
|---|---|---|
| 400 | VALIDATION_ERROR | Неправильные поля или повреждённый JSON |
| 400 | UNKNOWN_CODE | Неизвестный класс, предмет, локация или тактика |
| 400 | INVALID_INVENTORY_INDEX | Предмета нет под указанным индексом |
| 404 | HERO_NOT_FOUND | Герой отсутствует |
| 409 | HERO_NAME_TAKEN | Имя занято |
| 409 | INSUFFICIENT_GOLD | Недостаточно золота |
| 500 | INTERNAL_ERROR | Непредвиденная ошибка сервера |

У ошибки валидации `fields` содержит имена проблемных полей и сообщения.
Подробности непредвиденной ошибки записываются только в журнал сервера.

## 6. Сценарий проверки в Swagger UI

Открой `/docs`, раскрой операцию, заполни параметры и нажми **Execute**.
Используй новое имя, если Merlin уже существует.

1. `GET /api/v1/hero-classes`: получи список классов.
2. `POST /api/v1/heroes` с `{"name":"Merlin","heroClassCode":"mage"}`:
   ожидается 201, 50 золота, 85 максимального здоровья, пустой инвентарь и Location.
3. Повтори создание: ожидается 409 HERO_NAME_TAKEN.
4. Прочитай героя по Location и проверь общий список героев.
5. Открой магазин. Купи `{"itemCode":"iron-sword"}` через purchases:
   ожидается 409 INSUFFICIENT_GOLD.
6. Купи `{"itemCode":"chainmail"}`: ожидается 200, goldChange = -40, осталось 10 золота.
7. Отправь `{"inventoryIndex":0}` в equipment-changes:
   кольчуга надета, старая роба вернулась в инвентарь.
8. Отправь `{"inventoryIndex":0}` в sales: продана роба за 7, стало 17 золота.
9. Повтори продажу: ожидается 400 INVALID_INVENTORY_INDEX.
10. Посмотри локации и тактики. Отправь в expeditions
    `{"locationCode":"forest","tacticCode":"cautious"}`.
    Результат боя случаен; корректны как victory, так и defeat.
11. Прочитай GET expeditions: журнал содержит полученный отчёт.
12. Перезапусти сервер: герой сохранён, журнал снова пуст.

API сохраняет героев в `saves/api-heroes.json`, консоль — в `saves/heroes.json`.
Журнал экспедиций существует только в памяти. При восстановлении героя прежний
репозиторий создаёт его через Builder с восстановленным здоровьем.
Для файлового хранилища запускаем один процесс Uvicorn, как в команде выше.

## 7. Автоматические тесты

Добавлены ровно три теста из практики в `tests/test_game_api.py`:

1. `test_read_created_hero`: создание «Маг Артур», статус 201, кодированный Location и GET по нему.
2. `test_blank_name`: имя из пробела даёт 400 VALIDATION_ERROR с полем name.
3. `test_invalid_index_keeps_item`: неудачная продажа по индексу 1 не меняет купленный предмет.

`TestClient` обращается к настоящим контроллерам, сервису, фасаду и файловому
репозиторию. У каждого теста свой временный файл через `tmp_path`.
Отдельно запускать Uvicorn для pytest не нужно.

Только шестая лабораторная:

```powershell
.\.venv\Scripts\python.exe -m pytest -m lab6 -v
```

Все тесты проекта:

```powershell
.\.venv\Scripts\python.exe -m pytest
```

Тесты пятой лабораторной сохраняются: `-m lab5` выбирает прежние 7 тестов.

## 8. Готовый браузерный клиент

Официальный `camp-client.zip` распакован в `camp-client` без изменения его файлов.
Источник: <https://github.com/tidbid-kt/tech-prog-2026/blob/main/labs/laba6/camp-client.zip>.
Нужен Node.js 18 или новее. Оставив API запущенным, открой второе окно PowerShell:

```powershell
cd "C:\Users\Samir\OneDrive\Документы\GitHub\python_labs\2 kurs\lab3_python\camp-client"
node start.mjs
```

Открой <http://127.0.0.1:3000>. Клиент пересылает запросы `/api/v1/` к серверу
на порту 8080. Остановка клиента — `Ctrl+C` во втором окне.

Консольная версия по-прежнему запускается из корня проекта:

```powershell
.\.venv\Scripts\python.exe -m labs.lab3.main
```

## 9. Защита и сдача

Покажи запуск сервера, Swagger UI, создание героя, торговлю, экспедицию и три API-теста.
Ответы на все 11 контрольных вопросов находятся в `lab6_explanation.md`.
Результаты выполненных проверок — в `lab6_verification.txt`.

По заданию код должен быть также загружен в удалённый репозиторий.
Локальные файлы и успешные проверки сами по себе не означают, что выполнен git push.
