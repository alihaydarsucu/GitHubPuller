"""Marigold and deep green, the colors of the icon and the website."""
import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gtk

LIGHT = {
    "window_bg_color": "#eff4f1", "window_fg_color": "#12312b",
    "view_bg_color": "#ffffff", "view_fg_color": "#12312b",
    "card_bg_color": "#ffffff", "card_fg_color": "#12312b",
    "dialog_bg_color": "#eff4f1", "dialog_fg_color": "#12312b",
    "popover_bg_color": "#ffffff", "popover_fg_color": "#12312b",
    "headerbar_bg_color": "#f7b91c", "headerbar_fg_color": "#12312b",
    "accent_bg_color": "#f7b91c", "accent_fg_color": "#12312b",
    "accent_color": "#1d5a4c",
    "action_bg": "#12312b", "action_fg": "#ffffff",
}
DARK = {
    "window_bg_color": "#0b1b17", "window_fg_color": "#e8f1ed",
    "view_bg_color": "#0b1f1a", "view_fg_color": "#e8f1ed",
    "card_bg_color": "#14322b", "card_fg_color": "#e8f1ed",
    "dialog_bg_color": "#102a24", "dialog_fg_color": "#e8f1ed",
    "popover_bg_color": "#14322b", "popover_fg_color": "#e8f1ed",
    "headerbar_bg_color": "#12463b", "headerbar_fg_color": "#f3f8f5",
    "accent_bg_color": "#f7b91c", "accent_fg_color": "#12312b",
    "accent_color": "#f7b91c",
    "action_bg": "#f7b91c", "action_fg": "#12312b",
}
RULES = """
.main-header { background: @headerbar_bg_color; color: @headerbar_fg_color; }
button.suggested-action { background-color: @action_bg; color: @action_fg; }
progressbar > trough > progress { background-color: @accent_bg_color; }
"""


def install():
    """Apply the palette and keep it in step with the system style."""
    manager = Adw.StyleManager.get_default()
    provider = Gtk.CssProvider()
    Gtk.StyleContext.add_provider_for_display(
        Gdk.Display.get_default(), provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
    )

    def update(*_):
        if manager.get_high_contrast():
            provider.load_from_string("")  # leave the system's colors alone
            return
        colors = DARK if manager.get_dark() else LIGHT
        defines = "".join(f"@define-color {k} {v};\n" for k, v in colors.items())
        provider.load_from_string(defines + RULES)

    manager.connect("notify::dark", update)
    manager.connect("notify::high-contrast", update)
    update()
