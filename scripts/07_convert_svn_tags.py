#!/usr/bin/env python3

"""PHASE 1.3: Convert SVN tag refs into annotated Git tags."""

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
    "svn_tag",
    "git_tag",
    "status",
    "error",
]


def main():
    validate_environment()

    migration_dir = Path(os.environ["MIGRATION_DIR"])
    plan_file = migration_dir / "migration-plan.json"
    result_file = migration_dir / "svn-tags-result.csv"

    with open(plan_file, encoding="utf-8") as f:
        plan = json.load(f)

    dry_run = os.environ["DRY_RUN"].lower() == "true"
    results = []

    for repository in plan["repositories"]:
        if repository["migrate_tags"].lower() != "true":
            continue

        clone_path = repository["git_clone_path"]

        log(f"Converting SVN tags for: {repository['github_repo_full']}")

        try:
            refs_result = run_git_command(
                [
                    "git",
                    "for-each-ref",
                    "--format=%(refname)",
                    "refs/remotes/origin/tags",
                ],
                cwd=clone_path,
            )

            svn_tag_refs = [
                ref
                for ref in refs_result.stdout.splitlines()
                if ref.strip()
            ]

            for ref in svn_tag_refs:
                tag_name = ref.split("refs/remotes/origin/tags/")[-1]
                commit_sha = run_git_command(
                    ["git", "rev-list", "-1", ref],
                    cwd=clone_path,
                ).stdout.strip()

                if dry_run:
                    status = "dry_run"

                else:
                    run_git_command(
                        [
                            "git",
                            "tag",
                            "-a",
                            tag_name,
                            "-m",
                            f"Migrated from SVN tag {tag_name}",
                            commit_sha,
                        ],
                        cwd=clone_path,
                        check=False,
                    )

                    status = "created"

                results.append(
                    {
                        "github_repo_full": repository["github_repo_full"],
                        "git_clone_path": clone_path,
                        "svn_tag": tag_name,
                        "git_tag": tag_name,
                        "status": status,
                        "error": "",
                    }
                )

        except Exception as exc:
            log(f"SVN tag conversion failed: {exc}")

            results.append(
                {
                    "github_repo_full": repository["github_repo_full"],
                    "git_clone_path": clone_path,
                    "svn_tag": "",
                    "git_tag": "",
                    "status": "failed",
                    "error": str(exc),
                }
            )

    with open(result_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=RESULT_FIELDS)
        writer.writeheader()
        writer.writerows(results)

    log(f"SVN tag conversion complete: {result_file}")


if __name__ == "__main__":
    main()