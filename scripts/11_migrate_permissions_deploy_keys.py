#!/usr/bin/env python3

"""PHASE 4.2: Migrate SVN users to GitHub collaborators and deploy keys."""

import csv
import json
import os
from pathlib import Path

from scripts.lib.csv_utils import read_csv
from scripts.lib.github_client import github_request
from scripts.lib.logging_utils import log
from scripts.lib.validators import validate_environment

RESULT_FIELDS = [
    "github_repo_full",
    "svn_username",
    "github_username",
    "permission",
    "status",
    "error",
]


def main():
    validate_environment()

    migration_dir = Path(os.environ["MIGRATION_DIR"])
    plan_file = migration_dir / "migration-plan.json"
    result_file = migration_dir / "permissions-result.csv"

    with open(plan_file, encoding="utf-8") as f:
        plan = json.load(f)

    author_mapping = {
        row["svn_username"]: row
        for row in read_csv(os.environ["AUTHOR_MAPPING_FILE"])
    }

    dry_run = os.environ["DRY_RUN"].lower() == "true"
    results = []

    for repository in plan["repositories"]:
        github_repo_full = repository["github_repo_full"]

        log(f"Migrating permissions for: {github_repo_full}")

        for svn_username, mapping in author_mapping.items():
            github_username = mapping["git_name"]

            if dry_run:
                results.append(
                    {
                        "github_repo_full": github_repo_full,
                        "svn_username": svn_username,
                        "github_username": github_username,
                        "permission": "pull",
                        "status": "dry_run",
                        "error": "",
                    }
                )
                continue

            try:
                github_request(
                    "PUT",
                    f"/repos/{github_repo_full}/collaborators/{github_username}",
                    {
                        "permission": "pull",
                    },
                    expected_status=(201, 204),
                )

                status = "assigned"

            except Exception as exc:
                log(f"Permission assignment failed: {exc}")

                results.append(
                    {
                        "github_repo_full": github_repo_full,
                        "svn_username": svn_username,
                        "github_username": github_username,
                        "permission": "pull",
                        "status": "failed",
                        "error": str(exc),
                    }
                )

                continue

            results.append(
                {
                    "github_repo_full": github_repo_full,
                    "svn_username": svn_username,
                    "github_username": github_username,
                    "permission": "pull",
                    "status": status,
                    "error": "",
                }
            )

    with open(result_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=RESULT_FIELDS)
        writer.writeheader()
        writer.writerows(results)

    log(f"Permission migration complete: {result_file}")


if __name__ == "__main__":
    main()