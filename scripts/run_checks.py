"""Run the required checks in order and preserve their actual output."""

import datetime
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
STEPS = (
    (
        "01-black",
        [
            "black",
            "--check",
            "--diff",
            "src",
            "tests",
            "scripts",
            "vulture_whitelist.py",
            "tests_vulture_whitelist.py",
        ],
    ),
    ("02-flake8", ["flake8", "src", "--extend-ignore=CCR001"]),
    (
        "03-cognitive-complexity",
        ["flake8", "src", "--select=CCR001", "--max-cognitive-complexity=7"],
    ),
    ("04-pyrefly", ["pyrefly", "check"]),
    ("05-vulture", ["vulture", "src", "vulture_whitelist.py"]),
    ("06-bandit", ["bandit", "-r", "src"]),
    ("07-pytest", [sys.executable, "-m", "pytest", "-q"]),
    (
        "08-vulture-tests",
        [
            "vulture",
            "src",
            "tests",
            "vulture_whitelist.py",
            "tests_vulture_whitelist.py",
        ],
    ),
    (
        "09-bandit-tests",
        [sys.executable, "scripts/check_test_findings.py"],
    ),
)


def main():
    output = ROOT / "reports" / "latest"
    output.mkdir(parents=True, exist_ok=True)
    report = output / "factual.md"
    started = datetime.datetime.now(datetime.timezone.utc).isoformat()
    header = (
        "# Фактический отчёт\n\n"
        f"Начало UTC: {started}\n\n"
        f"Python: {sys.version}\n\n"
    )
    run_url = os.environ.get("GITHUB_SERVER_URL")
    repository = os.environ.get("GITHUB_REPOSITORY")
    run_id = os.environ.get("GITHUB_RUN_ID")
    if run_url and repository and run_id:
        header += f"GitHub Actions: {run_url}/{repository}/actions/runs/{run_id}\n\n"
    report.write_text(header, encoding="utf-8")
    results = []
    for name, command in STEPS:
        print(f"\n{name}: {shlex.join(command)}", flush=True)
        before = time.monotonic()
        try:
            process = subprocess.run(
                command,
                cwd=ROOT,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                errors="replace",
            )
            text = process.stdout
            code = process.returncode
        except OSError as error:
            text = str(error) + "\n"
            code = 127
        duration = time.monotonic() - before
        print(text, end="", flush=True)
        print(f"exit_code={code}", flush=True)
        (output / f"{name}.txt").write_text(
            f"$ {shlex.join(command)}\n\n{text}\nexit_code={code}\n",
            encoding="utf-8",
        )
        results.append(
            {
                "step": name,
                "command": command,
                "exit_code": code,
                "elapsed_seconds": duration,
            }
        )
        fence = "````"
        section = (
            f"## {name}\n\nКоманда: `{shlex.join(command)}`\n\n"
            f"Код возврата: {code}. Время: {duration:.3f} с.\n\n"
            f"{fence}text\n{text.rstrip()}\n{fence}\n\n"
        )
        with report.open("a", encoding="utf-8") as stream:
            stream.write(section)
        (output / "results.json").write_text(
            json.dumps(results, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        if code:
            with report.open("a", encoding="utf-8") as stream:
                stream.write(
                    "Проверки остановлены на первой ошибке. Последующие шаги не запускались.\n"
                )
            return code if code > 0 else 1
    with report.open("a", encoding="utf-8") as stream:
        stream.write("Все девять шагов завершились с кодом 0.\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
