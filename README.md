# Задание 6. Статический анализ и CI

[Публичный репозиторий](https://github.com/Nikita-Smirnov-idk/hse-qa-task6-static-analysis)

Проект содержит клиент счетов, исправления исходного кода, исходные тестовые сценарии и дополнительные регрессионные проверки. Аналитическая часть отчёта находится в `REPORT.md`, фактическая часть формируется автоматически при выполнении GitHub Actions.

## Запуск

Нужны Python 3.12 и Java 21. Java должна быть доступна командой `java`. Системная фикстура сама выбирает свободный порт и ждёт готовности маршрутов исходного Java-сервера. Если задан SERVER_URL, используется указанный внешний сервер.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock
python scripts/run_checks.py
```

В Windows окружение активируется командой `.venv\Scripts\activate`.

Тесты без Java-сервера можно проверить отдельно:

```bash
python -m pytest -q --ignore=tests/ru/hse/client/TestServerClientSystem.py
```

## Порядок проверок

`scripts/run_checks.py` запускает следующие команды. При первом ненулевом коде последующие шаги не выполняются, а скрипт возвращает ошибку.

1. `black --check --diff src tests scripts vulture_whitelist.py tests_vulture_whitelist.py`
2. `flake8 src --extend-ignore=CCR001`
3. `flake8 src --select=CCR001 --max-cognitive-complexity=7`
4. `pyrefly check`
5. `vulture src vulture_whitelist.py`
6. `bandit -r src`
7. `python -m pytest -q`
8. `vulture src tests vulture_whitelist.py tests_vulture_whitelist.py`
9. `python scripts/check_test_findings.py`

Последний шаг запускает Bandit по всем тестам без фильтра уровней. Сырой JSON сохраняется целиком. Каждое ожидаемое предупреждение проверяется по правилу, файлу, строке, фрагменту кода, тексту, серьёзности и достоверности. Реестр `bandit-tests-reviewed.json` содержит обоснование каждой записи. Любое отличие или ошибка сканирования завершают шаг с ошибкой. Для `src` этот реестр не используется.

## Отчёты и GitHub Actions

Workflow `.github/workflows/static-analysis.yml` запускается на `push` и `pull_request`, устанавливает зафиксированные зависимости и выполняет ту же последовательность. Markdown с командами, полным выводом и кодами возврата публикуется в сводке задания Actions. Artifact `static-analysis-report` содержит этот отчёт и отдельные журналы. Публикация диагностического artifact после ошибки не меняет неуспешный статус проверки.

Локальный вывод находится в `reports/latest/factual.md`. Исходные результаты анализаторов сохранены в `reports/before/`, итоговые локальные проверки в `reports/local/`. В архиве для сдачи `reports/ci/` содержит скачанный artifact реального запуска GitHub Actions.

Прямые зависимости перечислены в `requirements.txt` и `requirements-tools.txt`. Файл `requirements.lock` фиксирует также их зависимости и используется в CI.
