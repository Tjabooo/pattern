#!/bin/sh
# pattern installer: links the CLI into ~/.local/bin, adds a desktop entry, seeds the config.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
bin="${XDG_BIN_HOME:-$HOME/.local/bin}"
conf="${XDG_CONFIG_HOME:-$HOME/.config}/pattern"
apps="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
mkdir -p "$bin" "$conf/templates" "$apps"
ln -sfn "$here/pattern" "$bin/pattern"
ln -sfn "$here/pattern-vivaldi" "$bin/pattern-vivaldi"
[ -f "$conf/config.toml" ] || { cp "$here/examples/config.toml" "$conf/config.toml"; echo "wrote $conf/config.toml (edit it)"; }
cat > "$apps/pattern.desktop" <<D
[Desktop Entry]
Type=Application
Name=Pattern
Comment=Switch the desktop colour scheme
Exec=$bin/pattern panel
Icon=preferences-desktop-color
Categories=Settings;DesktopSettings;
StartupWMClass=dev.tjabo.pattern
D
python3 -c 'import tomllib' 2>/dev/null || echo "note: pattern needs Python 3.11+"
/usr/bin/python3 -c 'import gi; gi.require_version("Gtk", "4.0")' 2>/dev/null || echo "note: no GTK4 for Python: 'pattern panel' falls back to rofi (install python-gobject + gtk4 for the panel)"
/usr/bin/python3 -c 'import numpy, PIL' 2>/dev/null || echo "note: no numpy/Pillow: wallpapers get a plain gradient instead of a recolour"
echo "installed: $bin/pattern  (try: pattern list)"
