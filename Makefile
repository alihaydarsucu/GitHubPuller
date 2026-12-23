APP_ID := io.github.alihaydarsucu.GitHubPuller
VENV := $(HOME)/.local/share/github-puller-venv
LAUNCHER := $(HOME)/.local/bin/github-puller
DATA := $(HOME)/.local/share

.PHONY: help install install-sys install-venv desktop-files uninstall dev run run-debug test check-deps clean

help:
	@echo "Install"
	@echo "  make install-venv  Install into a private virtual environment (recommended)"
	@echo "  make install       Install with pip into your user environment"
	@echo "  make install-sys   Install for all users (uses sudo)"
	@echo "  make uninstall     Remove a user or virtual environment install"
	@echo ""
	@echo "Develop"
	@echo "  make check-deps    Check for GTK, libadwaita and git"
	@echo "  make dev           Install in editable mode"
	@echo "  make run           Run from this folder"
	@echo "  make run-debug     Run with GLib debug messages"
	@echo "  make test          Run the tests"
	@echo "  make clean         Remove build files"

install-venv: check-deps
	python3 -m venv --system-site-packages $(VENV)
	$(VENV)/bin/pip install --quiet .
	@mkdir -p $(dir $(LAUNCHER))
	@printf '#!/bin/sh\nexec "%s" "$$@"\n' "$(VENV)/bin/github-puller" > $(LAUNCHER)
	@chmod +x $(LAUNCHER)
	@$(MAKE) --no-print-directory desktop-files
	@echo "Installed. Start it from the application menu or run: github-puller"
	@case ":$$PATH:" in *":$(HOME)/.local/bin:"*) ;; *) echo "Add ~/.local/bin to your PATH, then log in again." ;; esac

install: check-deps
	pip install --user .
	@$(MAKE) --no-print-directory desktop-files
	@echo "Installed."

install-sys: check-deps
	sudo pip install .
	@sudo $(MAKE) --no-print-directory desktop-files DATA=/usr/share
	@echo "Installed for all users."

desktop-files:
	@install -Dm644 $(APP_ID).desktop $(DATA)/applications/$(APP_ID).desktop
	@install -Dm644 icons/$(APP_ID).svg $(DATA)/icons/hicolor/scalable/apps/$(APP_ID).svg
	@install -Dm644 $(APP_ID).metainfo.xml $(DATA)/metainfo/$(APP_ID).metainfo.xml
	@rm -f $(DATA)/icons/hicolor/*x*/apps/$(APP_ID).png # left by install.sh before 1.1.0
	@update-desktop-database $(DATA)/applications 2>/dev/null || true
	@gtk-update-icon-cache -f $(DATA)/icons/hicolor 2>/dev/null || true

uninstall:
	@pip uninstall -y github-puller --break-system-packages 2>/dev/null || true
	@rm -rf $(VENV)
	@rm -f $(LAUNCHER)
	@rm -f $(DATA)/applications/$(APP_ID).desktop
	@rm -f $(DATA)/icons/hicolor/*/apps/$(APP_ID).svg $(DATA)/icons/hicolor/*/apps/$(APP_ID).png
	@rm -f $(DATA)/metainfo/$(APP_ID).metainfo.xml
	@update-desktop-database $(DATA)/applications 2>/dev/null || true
	@gtk-update-icon-cache -f $(DATA)/icons/hicolor 2>/dev/null || true
	@echo "Removed. Settings are still in ~/.config/github-puller."

dev:
	pip install --user -e . --break-system-packages

run:
	python3 main.py

run-debug:
	G_MESSAGES_DEBUG=all python3 main.py

test:
	python3 -m unittest discover -s tests

check-deps:
	@command -v git >/dev/null || { echo "git is missing."; exit 1; }
	@python3 -c "import gi" 2>/dev/null || { echo "PyGObject (python3-gi) is missing."; exit 1; }
	@python3 -c "import gi; gi.require_version('Gtk', '4.0'); from gi.repository import Gtk" 2>/dev/null || { echo "GTK 4 (gir1.2-gtk-4.0) is missing."; exit 1; }
	@python3 -c "import gi; gi.require_version('Adw', '1'); from gi.repository import Adw; assert Adw.MINOR_VERSION >= 5" 2>/dev/null || { echo "libadwaita 1.5 or newer (gir1.2-adw-1) is missing."; exit 1; }

clean:
	@rm -rf build dist *.egg-info .pytest_cache
	@find . -name __pycache__ -type d -prune -exec rm -rf {} +
