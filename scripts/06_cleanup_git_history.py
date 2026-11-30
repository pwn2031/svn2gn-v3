#!/usr/bin/env python3

"""PHASE 1.2: Clean Git history and remove SVN conversion metadata."""

import csv
import json
import os
from pathlib import Path

from scripts.lib.git_client import run_git_command
from scripts.lib.logging_utils import log
from scripts.lib.validators import validate_environment

RESULT_FIELDS = [
    "github_repo_full",
    "git_clone_path",
    "svn_refs_removed",
    "garbage_collected",
    "status",
    "error",
]


def main():
    validate_environment()

    migration_dir = Path(os.environ["MIGRATION_DIR"])
    plan_file = migration_dir / "migration-plan.json"
    result_file = migration_dir / "git-cleanup-result.csv"

    with open(plan_file, encoding="utf-8") as f:
        plan = json.load(f)

    dry_run = os.environ["DRY_RUN"].lower() == "true"
    results = []

    for repository in plan["repositories"]:
        clone_path = repository["git_clone_path"]

        log(f"Cleaning Git repository: {clone_path}")

        if dry_run:
            results.append(
                {
                    "github_repo_full": repository["github_repo_full"],
                    "git_clone_path": clone_path,
                    "svn_refs_removed": "0",
                    "garbage_collected": "false",
                    "status": "dry_run",
                    "error": "",
                }
            )
            continue

        try:
            refs_result = run_git_command(
                [
                    "git",
                    "for-each-ref",
                    "--format=%(refname)",
                    "refs/remotes/origin",
                ],
                cwd=clone_path,
            )

            svn_refs = [
                ref
                for ref in refs_result.stdout.splitlines()
                if ref.strip()
            ]

            for ref in svn_refs:
                short_ref = ref.replace("refs/remotes/origin/", "")

                run_git_command(
                    ["git", "branch", "-rd", short_ref],
                    cwd=clone_path,
                    check=False,
                )

            run_git_command(
                ["git", "branch", "-rd", "trunk"],
                cwd=clone_path,
                check=False,
            )

            run_git_command(
                [
                    "git",
                    "gc",
                    "--aggressive",
                    "--prune=now",
                ],
                cwd=clone_path,
            )

            results.append(
                {
                    "github_repo_full": repository["github_repo_full"],
                    "git_clone_path": clone_path,
                    "svn_refs_removed": str(len(svn_refs)),
                    "garbage_collected": "true",
                    "status": "cleaned",
                    "error": "",
                }
            )

        except Exception as exc:
            log(f"Git cleanup failed: {exc}")

            results.append(
                {
                    "github_repo_full": repository["github_repo_full"],
                    "git_clone_path": clone_path,
                    "svn_refs_removed": "0",
                    "garbage_collected": "false",
                    "status": "failed",
                    "error": str(exc),
                }
            )

    with open(result_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=RESULT_FIELDS)
        writer.writeheader()
        writer.writerows(results)

    log(f"Git cleanup complete: {result_file}")


if __name__ == "__main__":
    main()