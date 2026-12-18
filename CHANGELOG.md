# Changelog

All notable changes to this project are listed here ([Keep a Changelog](https://keepachangelog.com), [SemVer](https://semver.org)).

## [Unreleased]

- `pattern-vivaldi launch` drops a fullscreen layout left over from the last session: quit while fullscreen
  and Vivaldi used to start with no address bar or tabs in a normal window. `unstick_fullscreen = false` turns it off.
- `pattern-vivaldi launch` points bare-site-name address bar shortcuts at the front page (`youtube` →
  youtube.com, not a sign-in redirect you once landed on). `root_shortcuts = false` turns it off.
- `pattern set --skip a,b`: leave reload steps out for one switch (wallpaper, hyprland, waybar, dunst,
  kitty, eww, vivaldi, commands, background). Used by other desktops that own some of those, like orchard.
- A theme file's `[vivaldi]` table (`font`, `radius`) overrides the config for that theme (in `palette.json`).

- `pattern-vivaldi launch` starts a plain Vivaldi by default: Google sign-in refused browsers with the live
  DevTools pipe open. Live switching is opt-in (`--live` / `live = true`).

- `pattern-vivaldi`: Vivaldi follows the theme, live in open windows when started through `pattern-vivaldi launch`
  (own theme engine + CSS mod, font and radius options); `import-firefox` and `setup --default-browser`.

## [0.1.0] - 2026-12-10

- First release.
