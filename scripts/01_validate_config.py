#!/usr/bin/env python3

"""PHASE 0.1: Validate configuration and required tools."""

import os
import shutil
from pathlib import Path

from scripts.lib.logging_utils import log
from scripts.lib.validators import validate_environment


def command_exists(command):
    return shutil.which(command) is not None


def main():
    validate_environment()

    required_commands = [
        "python3",
        "git",
        "svn",
        "git-svn",
        "gh",
    ]

    missing = [
        command
        for command in required_commands
        if not command_exists(command)
    ]

    if missing:
        raise RuntimeError(
            f"Missing required commands: {', '.join(missing)}"
        )

    if not Path(os.environ["AUTHOR_MAPPING_FILE"]).exists():
        raise RuntimeError("Author mapping file is missing")

    log("Configuration and required tools validated successfully")


if __name__ == "__main__":
    main()