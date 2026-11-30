#!/usr/bin/env python3

"""PHASE 0.3: Generate SVN-to-GitHub migration plan."""

import json
import os
from pathlib import Path

from scripts.lib.csv_utils import read_csv
from scripts.lib.logging_utils import log
from scripts.lib.validators import validate_environment

PLAN_FIELDS = [
    "svn_repository_url",
    "svn_layout",
    "github_org",
    "github_repo",
    "github_repo_full",
    "default_branch",
    "migrate_history",
    "migrate_tags",
    "migrate_branches",
    "git_clone_path",
    "status",
]


def main():
    validate_environment()

    repositories = read_csv(os.environ["SVN_REPOSITORIES_FILE"])
    migration_dir = Path(os.environ["MIGRATION_DIR"])
    working_clones_dir = Path(os.environ["WORKING_CLONES_DIR"])

    plan = []

    for repository in repositories:
        github_org = repository["github_org"]
        github_repo = repository["github_repo"]
        repo_name = github_repo.replace("/", "-")

        plan.append(
            {
                "svn_repository_url": repository["svn_repository_url"],
                "svn_layout": repository["svn_layout"],
                "github_org": github_org,
                "github_repo": github_repo,
                "github_repo_full": f"{github_org}/{github_repo}",
                "default_branch": repository["default_branch"],
                "migrate_history": repository["migrate_history"],
                "migrate_tags": repository["migrate_tags"],
                "migrate_branches": repository["migrate_branches"],
                "git_clone_path": str(working_clones_dir / repo_name),
                "status": "planned",
            }
        )

    plan_file = migration_dir / "migration-plan.json"

    with open(plan_file, "w", encoding="utf-8") as f:
        json.dump(
            {
                "repositories": plan,
            },
            f,
            indent=2,
        )

    log(f"Migration plan generated: {plan_file}")


if __name__ == "__main__":
    main()