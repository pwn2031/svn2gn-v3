#!/usr/bin/env python3

"""PHASE 5.1: Validate SVN-to-GitHub migration results."""

import csv
import json
import os
from pathlib import Path

from scripts.lib.csv_utils import read_csv
from scripts.lib.git_client import count_commits, list_local_branches, list_local_tags
from scripts.lib.github_client import github_request
from scripts.lib.logging_utils import log
from scripts.lib.validators import validate_environment

RESULT_FIELDS = [
    "check",
    "github_repo_full",
    "expected",
    "actual",
    "status",
]


def count_successful(rows):
    successful_statuses = {
        "created",
        "already_exists",
        "converted",
        "cleaned",
        "pushed",
        "assigned",
        "passed",
        "completed",
    }

    return sum(
        1
        for row in rows
        if row.get("status", "").lower() in successful_statuses
    )


def main():
    validate_environment()

    migration_dir = Path(os.environ["MIGRATION_DIR"])
    reports_dir = Path(os.environ["REPORTS_DIR"])
    plan_file = migration_dir / "migration-plan.json"
    result_file = reports_dir / "migration-validation.csv"

    with open(plan_file, encoding="utf-8") as f:
        plan = json.load(f)

    checks = [
        (
            "GitHub repositories",
            migration_dir / "github-repositories-result.csv",
        ),
        (
            "SVN-to-Git conversion",
            migration_dir / "svn-to-git-conversion-result.csv",
        ),
        (
            "Git cleanup",
            migration_dir / "git-cleanup-result.csv",
        ),
        (
            "SVN tags",
            migration_dir / "svn-tags-result.csv",
        ),
        (
            "Sensitive-data scan",
            migration_dir / "sensitive-data-scan-result.csv",
        ),
        (
            "GitHub push",
            migration_dir / "github-push-result.csv",
        ),
        (
            "Branch rulesets",
            migration_dir / "branch-rulesets-result.csv",
        ),
        (
            "Permissions",
            migration_dir / "permissions-result.csv",
        ),
        (
            "GitHub Actions",
            migration_dir / "github-actions-result.csv",
        ),
        (
            "Runner validation",
            migration_dir / "runner-validation.csv",
        ),
    ]

    results = []

    for check_name, result_path in checks:
        rows = read_csv(result_path)
        successful = count_successful(rows)
        total = len(rows)

        if total == 0:
            status = "warning_no_results"
        elif successful == total:
            status = "passed"
        elif successful > 0:
            status = "partial"
        else:
            status = "failed"

        for repository in plan["repositories"]:
            results.append(
                {
                    "check": check_name,
                    "github_repo_full": repository["github_repo_full"],
                    "expected": str(total),
                    "actual": str(successful),
                    "status": status,
                }
            )

        log(
            f"Validated {check_name}: "
            f"{successful}/{total} successful ({status})"
        )

    with open(result_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=RESULT_FIELDS)
        writer.writeheader()
        writer.writerows(results)

    log(f"Migration validation complete: {result_file}")


if __name__ == "__main__":
    main()