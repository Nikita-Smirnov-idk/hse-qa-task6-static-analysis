"""Reject new Bandit findings while retaining reviewed test diagnostics."""

import collections
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def fingerprint(issue):
    fields = {
        key: issue[key]
        for key in (
            "filename",
            "test_id",
            "line_number",
            "code",
            "issue_text",
            "issue_severity",
            "issue_confidence",
        )
    }
    value = json.dumps(fields, sort_keys=True, ensure_ascii=False).encode()
    return hashlib.sha256(value).hexdigest()


def main():
    command = ["bandit", "-r", "tests", "-f", "json"]
    print("$ " + " ".join(command))
    result = subprocess.run(
        command, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
    )
    output = ROOT / "reports" / "latest"
    output.mkdir(parents=True, exist_ok=True)
    (output / "bandit-tests-raw.json").write_text(result.stdout, encoding="utf-8")
    (output / "bandit-tests-stderr.txt").write_text(result.stderr, encoding="utf-8")
    print(f"Raw Bandit exit_code={result.returncode}")
    if result.returncode not in (0, 1):
        print(result.stderr)
        return 1
    try:
        report = json.loads(result.stdout)
        reviewed = json.loads((ROOT / "bandit-tests-reviewed.json").read_text())
        issues = report["results"]
        if report["errors"]:
            print("Bandit could not analyze every test file.")
            return 1
        approvals = {entry["fingerprint"]: entry for entry in reviewed["findings"]}
        unknown = [issue for issue in issues if fingerprint(issue) not in approvals]
        current = collections.Counter(fingerprint(issue) for issue in issues)
        expected = collections.Counter(
            entry["fingerprint"] for entry in reviewed["findings"]
        )
        if current != expected:
            print("The test findings differ from the reviewed set.")
            for issue in unknown:
                print(json.dumps(issue, ensure_ascii=False))
            return 1
        for rule, count in sorted(
            collections.Counter(i["test_id"] for i in issues).items()
        ):
            reasons = {
                approvals[fingerprint(issue)]["reason"]
                for issue in issues
                if issue["test_id"] == rule
            }
            print(f"{rule}: {count}")
            for reason in sorted(reasons):
                print("  " + reason)
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"Invalid or missing review evidence: {error}")
        return 1
    print("Every finding matches its reviewed rule, file, line and source text.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
