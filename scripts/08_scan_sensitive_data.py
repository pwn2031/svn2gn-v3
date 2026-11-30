#!/usr/bin/env python3

"""PHASE 1.4: Scan current files and Git history for sensitive data."""

import csv
import json
import os
import re
from pathlib import Path

from scripts.lib.git_client import run_git_command
from scripts.lib.logging_utils import log
from scripts.lib.validators import detect_secrets, validate_environment

RESULT_FIELDS = [
    "github_repo_full",
    "git_clone_path",
    "scan_type",
    "file_path",
    "commit_sha",
    "finding",
    "status",
]


def scan_working_tree(clone_path, repository_name, results):
    for file_path in Path(clone_path).rglob("*"):
        if not file_path.is_file():
            continue

        if ".git" in file_path.parts:
            continue

        try:
            content = file_path.read_text(
                encoding="utf-8",
                errors="ignore",
            )

            findings = detect_secrets(content)

            for finding in findings:
                results.append(
                    {
                        "github_repo_full": repository_name,
                        "git_clone_path": clone_path,
                        "scan_type": "working_tree",
                        "file_path": str(file_path.relative_to(clone_path)),
                        "commit_sha": "",
                        "finding": finding[:100],
                        "status": "warning",
                    }
                )

        except Exception:
            continue


def scan_git_history(clone_path, repository_name, results):
    result = run_git_command(
        ["git", "log", "--all", "-p", "--no-color"],
        cwd=clone_path,
        check=False,
    )

    findings = detect_secrets(result.stdout)

    for finding in findings:
        results.append(
            {
                "github_repo_full": repository_name,
                "git_clone_path": clone_path,
                "scan_type": "git_history",
                "file_path": "",
                "commit_sha": "",
                "finding": finding[:100],
                "status": "warning",
            }
        )


def main():
    validate_environment()

    migration_dir = Path(os.environ["MIGRATION_DIR"])
    plan_file = migration_dir / "migration-plan.json"
    result_file = migration_dir / "sensitive-data-scan-result.csv"

    with open(plan_file, encoding="utf-8") as f:
        plan = json.load(f)

    results = []

    for repository in plan["repositories"]:
        clone_path = repository["git_clone_path"]

        log(f"Scanning sensitive data: {repository['github_repo_full']}")

        scan_working_tree(
            clone_path,
            repository["github_repo_full"],
            results,
        )

        scan_git_history(
            clone_path,
            repository["github_repo_full"],
            results,
        )

    with open(result_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=RESULT_FIELDS)
        writer.writeheader()
        writer.writerows(results)

    log(f"Sensitive-data scan complete: {result_file}")


if __name__ == "__main__":
    main()