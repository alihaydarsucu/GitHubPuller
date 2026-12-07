from __future__ import annotations

import urllib.request
import json

GITHUB_API = "https://api.github.com"

def api_get(path: str, token: str = "") -> list | dict:
    """Make GitHub API call"""
    url = GITHUB_API + path
    req = urllib.request.Request(url)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "GithubPuller/1.0.8")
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