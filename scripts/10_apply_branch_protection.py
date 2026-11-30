#!/usr/bin/env python3

"""PHASE 4.1: Apply GitHub branch rulesets to migrated repositories."""

import csv
import json
import os
from pathlib import Path

from scripts.lib.github_client import github_request
from scripts.lib.logging_utils import log
from scripts.lib.validators import validate_environment

RESULT_FIELDS = [
    "github_repo_full",
    "ruleset_name",
    "branch",
    "status",
    "error",
]


def main():
    validate_environment()

    migration_dir = Path(os.environ["MIGRATION_DIR"])
    plan_file = migration_dir / "migration-plan.json"
    result_file = migration_dir / "branch-rulesets-result.csv"

    with open(plan_file, encoding="utf-8") as f:
        plan = json.load(f)

    dry_run = os.environ["DRY_RUN"].lower() == "true"
    results = []

    for repository in plan["repositories"]:
        github_repo_full = repository["github_repo_full"]
        default_branch = repository["default_branch"]

        log(f"Applying branch ruleset: {github_repo_full}")

        if dry_run:
            results.append(
                {
                    "github_repo_full": github_repo_full,
                    "ruleset_name": "protect-default-branch",
                    "branch": default_branch,
                    "status": "dry_run",
                    "error": "",
                }
            )
            continue

        try:
            github_request(
                "POST",
                f"/repos/{github_repo_full}/rulesets",
                {
                    "name": "protect-default-branch",
                    "target": "branch",
                    "enforcement": "active",
                    "conditions": {
                        "ref_name": {
                            "include": [f"refs/heads/{default_branch}"],
                            "exclude": [],
                        }
                    },
                    "rules": [
                        {
                            "type": "deletion",
                        },
                        {
                            "type": "non_fast_forward",
                        },
                    ],
                },
                expected_status=(201, 422),
            )

            status = "created_or_already_exists"

        except Exception as exc:
            log(f"Branch ruleset failed: {exc}")

            status = "failed"

            results.append(
                {
                    "github_repo_full": github_repo_full,
                    "ruleset_name": "protect-default-branch",
                    "branch": default_branch,
                    "status": status,
                    "error": str(exc),
                }
            )

            continue

        results.append(
            {
                "github_repo_full": github_repo_full,
                "ruleset_name": "protect-default-branch",
                "branch": default_branch,
                "status": status,
                "error": "",
            }
        )

    with open(result_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=RESULT_FIELDS)
        writer.writeheader()
        writer.writerows(results)

    log(f"Branch ruleset migration complete: {result_file}")


if __name__ == "__main__":
    main()