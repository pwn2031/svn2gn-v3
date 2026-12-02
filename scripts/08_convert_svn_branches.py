#!/usr/bin/env python3

"""PHASE 1.2: Convert SVN branch refs into local Git branches."""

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
    "svn_branch_ref",
    "git_branch",
    "status",
    "error",
]


def get_svn_branch_refs(clone_path):
    result = run_git_command(
        [
            "git",
            "for-each-ref",
            "--format=%(refname)",
            "refs/remotes",
        ],
        cwd=clone_path,
    )

    refs = [
        ref.strip()
        for ref in result.stdout.splitlines()
        if ref.strip()
    ]

    branch_refs = []

    for ref in refs:
        if "/branches/" not in ref:
            continue

        branch_name = ref.split("/branches/")[-1]

        if branch_name.endswith("@"):
            continue

        branch_refs.append((ref, branch_name))

    return branch_refs


def main():
    validate_environment()

    migration_dir = Path(os.environ["MIGRATION_DIR"])
    plan_file = migration_dir / "migration-plan.json"
    result_file = migration_dir / "svn-branches-result.csv"

    with open(plan_file, encoding="utf-8") as f:
        plan = json.load(f)

    dry_run = os.environ["DRY_RUN"].lower() == "true"
    results = []

    for repository in plan["repositories"]:
        if repository["migrate_branches"].lower() != "true":
            continue

        clone_path = repository["git_clone_path"]
        github_repo_full = repository["github_repo_full"]

        log(f"Converting SVN branches for: {github_repo_full}")

        try:
            branch_refs = get_svn_branch_refs(clone_path)

            if not branch_refs:
                log(
                    f"No SVN branch refs found for {github_repo_full}. "
                    "Verify the SVN layout and git svn conversion."
                )

            for svn_ref, branch_name in branch_refs:
                if dry_run:
                    status = "dry_run"

                else:
                    run_git_command(
                        [
                            "git",
                            "branch",
                            branch_name,
                            svn_ref,
                        ],
                        cwd=clone_path,
                        check=False,
                    )

                    status = "created"

                results.append(
                    {
                        "github_repo_full": github_repo_full,
                        "git_clone_path": clone_path,
                        "svn_branch_ref": svn_ref,
                        "git_branch": branch_name,
                        "status": status,
                        "error": "",
                    }
                )

                log(
                    f"SVN branch converted: {svn_ref} → {branch_name}"
                )

        except Exception as exc:
            log(f"SVN branch conversion failed: {exc}")

            results.append(
                {
                    "github_repo_full": github_repo_full,
                    "git_clone_path": clone_path,
                    "svn_branch_ref": "",
                    "git_branch": "",
                    "status": "failed",
                    "error": str(exc),
                }
            )

    with open(result_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=RESULT_FIELDS)
        writer.writeheader()
        writer.writerows(results)

    log(f"SVN branch conversion complete: {result_file}")


if __name__ == "__main__":
    main()