#!/usr/bin/env python3

"""PHASE 1.4: Convert SVN tag remote refs into annotated Git tags.

The SVN tag creator is mapped to a Git identity using author-mapping.csv.
For example, SVN user `demo` can be mapped to GitHub user `pwn2031`.
"""

import csv
import json
import os
import xml.etree.ElementTree as ET
from pathlib import Path

from scripts.lib.csv_utils import read_csv
from scripts.lib.git_client import run_git_command
from scripts.lib.logging_utils import log
from scripts.lib.svn_client import run_svn_command
from scripts.lib.validators import validate_environment

RESULT_FIELDS = [
    "github_repo_full",
    "git_clone_path",
    "svn_tag_ref",
    "git_tag",
    "svn_creator",
    "git_tagger",
    "commit_sha",
    "status",
    "error",
]


def get_svn_tag_refs(clone_path):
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

    tag_refs = []

    for ref in refs:
        if "/tags/" not in ref:
            continue

        tag_name = ref.split("/tags/")[-1]

        if tag_name.endswith("@"):
            continue

        tag_refs.append((ref, tag_name))

    return tag_refs


def get_svn_tag_creator(svn_url, tag_name):
    result = run_svn_command(
        [
            "svn",
            "log",
            f"{svn_url}/tags/{tag_name}",
            "--limit",
            "1",
            "--xml",
        ]
    )

    root = ET.fromstring(result.stdout)
    author = root.find(".//author")

    if author is not None and author.text:
        return author.text.strip()

    return "svn-migration"


def build_tag_environment(mapped_author):
    environment = os.environ.copy()

    environment["GIT_AUTHOR_NAME"] = mapped_author["git_name"]
    environment["GIT_AUTHOR_EMAIL"] = mapped_author["git_email"]
    environment["GIT_COMMITTER_NAME"] = mapped_author["git_name"]
    environment["GIT_COMMITTER_EMAIL"] = mapped_author["git_email"]

    return environment


def main():
    validate_environment()

    migration_dir = Path(os.environ["MIGRATION_DIR"])
    plan_file = migration_dir / "migration-plan.json"
    result_file = migration_dir / "svn-tags-result.csv"

    author_mapping = {
        row["svn_username"]: row
        for row in read_csv(os.environ["AUTHOR_MAPPING_FILE"])
    }

    default_author = {
        "git_name": "SVN Migration Bot",
        "git_email": "svn-migration@example.com",
    }

    with open(plan_file, encoding="utf-8") as f:
        plan = json.load(f)

    dry_run = os.environ["DRY_RUN"].lower() == "true"
    results = []

    for repository in plan["repositories"]:
        if repository["migrate_tags"].lower() != "true":
            continue

        clone_path = repository["git_clone_path"]
        github_repo_full = repository["github_repo_full"]
        svn_url = repository["svn_repository_url"]

        log(f"Converting SVN tags for: {github_repo_full}")

        try:
            tag_refs = get_svn_tag_refs(clone_path)

            if not tag_refs:
                log(
                    f"No SVN tag refs found for {github_repo_full}. "
                    "Verify the SVN layout and git svn conversion."
                )

            for svn_ref, tag_name in tag_refs:
                commit_result = run_git_command(
                    [
                        "git",
                        "rev-list",
                        "-1",
                        svn_ref,
                    ],
                    cwd=clone_path,
                )

                commit_sha = commit_result.stdout.strip()

                if not commit_sha:
                    raise RuntimeError(
                        f"Could not resolve commit for SVN tag ref {svn_ref}"
                    )

                svn_creator = get_svn_tag_creator(
                    svn_url,
                    tag_name,
                )

                mapped_author = author_mapping.get(
                    svn_creator,
                    default_author,
                )

                git_tagger = mapped_author["git_name"]

                if dry_run:
                    status = "dry_run"

                else:
                    tag_environment = build_tag_environment(mapped_author)

                    run_git_command(
                        [
                            "git",
                            "tag",
                            "--force",
                            "-a",
                            tag_name,
                            "-m",
                            (
                                f"Migrated from SVN tag {tag_name}\n\n"
                                f"Original SVN tag creator: {svn_creator}"
                            ),
                            commit_sha,
                        ],
                        cwd=clone_path,
                        env=tag_environment,
                    )

                    status = "created"

                results.append(
                    {
                        "github_repo_full": github_repo_full,
                        "git_clone_path": clone_path,
                        "svn_tag_ref": svn_ref,
                        "git_tag": tag_name,
                        "svn_creator": svn_creator,
                        "git_tagger": git_tagger,
                        "commit_sha": commit_sha,
                        "status": status,
                        "error": "",
                    }
                )

                log(
                    f"SVN tag converted: {svn_ref} → {tag_name} "
                    f"at commit {commit_sha} "
                    f"as {git_tagger}"
                )

        except Exception as exc:
            log(f"SVN tag conversion failed: {exc}")

            results.append(
                {
                    "github_repo_full": github_repo_full,
                    "git_clone_path": clone_path,
                    "svn_tag_ref": "",
                    "git_tag": "",
                    "svn_creator": "",
                    "git_tagger": "",
                    "commit_sha": "",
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
