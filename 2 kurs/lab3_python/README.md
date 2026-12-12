
# Игра: лабораторные работы №3–6 на Python

Последняя работа — **№6, REST API на FastAPI**.

- [Пошаговое выполнение, запуск и проверка №6](LAB6.md)
- [Ответы на 11 вопросов к защите №6](lab6_explanation.md)
- [Результаты проверки №6](lab6_verification.txt)
- [Лабораторная №5: три тестовых класса](LAB5.md)
- [Лабораторная №4: паттерны](LAB4.md)

Из этой папки в PowerShell:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
.\.venv\Scripts\python.exe -m uvicorn labs.lab6.app:app --host localhost --port 8080
```

Документация API: <http://localhost:8080/docs>.
Если `.venv` ещё нет, сначала выполни `py -3 -m venv .venv`.

В другом терминале можно запустить готовый клиент:

```powershell
node camp-client/start.mjs
```

Игра в браузере: <http://127.0.0.1:3000>.

Все тесты: `.\.venv\Scripts\python.exe -m pytest`.
Только №6: `.\.venv\Scripts\python.exe -m pytest -m lab6 -v`.
Консольная игра: `.\.venv\Scripts\python.exe -m labs.lab3.main`.
