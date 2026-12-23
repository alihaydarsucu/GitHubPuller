from __future__ import annotations

import base64
import json
import os
import urllib.request

from . import __version__

GITHUB_API = "https://api.github.com"

def api_get(path: str, token: str = "") -> list | dict:
    """Make GitHub API call"""
    url = GITHUB_API + path
    req = urllib.request.Request(url)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", f"GitHubPuller/{__version__}")
    if token:
        req.add_header("Authorization", f"token {token}")
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode())

def fetch_all_repos(username: str, token: str = "") -> list:
    """Fetch all user repositories"""
    page, all_repos = 1, []

    # Default: public repositories of the requested user.
    endpoint_base = f"/users/{username}/repos"

    if token:
        # The authenticated /user/repos endpoint only returns the token
        # owner's repositories (including private ones). Use it only when the
        # requested username matches the token owner; otherwise we would show
        # repositories from the wrong account.
        try:
            me = api_get("/user", token).get("login", "")
        except Exception:
            me = ""

        if not username or not me or username.lower() == me.lower():
            endpoint_base = "/user/repos"

    while True:
        data = api_get(f"{endpoint_base}?per_page=100&page={page}", token)
        if not data:
            break
        all_repos.extend(data)
        page += 1
    return sorted(all_repos, key=lambda r: r["name"].lower())

def fetch_branches(username: str, repo: str, token: str = "") -> list:
    """Fetch repository branches"""
    page, branches = 1, []
    while True:
        data = api_get(
            f"/repos/{username}/{repo}/branches?per_page=100&page={page}",
            token,
        )
        if not data:
            break
        branches.extend(b["name"] for b in data)
        page += 1
    return branches

def git_env(token: str = "") -> dict:
    """Environment for git: no prompts, and the token sent as a header.

    Passing the token this way keeps it out of the clone URL, which git would
    otherwise save in the checkout's .git/config, and out of the process list.
    """
    env = os.environ.copy()
    env["GIT_TERMINAL_PROMPT"] = "0"
    if token:
        index = int(env.get("GIT_CONFIG_COUNT") or 0)
        credentials = base64.b64encode(f"x-access-token:{token}".encode()).decode()
        env["GIT_CONFIG_COUNT"] = str(index + 1)
        env[f"GIT_CONFIG_KEY_{index}"] = "http.https://github.com/.extraheader"
        env[f"GIT_CONFIG_VALUE_{index}"] = f"Authorization: Basic {credentials}"
    return env
