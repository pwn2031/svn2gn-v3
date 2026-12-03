#!/usr/bin/env python3

"""PHASE 1.5: Map SVN groups to GitHub teams and repository permissions.

Reads SVN groups from an SVN authz file, maps SVN usernames to GitHub
usernames, creates GitHub teams, adds mapped members, and grants the
teams access to the target GitHub repository.
"""

import csv
import os
import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_CSV = BASE_DIR / "inputs" / "svn-group-mapping.csv"
USER_MAPPING_CSV = BASE_DIR / "inputs" / "svn-user-github-mapping.csv"
AUTHZ_FILE = BASE_DIR / "migration" / "svn-authz-extracted.conf"
RESULT_CSV = BASE_DIR / "migration" / "svn-group-mapping-result.csv"

GITHUB_ORG = os.environ.get("GITHUB_ORG")
GITHUB_REPO = os.environ.get("GITHUB_REPO")

REQUIRED_ENV = [
    "GITHUB_ORG",
    "GITHUB_REPO",
    "SVN_GROUP_MAPPING_FILE",
    "SVN_USER_GITHUB_MAPPING_FILE",
    "SVN_AUTHZ_FILE",
]


def log(message):
    print(message, flush=True)


def fail(message):
    log(f"ERROR: {message}")
    sys.exit(1)


def run_gh(args, check=True):
    command = ["gh", "api"] + args

    result = subprocess.run(
        command,
        text=True,
        capture_output=True,
    )

    if check and result.returncode != 0:
        fail(
            f"GitHub API command failed: {' '.join(command)}\n"
            f"stdout: {result.stdout}\n"
            f"stderr: {result.stderr}"
        )

    return result.stdout.strip()


def read_csv_rows(file_path, required_columns):
    path = Path(file_path)

    if not path.exists():
        fail(f"Required file not found: {path}")

    rows = []

    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)

        missing = required_columns - set(reader.fieldnames or [])

        if missing:
            fail(
                f"Missing columns in {path}: "
                f"{', '.join(sorted(missing))}"
            )

        for row in reader:
            cleaned = {
                key: value.strip()
                for key, value in row.items()
                if value is not None
            }

            rows.append(cleaned)

    return rows


def parse_svn_groups(authz_path):
    path = Path(authz_path)

    if not path.exists():
        fail(f"SVN authz file not found: {path}")

    groups = {}
    in_groups = False

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()

        if not line or line.startswith("#") or line.startswith(";"):
            continue

        if line.lower() == "[groups]":
            in_groups = True
            continue

        if line.startswith("["):
            in_groups = False
            continue

        if not in_groups or "=" not in line:
            continue

        group_name, members_raw = line.split("=", 1)
        group_name = group_name.strip()

        members = [
            member.strip()
            for member in members_raw.split(",")
            if member.strip()
        ]

        if group_name and members:
            groups[group_name] = members

    return groups


def read_user_mapping():
    rows = read_csv_rows(
        USER_MAPPING_CSV,
        {"svn_username", "github_username"},
    )

    mapping = {}

    for row in rows:
        svn_username = row["svn_username"]
        github_username = row["github_username"]

        if not svn_username or not github_username:
            fail(
                "svn-user-github-mapping.csv contains an empty "
                "svn_username or github_username value"
            )

        mapping[svn_username] = github_username

    return mapping


def read_group_mapping():
    return read_csv_rows(
        INPUT_CSV,
        {
            "svn_group",
            "github_team_name",
            "github_team_slug",
            "repository_permission",
        },
    )


def get_existing_team(team_slug):
    result = subprocess.run(
        [
            "gh",
            "api",
            f"orgs/{os.environ['GITHUB_ORG']}/teams/{team_slug}",
        ],
        text=True,
        capture_output=True,
    )
    return result.returncode == 0

def create_team(team_name, team_slug):
    if get_existing_team(team_slug):
        log(f"GitHub team already exists: {team_slug}")
        return "already_exists"

    run_gh(
        [
            "--method",
            "POST",
            f"orgs/{GITHUB_ORG}/teams",
            "-f",
            f"name={team_name}",
            "-f",
            f"slug={team_slug}",
            "-f",
            "privacy=closed",
        ]
    )

    log(f"Created GitHub team: {team_slug}")
    return "created"


def add_team_member(team_slug, github_username):
    run_gh(
        [
            "--method",
            "PUT",
            f"orgs/{GITHUB_ORG}/teams/{team_slug}/memberships/"
            f"{github_username}",
        ]
    )

    log(
        f"Added GitHub user to team: "
        f"{github_username} → {team_slug}"
    )


def grant_repository_access(team_slug, permission):
    run_gh(
        [
            "--method",
            "PUT",
            f"orgs/{GITHUB_ORG}/teams/{team_slug}/repos/"
            f"{GITHUB_ORG}/{GITHUB_REPO}",
            "-f",
            f"permission={permission}",
        ]
    )

    log(
        f"Granted {permission} access to "
        f"{GITHUB_ORG}/{GITHUB_REPO} for team: {team_slug}"
    )


def write_results(rows):
    RESULT_CSV.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = [
        "svn_group",
        "github_team_name",
        "github_team_slug",
        "svn_username",
        "github_username",
        "repository_permission",
        "team_status",
        "member_status",
        "error",
    ]

    with RESULT_CSV.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main():
    missing = [
        name
        for name in REQUIRED_ENV
        if not os.environ.get(name)
    ]

    if missing:
        fail(
            "Missing required environment variables: "
            + ", ".join(missing)
        )

    svn_groups = parse_svn_groups(AUTHZ_FILE)
    user_mapping = read_user_mapping()
    group_mappings = read_group_mapping()

    if not svn_groups:
        fail(f"No SVN groups found in {AUTHZ_FILE}")

    if not group_mappings:
        fail(f"No group mappings found in {INPUT_CSV}")

    dry_run = os.environ.get("DRY_RUN", "false").lower() == "true"

    result_rows = []

    for mapping in group_mappings:
        svn_group = mapping["svn_group"]
        team_name = mapping["github_team_name"]
        team_slug = mapping["github_team_slug"]
        permission = mapping["repository_permission"]

        if svn_group not in svn_groups:
            log(f"WARNING: SVN group not found in authz: {svn_group}")
            continue

        svn_members = svn_groups[svn_group]

        log(
            f"Processing SVN group '{svn_group}' with members: "
            + ", ".join(svn_members)
        )

        if dry_run:
            team_status = "dry_run"
        else:
            team_status = create_team(team_name, team_slug)

        for svn_username in svn_members:
            github_username = user_mapping.get(svn_username)

            if not github_username:
                log(
                    f"WARNING: No GitHub username mapping for SVN user: "
                    f"{svn_username}"
                )

                result_rows.append(
                    {
                        "svn_group": svn_group,
                        "github_team_name": team_name,
                        "github_team_slug": team_slug,
                        "svn_username": svn_username,
                        "github_username": "",
                        "repository_permission": permission,
                        "team_status": team_status,
                        "member_status": "unmapped",
                        "error": (
                            f"No GitHub username mapping for SVN user "
                            f"{svn_username}"
                        ),
                    }
                )

                continue

            if dry_run:
                member_status = "dry_run"
            else:
                try:
                    add_team_member(team_slug, github_username)
                    member_status = "added"
                except SystemExit:
                    member_status = "failed"
                    raise

            result_rows.append(
                {
                    "svn_group": svn_group,
                    "github_team_name": team_name,
                    "github_team_slug": team_slug,
                    "svn_username": svn_username,
                    "github_username": github_username,
                    "repository_permission": permission,
                    "team_status": team_status,
                    "member_status": member_status,
                    "error": "",
                }
            )

        if dry_run:
            log(
                f"DRY RUN: Would grant {permission} access to "
                f"{team_slug} for {GITHUB_ORG}/{GITHUB_REPO}"
            )
        else:
            grant_repository_access(team_slug, permission)

    write_results(result_rows)
    log(f"SVN group mapping complete: {RESULT_CSV}")


if __name__ == "__main__":
    main()
