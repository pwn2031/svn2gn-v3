#!/usr/bin/env python3

"""PHASE 3.1: Push converted Git history, branches, and tags to GitHub."""

import csv
import json
import os
from pathlib import Path

from scripts.lib.git_client import add_remote, push_all
from scripts.lib.logging_utils import log
from scripts.lib.validators import validate_environment

RESULT_FIELDS = [
    "github_repo_full",
    "git_clone_path",
    "remote_url",
    "status",
    "error",
]


def main():
    validate_environment()

    migration_dir = Path(os.environ["MIGRATION_DIR"])
    plan_file = migration_dir / "migration-plan.json"
    result_file = migration_dir / "github-push-result.csv"

    with open(plan_file, encoding="utf-8") as f:
        plan = json.load(f)

    dry_run = os.environ["DRY_RUN"].lower() == "true"
    results = []

    for repository in plan["repositories"]:
        clone_path = repository["git_clone_path"]
        github_repo_full = repository["github_repo_full"]
        remote_url = f"https://github.com/{github_repo_full}.git"

        log(f"Pushing Git repository to GitHub: {github_repo_full}")

        if dry_run:
            results.append(
                {
                    "github_repo_full": github_repo_full,
                    "git_clone_path": clone_path,
                    "remote_url": remote_url,
                    "status": "dry_run",
                    "error": "",
                }
            )
            continue

        try:
            add_remote(clone_path, "origin", remote_url)
            push_all(clone_path, "origin")

            results.append(
                {
                    "github_repo_full": github_repo_full,
                    "git_clone_path": clone_path,
                    "remote_url": remote_url,
                    "status": "pushed",
                    "error": "",
                }
            )

        except Exception as exc:
            log(f"GitHub push failed: {exc}")

            results.append(
                {
                    "github_repo_full": github_repo_full,
                    "git_clone_path": clone_path,
                    "remote_url": remote_url,
                    "status": "failed",
                    "error": str(exc),
                }
            )

    with open(result_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=RESULT_FIELDS)
        writer.writeheader()
        writer.writerows(results)

    log(f"GitHub push complete: {result_file}")


if __name__ == "__main__":
    main()