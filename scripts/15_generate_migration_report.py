#!/usr/bin/env python3

"""PHASE 5.2: Generate the final SVN-to-GitHub migration report."""

import csv
import json
import os
from pathlib import Path

from scripts.lib.csv_utils import read_csv
from scripts.lib.logging_utils import log
from scripts.lib.validators import validate_environment


def main():
    validate_environment()

    migration_dir = Path(os.environ["MIGRATION_DIR"])
    reports_dir = Path(os.environ["REPORTS_DIR"])
    plan_file = migration_dir / "migration-plan.json"
    validation_file = reports_dir / "migration-validation.csv"
    report_file = reports_dir / "migration-report.md"

    with open(plan_file, encoding="utf-8") as f:
        plan = json.load(f)

    validation_rows = read_csv(validation_file)

    lines = [
        "# SVN to GitHub Migration Report",
        "",
        "## Migration scope",
        "",
    ]

    for repository in plan["repositories"]:
        lines.append(
            f"- `{repository['svn_repository_url']}` → "
            f"`{repository['github_repo_full']}`"
        )

    lines.extend(
        [
            "",
            "## Validation summary",
            "",
            "| Check | Repository | Expected | Successful | Status |",
            "|---|---|---:|---:|---|",
        ]
    )

    for row in validation_rows:
        lines.append(
            f"| {row['check']} | "
            f"`{row['github_repo_full']}` | "
            f"{row['expected']} | "
            f"{row['actual']} | "
            f"{row['status']} |"
        )

    lines.extend(
        [
            "",
            "## Manual actions",
            "",
            "- Review sensitive-data scan results before production cutover.",
            "- Create required GitHub secrets manually.",
            "- Register and start required GitHub Actions self-hosted runners.",
            "- Review SVN externals and convert them to Git submodules, subtrees, or package dependencies.",
            "- Review SVN hooks and redesign them as GitHub Actions workflows or webhooks.",
            "- Validate builds and deployments before freezing SVN.",
        ]
    )

    with open(report_file, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    log(f"Migration report generated: {report_file}")


if __name__ == "__main__":
    main()