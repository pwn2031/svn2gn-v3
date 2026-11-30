"""Reusable SVN command helpers."""

import os
import subprocess
from urllib.parse import quote

from .logging_utils import log


def run_svn_command(command, check=True):
    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
    )

    if check and result.returncode != 0:
        raise RuntimeError(
            f"SVN command failed: {' '.join(command)}\n"
            f"stdout: {result.stdout}\n"
            f"stderr: {result.stderr}"
        )

    return result


def svn_list(url):
    result = run_svn_command(
        ["svn", "list", url]
    )

    return [line.strip() for line in result.stdout.splitlines() if line.strip()]


def svn_info(url):
    result = run_svn_command(
        ["svn", "info", url]
    )

    return result.stdout


def svn_log(url, limit=100):
    result = run_svn_command(
        [
            "svn",
            "log",
            url,
            "--limit",
            str(limit),
        ]
    )

    return result.stdout


def svn_auth_args():
    username = os.environ.get("SVN_USERNAME")

    if not username:
        return []

    return [
        "--username",
        username,
        "--non-interactive",
    ]