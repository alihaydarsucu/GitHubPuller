#!/bin/sh
# Installs GitHub Puller for the current user. Pass --uninstall to remove it.
set -eu

VERSION=1.1.0
URL="https://github.com/alihaydarsucu/GitHubPuller/archive/refs/tags/v$VERSION.tar.gz"

if [ "$(id -u)" -eq 0 ]; then
    echo "Run this as your normal user, not as root." >&2
    exit 1
fi

for tool in curl tar make python3; do
    command -v "$tool" >/dev/null || { echo "$tool is missing. Install it and try again." >&2; exit 1; }
done

dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
curl -fsSL "$URL" -o "$dir/source.tar.gz"
tar -xzf "$dir/source.tar.gz" -C "$dir" --strip-components=1

if [ "${1:-}" = "--uninstall" ]; then
    make -s -C "$dir" uninstall
    exit
fi

if ! make -s -C "$dir" check-deps || ! python3 -c "import ensurepip" 2>/dev/null; then
    echo "On Debian 13+ or Ubuntu 24.04+, install what is needed with:" >&2
    echo "  sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-4.0 gir1.2-adw-1 python3-venv git" >&2
    exit 1
fi
make -s -C "$dir" install-venv
