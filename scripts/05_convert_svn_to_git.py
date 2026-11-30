#!/usr/bin/env python3

"""PHASE 1.1: Convert SVN history to Git using git svn."""

import csv
import json
import os
import shutil
from pathlib import Path

from scripts.lib.git_client import git_repository_exists, run_git_command
from scripts.lib.logging_utils import log
from scripts.lib.validators import validate_environment

RESULT_FIELDS = [
    "svn_repository_url",
    "svn_layout",
    "github_repo_full",
    "git_clone_path",
    "status",
    "error",
]


def build_git_svn_command(repository, clone_path):
    command = [
        "git",
        "svn",
        "clone",
        "--authors-file",
        os.environ["AUTHOR_MAPPING_FILE"],
    ]

    if repository["svn_layout"] == "stdlayout":
        command.append("--stdlayout")
    else:
        command.extend(
            [
                "--trunk=trunk",
                "--branches=branches/*",
                "--tags=tags/*",
            ]
        )

    command.extend(
        [
            repository["svn_repository_url"],
            clone_path,
        ]
    )

    return command


def main():
    validate_environment()

    migration_dir = Path(os.environ["MIGRATION_DIR"])
    plan_file = migration_dir / "migration-plan.json"
    result_file = migration_dir / "svn-to-git-conversion-result.csv"

    with open(plan_file, encoding="utf-8") as f:
        plan = json.load(f)

    dry_run = os.environ["DRY_RUN"].lower() == "true"
    results = []

    for repository in plan["repositories"]:
        clone_path = repository["git_clone_path"]

        log(
            f"Converting SVN repository to Git: "
            f"{repository['svn_repository_url']} → {clone_path}"
        )

        if dry_run:
            results.append(
                {
                    "svn_repository_url": repository["svn_repository_url"],
                    "svn_layout": repository["svn_layout"],
                    "github_repo_full": repository["github_repo_full"],
                    "git_clone_path": clone_path,
                    "status": "dry_run",
                    "error": "",
                }
            )
            continue

        try:
            if git_repository_exists(clone_path):
                log(f"Git repository already exists: {clone_path}")
                status = "already_exists"

            else:
                command = build_git_svn_command(repository, clone_path)

                log(f"Running: {' '.join(command)}")

                run_git_command(command)

                status = "converted"

            results.append(
                {
                    "svn_repository_url": repository["svn_repository_url"],
                    "svn_layout": repository["svn_layout"],
                    "github_repo_full": repository["github_repo_full"],
                    "git_clone_path": clone_path,
                    "status": status,
                    "error": "",
                }
            )

        except Exception as exc:
            log(f"SVN-to-Git conversion failed: {exc}")

            results.append(
                {
                    "svn_repository_url": repository["svn_repository_url"],
                    "svn_layout": repository["svn_layout"],
                    "github_repo_full": repository["github_repo_full"],
                    "git_clone_path": clone_path,
                    "status": "failed",
                    "error": str(exc),
                }
            )

    with open(result_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=RESULT_FIELDS)
        writer.writeheader()
        writer.writerows(results)

    log(f"SVN-to-Git conversion complete: {result_file}")


if __name__ == "__main__":
    main()