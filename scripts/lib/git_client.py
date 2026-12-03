"""Reusable Git command helpers."""

import subprocess
from pathlib import Path

from .logging_utils import log


def run_git_command(command, cwd=None, check=True, env=None):
    result = subprocess.run(
        command,
        cwd=cwd,
        capture_output=True,
        text=True,
        env=env,
    )

    if check and result.returncode != 0:
        raise RuntimeError(
            f"Git command failed: {' '.join(command)}\n"
            f"stdout: {result.stdout}\n"
            f"stderr: {result.stderr}"
        )

    return result

def git_repository_exists(path):
    return Path(path, ".git").exists()


def list_local_branches(repository_path):
    result = run_git_command(
        ["git", "branch", "--format=%(refname:short)"],
        cwd=repository_path,
    )

    return [branch for branch in result.stdout.splitlines() if branch]


def list_local_tags(repository_path):
    result = run_git_command(
        ["git", "tag"],
        cwd=repository_path,
    )

    return [tag for tag in result.stdout.splitlines() if tag]


def count_commits(repository_path, branch="HEAD"):
    result = run_git_command(
        ["git", "rev-list", "--count", branch],
        cwd=repository_path,
    )

    return int(result.stdout.strip())


def add_remote(repository_path, name, url):
    run_git_command(
        ["git", "remote", "add", name, url],
        cwd=repository_path,
        check=False,
    )


def push_all(repository_path, remote="origin"):
    run_git_command(
        ["git", "push", remote, "--all"],
        cwd=repository_path,
    )

    run_git_command(
        ["git", "push", remote, "--tags"],
        cwd=repository_path,
    )
