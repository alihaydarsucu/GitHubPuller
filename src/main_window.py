from __future__ import annotations

import os
import shutil
import subprocess
import threading

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gio, GLib, Gtk

from .config import Config
from .github_api import fetch_all_repos, fetch_branches
from .repo_item import RepoItem

APP_VERSION = "1.0.8"


class _FallbackConfig:
    """Minimal config used when the real config cannot be loaded."""

    def __init__(self):
        self.data = {
            "username": "",
            "token": "",
            "target_dir": os.path.expanduser("~/Desktop/Projects"),
        }

    def get(self, key, default=""):
        return self.data.get(key, default)

    def set(self, key, value):
        pass

    @property
    def username(self):
        return self.data.get("username", "")

    @username.setter
    def username(self, value):
        pass

    @property
    def token(self):
        return self.data.get("token", "")

    @token.setter
    def token(self, value):
        pass

    @property
    def target_dir(self):
        return self.data.get("target_dir", os.path.expanduser("~/Desktop/Projects"))

    @target_dir.setter
    def target_dir(self, value):
        pass


class MainWindow(Adw.ApplicationWindow):
    """Main application window."""

    def __init__(self, app):
        super().__init__(application=app)
        self.set_title("GitHub Puller")
        self.set_default_size(760, 720)
        self.set_size_request(520, 480)

        try:
            self.config = Config()
        except Exception as error:
            print(f"Config error: {error}")
            self.config = _FallbackConfig()

        self.username = self.config.username
        self.token_val = self.config.token
        self.target_dir = self.config.target_dir
        self.repo_items: list[RepoItem] = []
        self.pull_running = False
        self.loading_repos = False
        self.show_public = True
        self.show_private = True

        self._build()

        if self.username:
            GLib.idle_add(self._load_repos)

    # -- Interface ---------------------------------------------------------

    def _build(self):
        self.toast_overlay = Adw.ToastOverlay()
        self.set_content(self.toast_overlay)

        toolbar = Adw.ToolbarView()
        self.toast_overlay.set_child(toolbar)

        header = Adw.HeaderBar()
        self.title_widget = Adw.WindowTitle(
            title="GitHub Puller",
            subtitle=f"@{self.username}" if self.username else "No account selected",
        )
        header.set_title_widget(self.title_widget)

        self.refresh_btn = Gtk.Button(icon_name="view-refresh-symbolic")
        self.refresh_btn.set_tooltip_text("Refresh repositories")
        self.refresh_btn.connect("clicked", lambda _: self._load_repos())
        header.pack_start(self.refresh_btn)

        settings_btn = Gtk.Button(icon_name="emblem-system-symbolic")
        settings_btn.set_tooltip_text("Settings")
        settings_btn.connect("clicked", self._show_settings)
        header.pack_end(settings_btn)

        toolbar.add_top_bar(header)

        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        toolbar.set_content(content)

        clamp = Adw.Clamp()
        clamp.set_maximum_size(720)
        clamp.set_tightening_threshold(480)
        clamp.set_hexpand(True)
        clamp.set_vexpand(True)
        content.append(clamp)

        main = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        main.set_hexpand(True)
        clamp.set_child(main)

        # Account row
        account_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        account_row.set_hexpand(True)
        account_row.set_margin_start(18)
        account_row.set_margin_end(18)
        account_row.set_margin_top(18)

        self.username_entry = Gtk.Entry()
        self.username_entry.set_placeholder_text("GitHub username")
        self.username_entry.set_text(self.username)
        self.username_entry.set_hexpand(True)
        self.username_entry.set_icon_from_icon_name(
            Gtk.EntryIconPosition.PRIMARY, "avatar-default-symbolic"
        )
        self.username_entry.connect("activate", self._on_username_activate)
        self.username_entry.connect("changed", lambda _: self._update_load_button())

        self.load_btn = Gtk.Button(label="Load")
        self.load_btn.connect("clicked", self._on_username_activate)

        account_row.append(self.username_entry)
        account_row.append(self.load_btn)
        main.append(account_row)

        # Search row
        search_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        search_row.set_hexpand(True)
        search_row.set_margin_start(18)
        search_row.set_margin_end(18)
        search_row.set_margin_top(12)

        self.search_entry = Gtk.SearchEntry()
        self.search_entry.set_placeholder_text("Search repositories")
        self.search_entry.set_hexpand(True)
        self.search_entry.connect("search-changed", self._on_search)
        search_row.append(self.search_entry)
        main.append(search_row)

        # Filters and bulk selection
        filter_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        filter_row.set_hexpand(True)
        filter_row.set_margin_start(18)
        filter_row.set_margin_end(18)
        filter_row.set_margin_top(12)
        filter_row.set_margin_bottom(12)

        self.filter_box = Gtk.Box(
            orientation=Gtk.Orientation.HORIZONTAL,
            spacing=0,
        )
        self.filter_box.add_css_class("linked")
        self.filter_buttons = {}
        first_filter = None
        filters = (("All", "all"), ("Public", "public"), ("Private", "private"))
        for label, name in filters:
            button = Gtk.ToggleButton(label=label)
            button.add_css_class("flat")
            if first_filter is None:
                first_filter = button
                button.set_active(True)
            else:
                button.set_group(first_filter)
            button.connect("clicked", self._on_filter_clicked, name)
            self.filter_buttons[name] = button
            self.filter_box.append(button)
        filter_row.append(self.filter_box)

        spacer = Gtk.Box()
        spacer.set_hexpand(True)
        filter_row.append(spacer)

        self.select_all_btn = Gtk.Button(label="Select all")
        self.select_all_btn.add_css_class("flat")
        self.select_all_btn.connect("clicked", lambda _: self._select_all(True))

        self.clear_btn = Gtk.Button(label="Clear")
        self.clear_btn.add_css_class("flat")
        self.clear_btn.connect("clicked", lambda _: self._select_all(False))

        filter_row.append(self.select_all_btn)
        filter_row.append(self.clear_btn)
        main.append(filter_row)

        # State stack
        self.stack = Gtk.Stack()
        self.stack.set_hexpand(True)
        self.stack.set_vexpand(True)
        self.stack.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        self.stack.set_transition_duration(160)
        main.append(self.stack)

        self.stack.add_named(self._make_welcome_page(), "welcome")
        self.stack.add_named(self._make_loading_page(), "loading")
        self.stack.add_named(self._make_error_page(), "error")
        self.stack.add_named(self._make_empty_page(), "empty")
        self.stack.add_named(self._make_filtered_page(), "filtered")
        self.stack.add_named(self._make_list_page(), "list")
        self.stack.set_visible_child_name("list" if self.username else "welcome")

        # Bottom action bar
        bottom = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        bottom.set_hexpand(True)
        bottom.set_margin_start(18)
        bottom.set_margin_end(18)
        bottom.set_margin_top(12)
        bottom.set_margin_bottom(14)

        dest_list = Gtk.ListBox()
        dest_list.set_selection_mode(Gtk.SelectionMode.NONE)
        dest_list.add_css_class("boxed-list")

        self.dest_row = Adw.ActionRow(title="Save to", subtitle=self.target_dir)
        self.dest_row.set_activatable(True)
        self.dest_row.set_tooltip_text("Choose destination folder")
        self.dest_row.add_prefix(Gtk.Image(icon_name="folder-symbolic"))

        choose_btn = Gtk.Button(label="Choose")
        choose_btn.add_css_class("flat")
        choose_btn.set_valign(Gtk.Align.CENTER)
        choose_btn.connect("clicked", self._browse_dir)
        self.dest_row.add_suffix(choose_btn)
        self.dest_row.connect("activated", self._browse_dir)

        dest_list.append(self.dest_row)
        bottom.append(dest_list)

        action_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        self.sel_label = Gtk.Label(label="No repositories selected")
        self.sel_label.add_css_class("dim-label")
        self.sel_label.set_xalign(0)
        self.sel_label.set_hexpand(True)

        self.pull_btn = Gtk.Button(label="Pull selected")
        self.pull_btn.add_css_class("suggested-action")
        self.pull_btn.connect("clicked", self._start_pull)

        action_row.append(self.sel_label)
        action_row.append(self.pull_btn)
        bottom.append(action_row)

        self.progress_bar = Gtk.ProgressBar()
        self.progress_bar.set_show_text(True)
        self.progress_bar.set_visible(False)
        bottom.append(self.progress_bar)

        bottom_clamp = Adw.Clamp()
        bottom_clamp.set_maximum_size(720)
        bottom_clamp.set_tightening_threshold(480)
        bottom_clamp.set_hexpand(True)
        bottom_clamp.set_child(bottom)
        toolbar.add_bottom_bar(bottom_clamp)

        self._update_selection_state()
        self._update_load_button()

    def _make_welcome_page(self):
        page = Adw.StatusPage()
        page.set_icon_name("system-users-symbolic")
        page.set_title("Load your repositories")
        page.set_description(
            "Enter a GitHub username to list public repositories. "
            "Add a token in Settings to include private ones."
        )
        return page

    def _make_loading_page(self):
        page = Adw.StatusPage(title="Loading repositories")
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        box.set_halign(Gtk.Align.CENTER)
        self.loading_spinner = Gtk.Spinner()
        self.loading_spinner.set_size_request(24, 24)
        box.append(self.loading_spinner)
        page.set_child(box)
        return page

    def _make_error_page(self):
        self.error_page = Adw.StatusPage(
            icon_name="dialog-error-symbolic",
            title="Could not load repositories",
        )
        retry_btn = Gtk.Button(label="Try again")
        retry_btn.set_halign(Gtk.Align.CENTER)
        retry_btn.connect("clicked", lambda _: self._load_repos())
        self.error_page.set_child(retry_btn)
        return self.error_page

    def _make_empty_page(self):
        self.empty_page = Adw.StatusPage(
            icon_name="folder-symbolic",
            title="No repositories found",
            description=(
                "This account has no repositories, or the current token "
                "cannot see them."
            ),
        )
        return self.empty_page

    def _make_filtered_page(self):
        self.filtered_page = Adw.StatusPage(
            icon_name="system-search-symbolic",
            title="No matches",
            description="Try a different search or filter.",
        )
        clear_btn = Gtk.Button(label="Clear filters")
        clear_btn.set_halign(Gtk.Align.CENTER)
        clear_btn.connect("clicked", lambda _: self._clear_filters())
        self.filtered_page.set_child(clear_btn)
        return self.filtered_page

    def _make_list_page(self):
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scrolled.set_hexpand(True)
        scrolled.set_vexpand(True)

        self.list_box = Gtk.ListBox()
        self.list_box.set_selection_mode(Gtk.SelectionMode.NONE)
        self.list_box.set_hexpand(True)
        self.list_box.add_css_class("boxed-list")
        self.list_box.set_margin_start(18)
        self.list_box.set_margin_end(18)
        self.list_box.set_margin_bottom(18)
        scrolled.set_child(self.list_box)
        return scrolled

    # -- Repository loading -------------------------------------------------

    def _load_repos(self):
        if self.loading_repos:
            return
        if not self.username:
            self._toast("Enter a GitHub username first", error=True)
            return

        self.loading_repos = True
        self._clear_list()
        self.repo_items.clear()
        self.loading_spinner.start()
        self.stack.set_visible_child_name("loading")
        self._update_selection_state()
        self._update_load_button()

        threading.Thread(target=self._fetch_repos_thread, daemon=True).start()

    def _fetch_repos_thread(self):
        try:
            repos = fetch_all_repos(self.username, self.token_val)
            GLib.idle_add(self._on_repos_loaded, repos, None)
        except Exception as error:
            GLib.idle_add(self._on_repos_loaded, None, str(error))

    def _on_repos_loaded(self, repos, error):
        self.loading_repos = False
        self.loading_spinner.stop()
        self._update_load_button()
        self._clear_list()

        if error:
            self.error_page.set_description(error)
            self.stack.set_visible_child_name("error")
            self._toast("Could not load repositories", error=True)
            self._update_selection_state()
            return

        if not repos:
            self.stack.set_visible_child_name("empty")
            self._update_selection_state()
            return

        for repo in repos:
            item = RepoItem(repo)
            self.repo_items.append(item)
            row = self._make_repo_row(item)
            self.list_box.append(row)
            item._row = row

        self.stack.set_visible_child_name("list")
        self._update_selection_state()
        self._apply_filters()
        self._toast(f"Loaded {len(repos)} repositories")

    def _make_repo_row(self, item: RepoItem) -> Adw.ActionRow:
        row = Adw.ActionRow()

        visibility = "Private" if item.private else "Public"
        same_owner = self._is_own_repo(item)
        row.set_title(item.name)
        row.set_subtitle(
            visibility if same_owner else f"{item.owner} · {visibility}"
        )

        check = Gtk.CheckButton()
        check.set_valign(Gtk.Align.CENTER)
        check.set_tooltip_text(f"Select {item.owner}/{item.name}")
        check.connect("toggled", self._on_check_toggled, item, row)
        row.add_prefix(check)
        item._check_widget = check

        branch_combo = Gtk.DropDown()
        branch_combo.set_valign(Gtk.Align.CENTER)
        branch_combo.set_halign(Gtk.Align.END)
        branch_combo.set_visible(False)
        branch_combo.set_tooltip_text(f"Branch for {item.owner}/{item.name}")
        branch_combo.connect("notify::selected", self._on_branch_changed, item)
        row.add_suffix(branch_combo)
        item._branch_combo = branch_combo

        branch_spinner = Gtk.Spinner()
        branch_spinner.set_visible(False)
        branch_spinner.set_valign(Gtk.Align.CENTER)
        row.add_suffix(branch_spinner)
        item._branch_spinner = branch_spinner

        row.item = item
        return row

    def _is_own_repo(self, item: RepoItem) -> bool:
        return item.owner.strip().lower() == self.username.strip().lower()

    def _repo_label(self, item: RepoItem) -> str:
        if self._is_own_repo(item):
            return item.name
        return f"{item.owner}/{item.name}"

    def _repo_destination(self, item: RepoItem) -> str:
        if self._is_own_repo(item):
            return os.path.join(self.target_dir, item.name)
        return os.path.join(self.target_dir, item.owner, item.name)

    # -- Interaction --------------------------------------------------------

    def _on_check_toggled(self, check, item: RepoItem, row):
        item.selected = check.get_active()
        if item.selected and not item.branches_loaded and not item.loading:
            self._load_branches(item)
        if not item.selected:
            item._branch_spinner.set_visible(False)
        item._branch_combo.set_visible(item.selected and item.branches_loaded)
        self._update_selection_state()

    def _load_branches(self, item: RepoItem):
        item.loading = True
        item._branch_spinner.start()
        item._branch_spinner.set_visible(True)
        threading.Thread(
            target=self._fetch_branches_thread,
            args=(item,),
            daemon=True,
        ).start()

    def _fetch_branches_thread(self, item: RepoItem):
        try:
            branches = fetch_branches(item.owner, item.name, self.token_val)
            GLib.idle_add(self._on_branches_loaded, item, branches, None)
        except Exception as error:
            GLib.idle_add(self._on_branches_loaded, item, None, str(error))

    def _on_branches_loaded(self, item: RepoItem, branches, error):
        item.loading = False
        item._branch_spinner.stop()
        item._branch_spinner.set_visible(False)

        if error or not branches:
            item.branches = [item.default_branch]
        else:
            item.branches = branches

        item.branches_loaded = True
        item.chosen_branch = (
            item.default_branch
            if item.default_branch in item.branches
            else item.branches[0]
        )

        string_list = Gtk.StringList()
        for branch in item.branches:
            string_list.append(branch)
        item._branch_combo.set_model(string_list)

        index = (
            item.branches.index(item.chosen_branch)
            if item.chosen_branch in item.branches
            else 0
        )
        item._branch_combo.set_selected(index)
        item._branch_combo.set_visible(item.selected)

    def _on_branch_changed(self, combo, _param, item: RepoItem):
        index = combo.get_selected()
        if 0 <= index < len(item.branches):
            item.chosen_branch = item.branches[index]

    def _on_search(self, entry):
        self._apply_filters()

    def _on_filter_clicked(self, button, name):
        if not button.get_active():
            # Keep one visibility filter active at all times.
            button.set_active(True)
            return

        self.show_public = name in ("all", "public")
        self.show_private = name in ("all", "private")
        self._apply_filters()

    def _apply_filters(self):
        query = self.search_entry.get_text().strip().lower()
        visible_count = 0
        for item in self.repo_items:
            search_match = (
                not query
                or query in item.name.lower()
                or query in item.owner.lower()
            )
            type_match = (
                self.show_private if item.private else self.show_public
            )
            visible = search_match and type_match
            item.visible = visible
            if visible:
                visible_count += 1
            if item._row is not None:
                item._row.set_visible(visible)

        if not self.repo_items:
            return

        current = self.stack.get_visible_child_name()
        if visible_count == 0 and current in ("list", "filtered"):
            self.stack.set_visible_child_name("filtered")
        elif visible_count and current == "filtered":
            self.stack.set_visible_child_name("list")

        self._update_selection_state()

    def _clear_filters(self):
        self.search_entry.set_text("")
        self.filter_buttons["all"].set_active(True)
        self.show_public = True
        self.show_private = True
        self._apply_filters()

    def _on_username_activate(self, *_):
        new_username = self.username_entry.get_text().strip()
        if not new_username:
            self._toast("Enter a GitHub username first", error=True)
            return

        if new_username != self.username:
            self.username = new_username
            self.config.username = new_username
            self.title_widget.set_subtitle(f"@{self.username}")
            self.repo_items.clear()

        # Reload on every activation so the button also works as a retry.
        self._load_repos()

    def _select_all(self, value: bool):
        for item in self.repo_items:
            if not value or item.visible:
                item._check_widget.set_active(value)
        self._update_selection_state()

    def _update_selection_state(self):
        count = sum(1 for item in self.repo_items if item.selected)

        if count == 0:
            summary = "No repositories selected"
        elif count == 1:
            summary = "1 repository selected"
        else:
            summary = f"{count} repositories selected"
        self.sel_label.set_label(summary)

        if self.pull_running:
            self.pull_btn.set_label("Pulling…")
        elif count:
            self.pull_btn.set_label(f"Pull {count} selected")
        else:
            self.pull_btn.set_label("Pull selected")

        enabled = count > 0 and not self.pull_running and not self.loading_repos
        self.pull_btn.set_sensitive(enabled)

        has_visible = any(item.visible for item in self.repo_items)
        self.select_all_btn.set_sensitive(has_visible)
        self.clear_btn.set_sensitive(count > 0)

    def _update_load_button(self):
        sensitive = (
            bool(self.username_entry.get_text().strip())
            and not self.loading_repos
        )
        self.load_btn.set_sensitive(sensitive)
        self.refresh_btn.set_sensitive(sensitive)

    def _clear_list(self):
        while True:
            child = self.list_box.get_first_child()
            if child is None:
                break
            self.list_box.remove(child)

    # -- Destination --------------------------------------------------------

    def _browse_dir(self, *_):
        dialog = Gtk.FileDialog()
        dialog.set_title("Choose destination folder")
        dialog.set_initial_folder(Gio.File.new_for_path(self.target_dir))
        dialog.select_folder(self, None, self._on_dir_selected)

    def _on_dir_selected(self, dialog, result):
        try:
            folder = dialog.select_folder_finish(result)
        except Exception:
            return
        if not folder:
            return

        self.target_dir = folder.get_path()
        self.config.target_dir = self.target_dir
        self.dest_row.set_subtitle(self.target_dir)
        self._toast("Destination updated")

    # -- Pull / clone -------------------------------------------------------

    def _start_pull(self, *_):
        if self.pull_running:
            return
        selected = [item for item in self.repo_items if item.selected]
        if not selected:
            self._toast("Select at least one repository", error=True)
            return

        self.pull_running = True
        self.progress_bar.set_visible(True)
        self.progress_bar.set_fraction(0)
        self.progress_bar.set_text("Preparing…")
        self._update_selection_state()

        threading.Thread(
            target=self._pull_thread,
            args=(selected,),
            daemon=True,
        ).start()

    def _pull_thread(self, items: list[RepoItem]):
        total = len(items)
        ok = fail = 0

        for index, item in enumerate(items):
            label = self._repo_label(item)
            GLib.idle_add(
                self.progress_bar.set_text,
                f"{label}:{item.chosen_branch} ({index + 1}/{total})",
            )
            GLib.idle_add(self.progress_bar.set_fraction, index / total)

            token = self.token_val
            if token:
                url = f"https://{token}@github.com/{item.owner}/{item.name}.git"
            else:
                url = f"https://github.com/{item.owner}/{item.name}.git"

            repo_dir = self._repo_destination(item)
            os.makedirs(os.path.dirname(repo_dir), exist_ok=True)

            try:
                git_cmd = self._get_git_executable()
                if os.path.isdir(os.path.join(repo_dir, ".git")):
                    self._run([git_cmd, "-C", repo_dir, "fetch", "--all"])
                    self._run([git_cmd, "-C", repo_dir, "checkout", item.chosen_branch])
                    self._run(
                        [git_cmd, "-C", repo_dir, "pull", "origin", item.chosen_branch]
                    )
                else:
                    self._run(
                        [git_cmd, "clone", "-b", item.chosen_branch, url, repo_dir]
                    )
                ok += 1
            except Exception as error:
                fail += 1
                GLib.idle_add(self._toast, f"{label}: {error}", True)

        GLib.idle_add(self._on_pull_done, ok, fail)

    def _get_git_executable(self):
        git_path = shutil.which("git")
        if not git_path:
            raise RuntimeError("Git was not found. Install git and try again.")
        return git_path

    def _run(self, command):
        env = os.environ.copy()
        env["GIT_TERMINAL_PROMPT"] = "0"
        result = subprocess.run(command, capture_output=True, text=True, env=env)
        if result.returncode != 0:
            raise RuntimeError(result.stderr.strip() or f"Exit code {result.returncode}")

    def _on_pull_done(self, ok, fail):
        self.pull_running = False
        self.progress_bar.set_fraction(1.0)
        GLib.timeout_add(1500, self._hide_progress)
        self._update_selection_state()

        if fail == 0:
            self._toast(f"Pulled {ok} repositories")
        else:
            self._toast(f"{ok} succeeded, {fail} failed", error=True)

    def _hide_progress(self):
        self.progress_bar.set_visible(False)
        return False

    # -- Settings -----------------------------------------------------------

    def _show_settings(self, *_):
        dialog = Adw.PreferencesDialog()
        dialog.set_title("Settings")
        dialog.set_search_enabled(False)

        page = Adw.PreferencesPage()
        dialog.add(page)

        token_group = Adw.PreferencesGroup(
            title="GitHub token",
            description=(
                "A personal access token with repo scope lets you load and "
                "update private repositories."
            ),
        )
        page.add(token_group)

        token_row = Adw.PasswordEntryRow(title="Personal access token")
        token_row.set_text(self.token_val)
        token_group.add(token_row)

        about_group = Adw.PreferencesGroup(title="About")
        page.add(about_group)

        about_row = Adw.ActionRow(
            title="GitHub Puller",
            subtitle=f"Version {APP_VERSION}",
        )
        about_row.add_prefix(Gtk.Image(icon_name="system-software-install-symbolic"))
        about_group.add(about_row)

        dialog.present(self)

        def _on_close(*_):
            new_token = token_row.get_text().strip()
            if new_token == self.token_val:
                return

            self.token_val = new_token
            self.config.token = new_token
            self._toast("Token saved" if new_token else "Token cleared")
            if self.username:
                GLib.idle_add(self._load_repos)

        dialog.connect("closed", _on_close)

    # -- Notifications ------------------------------------------------------

    def _toast(self, message: str, error: bool = False):
        toast = Adw.Toast(title=message)
        toast.set_timeout(3)
        self.toast_overlay.add_toast(toast)
