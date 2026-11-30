#!/usr/bin/env python3

"""PHASE 0.2: Inventory SVN repositories."""

import json
import os
from pathlib import Path

from scripts.lib.csv_utils import read_csv, write_csv
from scripts.lib.logging_utils import log
from scripts.lib.svn_client import svn_info, svn_list, svn_log
from scripts.lib.validators import validate_environment

INVENTORY_FIELDS = [
    "svn_repository_url",
    "svn_layout",
    "github_org",
    "github_repo",
    "default_branch",
    "migrate_history",
    "migrate_tags",
    "migrate_branches",
    "trunk_exists",
    "branches_count",
    "tags_count",
    "recent_revisions",
    "status",
]


def main():
    validate_environment()

    repositories = read_csv(os.environ["SVN_REPOSITORIES_FILE"])
    inventory = []

    for repository in repositories:
        svn_url = repository["svn_repository_url"]

        log(f"Inventorying SVN repository: {svn_url}")

        try:
            root_items = svn_list(svn_url)
            trunk_exists = "trunk/" in root_items

            branches = []
            tags = []

            if "branches/" in root_items:
                branches = svn_list(f"{svn_url}/branches")

            if "tags/" in root_items:
                tags = svn_list(f"{svn_url}/tags")

            recent_revisions = svn_log(svn_url, limit=100)

            inventory.append(
                {
                    **repository,
                    "trunk_exists": str(trunk_exists),
                    "branches_count": str(len(branches)),
                    "tags_count": str(len(tags)),
                    "recent_revisions": recent_revisions[:500],
                    "status": "inventoried",
                }
            )

        except Exception as exc:
            log(f"SVN inventory failed for {svn_url}: {exc}")

            inventory.append(
                {
                    **repository,
                    "trunk_exists": "false",
                    "branches_count": "0",
                    "tags_count": "0",
                    "recent_revisions": "",
                    "status": "failed",
                }
            )

    output_file = Path(os.environ["INVENTORY_DIR"]) / "svn-inventory.csv"
    write_csv(output_file, inventory, INVENTORY_FIELDS)

    json_file = Path(os.environ["INVENTORY_DIR"]) / "svn-inventory.json"

    with open(json_file, "w", encoding="utf-8") as f:
        json.dump(inventory, f, indent=2)

    log(f"SVN inventory complete: {output_file}")


if __name__ == "__main__":
    main()