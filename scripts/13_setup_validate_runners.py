#!/usr/bin/env python3

"""PHASE 4.4: Generate runner setup instructions and validate GitHub runners."""

import csv
import json
import os
from pathlib import Path

from scripts.lib.github_client import github_request
from scripts.lib.logging_utils import log
from scripts.lib.validators import validate_environment

RESULT_FIELDS = [
    "github_repo_full",
    "runner_label",
    "online_runners",
    "status",
    "error",
]


def main():
    validate_environment()

    migration_dir = Path(os.environ["MIGRATION_DIR"])
    plan_file = migration_dir / "migration-plan.json"
    result_file = migration_dir / "runner-validation.csv"
    setup_file = migration_dir / "runner-setup.json"

    with open(plan_file, encoding="utf-8") as f:
        plan = json.load(f)

    dry_run = os.environ["DRY_RUN"].lower() == "true"
    results = []
    setup = []

    for repository in plan["repositories"]:
        github_repo_full = repository["github_repo_full"]

        log(f"Validating runners for: {github_repo_full}")

        if dry_run:
            results.append(
                {
                    "github_repo_full": github_repo_full,
                    "runner_label": "self-hosted",
                    "online_runners": "0",
                    "status": "dry_run",
                    "error": "",
                }
            )
            continue

        try:
            token_response = github_request(
                "POST",
                f"/repos/{github_repo_full}/actions/runners/registration-token",
                expected_status=(201,),
            )

            runners_response = github_request(
                "GET",
                f"/repos/{github_repo_full}/actions/runners",
            )

            online_runners = runners_response.get("total_count", 0)

            setup.append(
                {
                    "github_repo_full": github_repo_full,
                    "registration_token": token_response.get("token", ""),
                    "runner_label": "self-hosted",
                }
            )

            status = "passed" if online_runners > 0 else "warning_no_runners"

        except Exception as exc:
            log(f"Runner validation failed: {exc}")

            results.append(
                {
                    "github_repo_full": github_repo_full,
                    "runner_label": "self-hosted",
                    "online_runners": "0",
                    "status": "failed",
                    "error": str(exc),
                }
            )

            continue

        results.append(
            {
                "github_repo_full": github_repo_full,
                "runner_label": "self-hosted",
                "online_runners": str(online_runners),
                "status": status,
                "error": "",
            }
        )

    with open(setup_file, "w", encoding="utf-8") as f:
        json.dump(setup, f, indent=2)

    with open(result_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=RESULT_FIELDS)
        writer.writeheader()
        writer.writerows(results)

    log(f"Runner validation complete: {result_file}")


if __name__ == "__main__":
    main()