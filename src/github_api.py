import urllib.request
import urllib.error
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

def fetch_authenticated_username(token: str) -> str:
    """Fetch authenticated username from token"""
    if not token:
        return ""
    try:
        data = api_get("/user", token)
        return data.get("login", "")
    except urllib.error.HTTPError:
        return ""
    except Exception:
        return ""

def fetch_all_repos(username: str, token: str = "") -> list:
    """Fetch all user repositories"""
    page, all_repos = 1, []

    # If token belongs to the requested user, include private repos via /user/repos.
    # If requested username is different, always use public user endpoint for that username.
    endpoint_base = f"/users/{username}/repos"
    if token:
        auth_username = fetch_authenticated_username(token)
        if (not username and auth_username) or (auth_username and auth_username.lower() == username.lower()):
            endpoint_base = "/user/repos"
        elif not username and not auth_username:
            endpoint_base = "/user/repos"
    
    while True:
        page_path = f"{endpoint_base}?per_page=100&page={page}"
        try:
            data = api_get(page_path, token)
        except urllib.error.HTTPError as e:
            if e.code == 401 and token and endpoint_base.startswith("/users/"):
                data = api_get(page_path, "")
            else:
                raise
        if not data:
            break
        all_repos.extend(data)
        page += 1
    return sorted(all_repos, key=lambda r: r["name"].lower())

def fetch_branches(username: str, repo: str, token: str = "") -> list:
    """Fetch repository branches"""
    data = api_get(f"/repos/{username}/{repo}/branches?per_page=100", token)
    return [b["name"] for b in data]