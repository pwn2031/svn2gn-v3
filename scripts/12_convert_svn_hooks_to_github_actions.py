#!/usr/bin/env python3

"""PHASE 4.3: Generate a baseline GitHub Actions workflow for migrated repositories."""

import csv
import json
import os
from pathlib import Path

from scripts.lib.github_client import github_request
from scripts.lib.logging_utils import log
from scripts.lib.validators import validate_environment

RESULT_FIELDS = [
    "github_repo_full",
    "workflow_path",
    "status",
    "error",
]

WORKFLOW_YAML = """name: CI

on:
  push:
    branches:
      - main
  pull_request:

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout repository
        uses: actions/checkout@v4

      - name: Migration validation
        run: |
          echo "GitHub Actions workflow migrated from SVN repository"
          echo "Repository: $GITHUB_REPOSITORY"
          echo "Commit: $GITHUB_SHA"
"""


def main():
    validate_environment()

    migration_dir = Path(os.environ["MIGRATION_DIR"])
    plan_file = migration_dir / "migration-plan.json"
    result_file = migration_dir / "github-actions-result.csv"

    with open(plan_file, encoding="utf-8") as f:
        plan = json.load(f)

    dry_run = os.environ["DRY_RUN"].lower() == "true"
    results = []

    for repository in plan["repositories"]:
        github_repo_full = repository["github_repo_full"]
        workflow_path = ".github/workflows/ci.yml"

        log(f"Creating GitHub Actions workflow: {github_repo_full}")

        if dry_run:
            results.append(
                {
                    "github_repo_full": github_repo_full,
                    "workflow_path": workflow_path,
                    "status": "dry_run",
                    "error": "",
                }
            )
            continue

        try:
            github_request(
                "PUT",
                f"/repos/{github_repo_full}/contents/{workflow_path}",
                {
                    "message": "Add GitHub Actions workflow migrated from SVN",
                    "content": __import__("base64")
                    .b64encode(WORKFLOW_YAML.encode())
                    .decode(),
                },
                expected_status=(201,),
            )

            status = "created"

        except Exception as exc:
            log(f"GitHub Actions workflow creation failed: {exc}")

            results.append(
                {
                    "github_repo_full": github_repo_full,
                    "workflow_path": workflow_path,
                    "status": "failed",
                    "error": str(exc),
                }
            )

            continue

        results.append(
            {
                "github_repo_full": github_repo_full,
                "workflow_path": workflow_path,
                "status": status,
                "error": "",
            }
        )

    with open(result_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=RESULT_FIELDS)
        writer.writeheader()
        writer.writerows(results)

    log(f"GitHub Actions workflow migration complete: {result_file}")


if __name__ == "__main__":
    main()