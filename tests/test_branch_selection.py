import unittest
from types import SimpleNamespace

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

from src.main_window import MainWindow
from src.repo_item import RepoItem


@unittest.skipUnless(Gtk.init_check(), "needs a display")
class BranchSelectionTest(unittest.TestCase):
    def test_default_branch_is_preselected(self):
        item = RepoItem({"name": "app", "default_branch": "main"})
        item._branch_combo = Gtk.DropDown()
        item._branch_combo.connect(
            "notify::selected",
            lambda combo, param: MainWindow._on_branch_changed(None, combo, param, item),
        )
        item._branch_spinner = Gtk.Spinner()

        MainWindow._on_branches_loaded(
            SimpleNamespace(), item, ["develop", "main"], None
        )

        self.assertEqual(item.chosen_branch, "main")
        self.assertEqual(item._branch_combo.get_selected(), 1)


if __name__ == "__main__":
    unittest.main()
