"""Configuration, SVN layout, and GitHub validation helpers."""

import os
import re
from pathlib import Path

REQUIRED_ENV_VARS = [
    "SVN_SOURCE_URL",
    "SVN_MIRROR_URL",
    "GITHUB_ORG",
    "GITHUB_TOKEN",
    "DRY_RUN",
    "WORKSPACE_DIR",
    "INVENTORY_DIR",
    "MIGRATION_DIR",
    "REPORTS_DIR",
    "LOGS_DIR",
    "WORKING_CLONES_DIR",
    "SVN_REPOSITORIES_FILE",
    "AUTHOR_MAPPING_FILE",
]

SECRET_PATTERNS = [
    r"(?i)aws_access_key_id\s*=\s*[A-Z0-9]{20}",
    r"(?i)aws_secret_access_key\s*=\s*[A-Za-z0-9/+=]{40}",
    r"(?i)api[_-]?key\s*=\s*['\"][A-Za-z0-9_\-]{16,}['\"]",
    r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----",
    r"(?i)password\s*=\s*['\"][^'\"]{8,}['\"]",
    r"ghp_[A-Za-z0-9]{36}",
    r"glpat-[A-Za-z0-9_\-]{20,}",
]


def validate_environment():
    missing = [
        variable
        for variable in REQUIRED_ENV_VARS
        if not os.environ.get(variable)
    ]

    if missing:
        raise RuntimeError(
            f"Missing required environment variables: {', '.join(missing)}"
        )

    for directory in [
        "INVENTORY_DIR",
        "MIGRATION_DIR",
        "REPORTS_DIR",
        "LOGS_DIR",
        "WORKING_CLONES_DIR",
    ]:
        Path(os.environ[directory]).mkdir(parents=True, exist_ok=True)

    if not Path(os.environ["SVN_REPOSITORIES_FILE"]).exists():
        raise RuntimeError(
            f"SVN repositories file not found: "
            f"{os.environ['SVN_REPOSITORIES_FILE']}"
        )

    if not Path(os.environ["AUTHOR_MAPPING_FILE"]).exists():
        raise RuntimeError(
            f"Author mapping file not found: "
            f"{os.environ['AUTHOR_MAPPING_FILE']}"
        )


def validate_svn_layout(layout):
    allowed = {"stdlayout", "custom"}

    if layout not in allowed:
        raise RuntimeError(
            f"Invalid SVN layout '{layout}'. Allowed values: {', '.join(allowed)}"
        )


def detect_secrets(text):
    findings = []

    for pattern in SECRET_PATTERNS:
        matches = re.findall(pattern, text)

        if matches:
            findings.extend(matches)

    return findings