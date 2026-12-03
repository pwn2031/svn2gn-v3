#!/usr/bin/env python3

"""PHASE 3.1: Push Git history, local branches, SVN branch refs, and tags to GitHub."""

import csv
import json
import os
from pathlib import Path

from scripts.lib.git_client import add_remote, run_git_command
from scripts.lib.logging_utils import log
from scripts.lib.validators import validate_environment

RESULT_FIELDS = [
    "github_repo_full",
    "git_clone_path",
    "remote_url",
    "branches_pushed",
    "tags_pushed",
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

    excluded = {
        "refs/remotes/origin/trunk",
        "refs/remotes/svn/trunk",
        "refs/remotes/origin/master",
        "refs/remotes/origin/main",
        "refs/remotes/origin/HEAD",
    }

    branch_refs = []

    for ref in refs:
        if ref in excluded:
            continue

        if ref.endswith("@"):
            continue

        if "/tags/" in ref:
            continue

        if "/branches/" in ref:
            branch_name = ref.split("/branches/")[-1]
        else:
            parts = ref.split("/")

            if len(parts) >= 4:
                branch_name = parts[3]
            else:
                continue

        if branch_name in ("trunk", "master", "main", "HEAD"):
            continue

        branch_refs.append((ref, branch_name))

    return branch_refs


def push_svn_branch_refs(clone_path, branch_refs):
    if not branch_refs:
        return 0

    refspecs = []

    for svn_ref, branch_name in branch_refs:
        refspecs.append(
            f"{svn_ref}:refs/heads/{branch_name}"
        )

    run_git_command(
        [
            "git",
            "push",
            "origin",
            *refspecs,
        ],
        cwd=clone_path,
    )

    return len(refspecs)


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
                    "branches_pushed": "0",
                    "tags_pushed": "0",
                    "status": "dry_run",
                    "error": "",
                }
            )
            continue

        try:
            add_remote(clone_path, "origin", remote_url)

            branch_refs = get_svn_branch_refs(clone_path)
            branches_pushed = push_svn_branch_refs(
                clone_path,
                branch_refs,
            )

            run_git_command(
                [
                    "git",
                    "push",
                    "origin",
                    "--all",
                ],
                cwd=clone_path,
            )

            run_git_command(
                [
                    "git",
                    "push",
                    "origin",
                    "--tags",
                ],
                cwd=clone_path,
            )

            results.append(
                {
                    "github_repo_full": github_repo_full,
                    "git_clone_path": clone_path,
                    "remote_url": remote_url,
                    "branches_pushed": str(branches_pushed),
                    "tags_pushed": "all",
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
                    "branches_pushed": "0",
                    "tags_pushed": "0",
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
