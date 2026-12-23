<p align="center">
  <img src="icons/io.github.alihaydarsucu.GitHubPuller.svg" alt="GitHub Puller" width="112">
</p>

<h1 align="center">GitHub Puller</h1>

<p align="center">
  Clone or update several GitHub repositories from one desktop window.
</p>

<p align="center">
  <a href="https://alihaydarsucu.github.io/GitHubPuller/">Website</a> ·
  <a href="#install">Install</a> ·
  <a href="#usage">Usage</a> ·
  <a href="#development">Development</a>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="Images/GithubPuller_dark.png">
    <img src="Images/GithubPuller_light.png" alt="GitHub Puller with seven repositories loaded and three selected for pulling" width="720">
  </picture>
</p>

GitHub Puller is a small GTK4 and libadwaita app for Linux. Enter a GitHub username, choose the repositories you need, and the app clones the missing ones or runs `git pull` in the existing checkouts.

## Features

- Lists repositories for any GitHub user.
- Loads private repositories when you add a personal access token.
- Search by repository or owner, and filter by visibility.
- Pick a branch for each repository before pulling.
- Clones missing repositories and updates existing checkouts.
- Remembers your username, token, and destination folder.
- Follows your system light or dark theme.

## Install

GitHub Puller needs GTK 4.10+, libadwaita 1.5+, PyGObject, and git.

```bash
# Debian 13+ / Ubuntu 24.04+
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-4.0 gir1.2-adw-1 python3-venv make git curl
```

Install the latest release for your user:

```bash
curl -fsSL https://raw.githubusercontent.com/alihaydarsucu/GitHubPuller/main/install.sh | sh
```

Or install from a checkout:

```bash
git clone https://github.com/alihaydarsucu/GitHubPuller.git
cd GitHubPuller
make install-venv
```

Both create a private virtual environment and add `github-puller` to `~/.local/bin`. Start the app from your application menu, or run `github-puller` if that directory is on your `PATH`.

To remove it, run `make uninstall` in a checkout, or:

```bash
curl -fsSL https://raw.githubusercontent.com/alihaydarsucu/GitHubPuller/main/install.sh | sh -s -- --uninstall
```

Your repositories and settings are kept.

## Usage

1. Enter your GitHub username and press **Load**.
2. Select the repositories you want to update.
3. Choose a branch for each selected repository if you do not want its default branch.
4. Choose a destination folder. The default is `~/Desktop/Projects`.
5. Press **Pull selected**.

GitHub Puller clones a repository when the destination folder does not contain a checkout, and runs `git pull` when it does.

Repositories owned by the entered account are saved directly in the destination folder. Repositories from other owners are saved under a subfolder named after the owner, so repositories with the same name do not collide.

## Private repositories

Create a personal access token on GitHub:

1. Open [GitHub token settings](https://github.com/settings/tokens).
2. Create a classic token with the `repo` scope, or a fine-grained token with read access to the repositories you need.
3. Paste the token into **Settings → GitHub token**.

The token is stored in `~/.config/github-puller/config.json` with user-only permissions. It is passed to git as a request header and is not written into your checkouts.

## Development

```bash
git clone https://github.com/alihaydarsucu/GitHubPuller.git
cd GitHubPuller
python3 -m venv --system-site-packages .venv
source .venv/bin/activate
python -m pip install -e .
python main.py
```

`make check-deps` verifies the GTK, libadwaita, and git dependencies. `make test` runs the tests. The website is the static page in `website/`.

## Contributing

Issues and pull requests are welcome. For larger changes, open an issue first so we can agree on the approach.

## License

MIT. See [LICENSE](LICENSE).
