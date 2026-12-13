# Фактический отчёт

Начало UTC: 2026-12-13T12:29:55.851922+00:00

Python: 3.12.14 (main, Aug 25 2026, 13:50:33) [Clang 22.1.3 ]

## 01-black

Команда: `black --check --diff src tests scripts vulture_whitelist.py tests_vulture_whitelist.py`

Код возврата: 0. Время: 0.942 с.

````text
All done! ✨ 🍰 ✨
21 files would be left unchanged.
````

## 02-flake8

Команда: `flake8 src --extend-ignore=CCR001`

Код возврата: 0. Время: 0.339 с.

````text

````

## 03-cognitive-complexity

Команда: `flake8 src --select=CCR001 --max-cognitive-complexity=7`

Код возврата: 0. Время: 0.307 с.

````text

````

## 04-pyrefly

Команда: `pyrefly check`

Код возврата: 0. Время: 0.257 с.

````text
 INFO Checking project configured at `/private/tmp/qa_hw6_solution/pyrefly.toml`
 INFO 0 errors
````

## 05-vulture

Команда: `vulture src vulture_whitelist.py`

Код возврата: 0. Время: 0.064 с.

````text

````

## 06-bandit

Команда: `bandit -r src`

Код возврата: 0. Время: 0.171 с.

````text
[main]	INFO	profile include tests: None
[main]	INFO	profile exclude tests: None
[main]	INFO	cli include tests: None
[main]	INFO	cli exclude tests: None
[main]	INFO	running on Python 3.12.14
Run started:2026-12-13 12:29:57.919990+00:00

Test results:
	No issues identified.

Code scanned:
	Total lines of code: 578
	Total lines skipped (#nosec): 0
	Total potential issues skipped due to specifically being disabled (e.g., #nosec BXXX): 3

Run metrics:
	Total issues (by severity):
		Undefined: 0
		Low: 0
		Medium: 0
		High: 0
	Total issues (by confidence):
		Undefined: 0
		Low: 0
		Medium: 0
		High: 0
Files skipped (0):
````

## 07-pytest

Команда: `/private/tmp/qa_hw6_venv/bin/python -m pytest -q`

Код возврата: 0. Время: 6.606 с.

````text
........................................................................ [ 55%]
.........................................................                [100%]
129 passed in 6.39s
````

## 08-vulture-tests

Команда: `vulture src tests vulture_whitelist.py tests_vulture_whitelist.py`

Код возврата: 0. Время: 0.102 с.

````text

````

## 09-bandit-tests

Команда: `/private/tmp/qa_hw6_venv/bin/python scripts/check_test_findings.py`

Код возврата: 0. Время: 0.289 с.

````text
$ bandit -r tests -f json
Raw Bandit exit_code=1
B101: 186
  assert выражает проверку результата pytest. Этот код находится только в tests и не выполняет проверки доступа приложения.
B105: 33
  Литерал является фиктивным паролем тестового аккаунта. Он задаёт входные данные сценария и не является секретом внешней системы.
B110: 2
  Обработчик относится только к завершению локального Java-процесса в teardown. Ошибки запуска сервера и проверки результатов не подавляются.
B311: 2
  randint используется только для суффикса имени тестового аккаунта, без криптографического назначения.
B404: 1
  subprocess нужен системной фикстуре для запуска Java-сервера из архива задания.
B603: 1
  Фикстура запускает фиксированный JAR списком аргументов без shell=True. Путь берётся из каталога проекта, а не из пользовательского запроса.
Every finding matches its reviewed rule, file, line and source text.
````

Все девять шагов завершились с кодом 0.
