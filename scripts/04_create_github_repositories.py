#!/usr/bin/env python3

"""PHASE 2.1: Create empty GitHub repositories for SVN migration."""

import csv
import json
import os
from pathlib import Path

from scripts.lib.github_client import github_request
from scripts.lib.logging_utils import log
from scripts.lib.validators import validate_environment

RESULT_FIELDS = [
    "svn_repository_url",
    "github_org",
    "github_repo",
    "github_repo_full",
    "status",
    "error",
]


def main():
    validate_environment()

    migration_dir = Path(os.environ["MIGRATION_DIR"])
    plan_file = migration_dir / "migration-plan.json"
    result_file = migration_dir / "github-repositories-result.csv"

    with open(plan_file, encoding="utf-8") as f:
        plan = json.load(f)

    dry_run = os.environ["DRY_RUN"].lower() == "true"
    results = []

    for repository in plan["repositories"]:
        github_org = repository["github_org"]
        github_repo = repository["github_repo"]
        github_repo_full = repository["github_repo_full"]

        log(f"Creating GitHub repository: {github_repo_full}")

        if dry_run:
            results.append(
                {
                    "svn_repository_url": repository["svn_repository_url"],
                    "github_org": github_org,
                    "github_repo": github_repo,
                    "github_repo_full": github_repo_full,
                    "status": "dry_run",
                    "error": "",
                }
            )
            continue

        try:
            github_request(
                "GET",
                f"/repos/{github_org}/{github_repo}",
            )

            status = "already_exists"

        except Exception:
            try:
                github_request(
                    "POST",
                    f"/orgs/{github_org}/repos",
                    {
                        "name": github_repo,
                        "private": True,
                        "auto_init": False,
                        "has_issues": True,
                        "has_projects": True,
                        "has_wiki": False,
                    },
                    expected_status=(201,),
                )

                status = "created"

            except Exception as exc:
                results.append(
                    {
                        "svn_repository_url": repository["svn_repository_url"],
                        "github_org": github_org,
                        "github_repo": github_repo,
                        "github_repo_full": github_repo_full,
                        "status": "failed",
                        "error": str(exc),
                    }
                )

                continue

        results.append(
            {
                "svn_repository_url": repository["svn_repository_url"],
                "github_org": github_org,
                "github_repo": github_repo,
                "github_repo_full": github_repo_full,
                "status": status,
                "error": "",
            }
        )

    with open(result_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=RESULT_FIELDS)
        writer.writeheader()
        writer.writerows(results)

    log(f"GitHub repository creation complete: {result_file}")


if __name__ == "__main__":
    main()