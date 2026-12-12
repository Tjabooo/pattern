# pattern

[![CI](https://github.com/Tjabooo/pattern/actions/workflows/ci.yml/badge.svg)](https://github.com/Tjabooo/pattern/actions/workflows/ci.yml) [![Release](https://img.shields.io/github/v/release/Tjabooo/pattern?include_prereleases&sort=semver)](https://github.com/Tjabooo/pattern/releases) [![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

One palette, the whole desktop: a colour-scheme switcher for Hyprland rices, with a panel to pick from.

![the panel](docs/panel.png)

Pick a theme and pattern rewrites the palette in every format your desktop reads, recolours your
wallpaper to match, and reloads what is running: Hyprland borders, Waybar, eww widgets, rofi, dunst,
hyprlock, Alacritty/kitty, GTK/libadwaita apps, and any config file you turn into a template. It can
switch several machines at once over SSH.

## Features

- **18 themes**: Ember, Neon, Dogma, Vesper, Pattern Blue, SEELE, Unit-01, Sakura, Matcha, Abyss, Glacier,
  Tokyo-3, Copper, Coral, Mint Chip, Merlot, Graphite and Paper (light). A theme is a small TOML
  file; drop your own in `~/.config/pattern/themes/`.
- **The panel** (`pattern panel`, GTK4): every theme drawn as a mini desktop, click to apply, the
  panel recolours itself with everything else. Falls back to a rofi menu with swatches when GTK4
  for Python is missing (`pattern rofi`).
- **Live switching**: Hyprland via `hyprctl eval` (no reload), Waybar `SIGUSR2`, `eww reload`,
  `dunstctl reload`, kitty `SIGUSR1`, Alacritty's own file watch, swaybg/hyprpaper swap without a flash.
- **Wallpaper recolour**: a luminance gradient map turns any picture into the theme's colours
  (warm parts follow the accent, cool parts the second accent). Hand-made pictures can be pinned per theme.
- **`pattern adopt`** turns any config into a template. Exact palette colours become `{{accent}}`;
  hand-tuned shades become a mix of two palette colours (`{{mix(accent,white,0.2)}}`), so a lighter
  orange in an orange theme becomes a lighter blue in a blue one. `--inline css|scss` rewrites GTK
  CSS / SCSS in place as `@accent`, `mix()` and `alpha()` over an imported palette instead.
- **Vivaldi** (`pattern-vivaldi`): the browser gets a "pattern" theme through its own theme engine
  plus a CSS mod (accent edge on the open tab, sunken address field, your font and corner radius),
  written into the profile every time `pattern-vivaldi launch` starts it. Optional `--live` mode
  recolours open windows on the spot, at the price of Google sign-in (see below).
- **Several machines**: `pattern set THEME --all` (or ALL MACHINES in the panel) applies it on every
  host in `[hosts]` over SSH.
- Python 3.11+ standard library only. Optional: PyGObject + GTK4 (panel), numpy + Pillow (recolour).

## Install

```sh
git clone https://github.com/Tjabooo/pattern && cd pattern && ./install.sh
```

Arch: `pacman -S python-gobject gtk4 python-numpy python-pillow` for the panel and recolouring.

## Usage

```sh
pattern panel                 # the picker (bind it: SUPER+ALT+P)
pattern list                  # themes, * = active
pattern set abyss             # apply here
pattern set abyss --all       # apply on every machine in [hosts]
pattern set abyss --no-wallpaper --skip hyprland,kitty,background   # leave some steps out this once
pattern random | pattern home # any other theme | back to your own
pattern adopt ~/.config/cava/config          # make a template out of a config
pattern adopt ~/.config/myapp/style.css --inline css
```

## Vivaldi

```sh
pattern-vivaldi setup --default-browser   # desktop entry that starts Vivaldi via `launch`, theme the profiles
pattern-vivaldi launch                    # bind this to your browser key
pattern-vivaldi launch --live             # with the DevTools channel (needed by import-firefox)
pattern-vivaldi import-firefox            # logins, bookmarks and history from your default Firefox profile
pattern-vivaldi import-firefox --only passwords   # just one kind (passwords,history,bookmarks)
pattern-vivaldi status
```

`launch` writes the current theme into every Vivaldi profile and starts Vivaldi; a theme switch
reaches Vivaldi on its next start (new windows pick up the CSS part right away). Links opened while
Vivaldi runs go to the running browser as usual. Options live in `[vivaldi]` in `config.toml` (`font`,
`radius`, `flags`, `live`); a theme file can bring its own `[vivaldi]` `font` and `radius`. Add your own `*.css` files to `~/.config/pattern/current/vivaldi/` and
Vivaldi loads them too.

`launch --live` (or `live = true`) also opens a private DevTools channel (`--remote-debugging-pipe`,
two pipes only the launcher holds, no TCP port) and `pattern set` recolours open windows through it.
Websites can tell a browser with an open DevTools channel apart: **Google refuses to sign in** ("This
browser or app may not be secure") and bot checks get stricter, even with
`--disable-blink-features=AutomationControlled`. So it's off by default; `import-firefox` needs it
for the duration of the import.

`import-firefox` uses Vivaldi's importer for bookmarks and history. Vivaldi's importer can't decrypt the
logins of current Firefox versions, so passwords go another way: the system NSS library (the one Firefox
uses) decrypts them, and Chromium's password manager stores them through the same call as its "Add
password" button. Plain text stays in memory and only passes over the private socket and pipe.
Firefox profiles with a primary password are refused.

## Hooking a config up

pattern writes the palette to `~/.config/pattern/current/` on every switch. Import it:

| Program | Line |
| --- | --- |
| GTK CSS (Waybar, apps) | `@import url("../pattern/current/colors.css");` then use `@accent`, `@bg`, ... |
| GTK3/4 / libadwaita | `@import url("../pattern/current/gtk.css");` in `~/.config/gtk-{3,4}.0/gtk.css` |
| eww / SCSS | `@import "../../pattern/current/colors";` then `$accent`, `$bg`, ... |
| rofi | `@import "~/.config/pattern/current/colors.rasi"` |
| Hyprland (Lua) | `pcall(dofile, os.getenv("HOME") .. "/.config/pattern/current/hyprland.lua")` at the end |
| hyprlock | `source = ~/.config/pattern/current/hyprlock-vars.conf` (`$pt_accent`, ...) or a template |
| Alacritty | `[general] import = ["~/.config/pattern/current/alacritty.toml"]` |
| kitty | `include ~/.config/pattern/current/kitty.conf` |
| shell / scripts | `. ~/.config/pattern/current/colors.sh` or read `palette.json` |
| dunst | template rendered to `~/.config/dunst/dunstrc.d/90-pattern.conf` |

Everything else: `pattern adopt FILE` and it is re-rendered on each switch. Adopt keeps the original as `templates/NAME@THEME`, so going back to that theme restores the file byte for byte.
`contrib/migrate-deck-rice.py` does all of the above in one go for a Waybar + rofi + eww + hyprlock + dunst rice.

## Configuration

`~/.config/pattern/config.toml`; every key is optional. See [examples/config.toml](examples/config.toml).

## Themes

Tokens: `bg panel raised line fg subtext dim faint accent accent2 deep soft alert ok warn info on_accent shadow`,
plus 16 terminal colours (`[term]`, derived from the palette when left out). Only
`bg panel line fg dim accent accent2` are required; `light = true` marks a light theme. An optional
`[vivaldi]` table (`font`, `radius`) overrides the config's for that theme. A template next to a file
named `<template>@<theme>` uses that file as-is for that theme.

Template syntax: `{{token}}` → `#rrggbb`; formats `.hex` (`rrggbb`), `.upper`, `.rgb` (`r, g, b`), `.ansi` (`r;g;b`),
`.rgba:0.5`, `.hypr:ff` (`rgba(rrggbbff)`), `.hexa:cc`, `.hsl`, `.hsla:0.2`; `{{mix(a,b,0.3)}}` mixes
two tokens (`white` and `black` included).

## How it works

`pattern set` loads the theme, derives missing colours, writes ~14 palette formats plus your
templates atomically, points `current/wallpaper.png` and `lock.png` at the recoloured (cached)
pictures, then runs the reloads. From SSH or a systemd unit it finds the Hyprland and Wayland sockets itself.

## License

MIT
