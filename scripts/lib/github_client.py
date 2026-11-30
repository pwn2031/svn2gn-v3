"""Reusable GitHub REST API helpers."""

import os

import requests

from .logging_utils import log

GITHUB_API = "https://api.github.com"


def github_headers():
    return {
        "Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }


def github_request(method, endpoint, payload=None, expected_status=(200, 201)):
    url = f"{GITHUB_API}{endpoint}"

    response = requests.request(
        method,
        url,
        headers=github_headers(),
        json=payload,
        timeout=60,
    )

    if response.status_code not in expected_status:
        raise RuntimeError(
            f"GitHub API {method} {endpoint} failed with "
            f"status {response.status_code}: {response.text}"
        )

    if response.text:
        return response.json()

    return {}