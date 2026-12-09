#!/usr/bin/python3
"""Move a "deck" rice (waybar + rofi + eww + hyprlock + dunst + alacritty/kitty + Hyprland Lua)
from hard-coded colours to pattern's generated palette. Idempotent; backs every file up to
~/.config/pattern/backups/<stamp>/ first.

  migrate-deck-rice.py --home THEME [--eww DIR]... [--dry-run]

THEME is the palette the files are in now (their colours are matched against it).
"""
from __future__ import annotations

import argparse
import importlib.machinery
import importlib.util
import json
import re
import shutil
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
_l = importlib.machinery.SourceFileLoader("pattern_core", str(HERE / "pattern"))
_s = importlib.util.spec_from_loader("pattern_core", _l)
P = importlib.util.module_from_spec(_s)
_l.exec_module(P)

H = Path.home()
CFG = H / ".config"
STAMP = time.strftime("%Y%m%d-%H%M%S")
BACK = P.CONF / "backups" / STAMP
DRY = False
done: list[str] = []


def backup(p: Path):
    dst = BACK / p.relative_to(H)
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(p, dst)


def save(p: Path, text: str, what: str):
    if p.read_text() == text:
        return
    done.append(f"{p.relative_to(H)}: {what}")
    if DRY:
        return
    backup(p)
    p.write_text(text)


def names(theme) -> set[str]:
    return {k.replace("_", "-") for k, _ in P.named(theme)} | {k for k, _ in P.named(theme)}


def css_file(p: Path, theme, imp: str):
    if not p.exists():
        return
    t = p.read_text()
    if "pattern/current" in t:
        return
    known = names(theme)
    lines, out, put = t.split("\n"), [], False
    for line in lines:
        m = re.match(r"\s*@define-color\s+([\w-]+)\s+(.+?);", line)
        if m and m.group(1) in known and (re.match(r"#[0-9a-fA-F]{6}", m.group(2).strip()) or m.group(2).strip().startswith("@")):
            if not put:
                out.append(f'@import url("{imp}");   /* palette: pattern (SUPER+ALT+P) */')
                put = True
            continue
        out.append(line)
    if not put:
        # nothing to drop: import goes after the leading comment block
        i = 0
        while i < len(out) and (out[i].startswith("/*") or out[i].startswith(" ") or out[i].strip() == "" or "*/" in out[i]):
            if "*/" in out[i]:
                i += 1
                break
            i += 1
        out.insert(i, f'@import url("{imp}");   /* palette: pattern (SUPER+ALT+P) */')
    new, n, missed = P.inline_vars("\n".join(out), theme, "css")
    save(p, new, f"palette import + {n} literal colours -> variables" + (f" (kept {', '.join(missed)})" if missed else ""))


def scss_file(p: Path, theme, imp: str):
    if not p.exists():
        return
    t = p.read_text()
    if "pattern/current" in t:
        return
    known = names(theme)
    out, put = [], False
    for line in t.split("\n"):
        m = re.match(r"\s*\$([\w-]+)\s*:\s*(#[0-9a-fA-F]{6}|\$[\w-]+)\s*;", line)
        if m and m.group(1) in known:
            if not put:
                out.append(f'@import "{imp}";   // palette: pattern (SUPER+ALT+P)')
                put = True
            continue
        out.append(line)
    if not put:
        out.insert(0, f'@import "{imp}";   // palette: pattern (SUPER+ALT+P)')
    new, n, missed = P.inline_vars("\n".join(out), theme, "scss")
    save(p, new, f"palette import + {n} literal colours -> variables" + (f" (kept {', '.join(missed)})" if missed else ""))


def rasi_colors(p: Path):
    if not p.exists() or "pattern/current" in p.read_text():
        return
    save(p, '/* palette: pattern (SUPER+ALT+P) writes it on every switch */\n'
            '@import "~/.config/pattern/current/colors.rasi"\n', "now imports pattern's colors.rasi")


def rasi_others(d: Path, theme):
    """rofi has no mix(): literal colours in the other .rasi files become templates"""
    for p in sorted(d.glob("*.rasi")):
        if p.name == "colors.rasi":
            continue
        t = p.read_text()
        tmpl, n, _ = P.templatize(t, theme)
        if n:
            adopt_template(p, theme, f"rofi-{p.name}", str(p))


def template_into(src: Path, theme, name: str, dst: Path):
    """template from src, rendered to dst (src itself untouched)"""
    tdir = P.CONF / "templates"
    tdir.mkdir(parents=True, exist_ok=True)
    tf = tdir / name
    if tf.exists():
        return
    tmpl, n, missed = P.templatize(src.read_text(), theme)
    done.append(f"templates/{name}: {n} colours -> tokens, renders to {dst}" + (f" (kept {', '.join(missed)})" if missed else ""))
    if DRY:
        return
    tf.write_text(tmpl)
    tf.with_name(f"{name}@{theme.id}").write_text(src.read_text())
    register(name, dst)


def adopt_template(p: Path, theme, name: str, dst: str):
    template_into(p, theme, name, Path(dst))


def register(name: str, dst: Path | str):
    cf = P.CONF / "config.toml"
    cur = cf.read_text() if cf.exists() else ""
    if f'src = "{name}"' in cur:
        return
    d = str(dst).replace(str(H), "~", 1)
    with cf.open("a") as f:
        f.write(f'\n[[template]]\nsrc = "{name}"\ndst = "{d}"\n')


def hyprlock(theme):
    p = CFG / "hypr/hyprlock.conf"
    if not p.exists() or "pattern/current" in p.read_text():
        return
    t = p.read_text()
    # the lock picture follows the theme too
    t2 = re.sub(r"(?m)^(\s*path\s*=\s*)\S+\.(png|jpe?g)\s*$", r"\1~/.config/pattern/current/lock.png", t, count=1)
    tdir = P.CONF / "templates"
    tdir.mkdir(parents=True, exist_ok=True)
    tmpl, n, missed = P.templatize(t2, theme)
    done.append(f"templates/hyprlock.conf: {n} colours -> tokens" + (f" (kept {', '.join(missed)})" if missed else ""))
    if not DRY:
        (tdir / "hyprlock.conf").write_text(tmpl)
        (tdir / f"hyprlock.conf@{theme.id}").write_text(t2)
        register("hyprlock.conf", P.OUT / "hyprlock.conf")
    save(p, "# palette + layout: ~/.config/pattern/templates/hyprlock.conf, rendered by pattern (SUPER+ALT+P)\n"
            "source = ~/.config/pattern/current/hyprlock.conf\n", "now sources pattern's render")


def dunst(theme):
    p = CFG / "dunst/dunstrc"
    if not p.exists():
        return
    d = CFG / "dunst/dunstrc.d"
    if not DRY:
        d.mkdir(exist_ok=True)
    template_into(p, theme, "dunstrc", d / "90-pattern.conf")


def alacritty():
    p = CFG / "alacritty/alacritty.toml"
    if not p.exists() or "pattern/current" in p.read_text():
        return
    out, skip = [], False
    for line in p.read_text().split("\n"):
        m = re.match(r"\s*\[\[?([\w.\"-]+)\]\]?", line)
        if m:
            skip = m.group(1) == "colors" or m.group(1).startswith("colors.")
        if not skip:
            out.append(line)
    t = "\n".join(out).rstrip() + "\n"
    imp = 'import = ["~/.config/pattern/current/alacritty.toml"]   # colours: pattern (SUPER+ALT+P)'
    if re.search(r"(?m)^\[general\]", t):
        t = re.sub(r"(?m)^\[general\]\n", "[general]\n" + imp + "\n", t, count=1)
    else:
        t = "[general]\n" + imp + "\n\n" + t
    save(p, t, "colours now imported from pattern")


def kitty():
    p = CFG / "kitty/kitty.conf"
    if not p.exists() or "pattern/current" in p.read_text():
        return
    save(p, p.read_text().rstrip() + "\n\n# colours: pattern (SUPER+ALT+P), last so it wins\ninclude ~/.config/pattern/current/kitty.conf\n",
         "includes pattern's kitty.conf")


def gtk(theme):
    for v in ("gtk-3.0", "gtk-4.0"):
        p = CFG / v / "gtk.css"
        if not p.exists():
            continue
        t = p.read_text()
        if "pattern/current" in t:
            continue
        # drop own @define-color lines (libadwaita names), keep everything else
        out = [line for line in t.split("\n") if not re.match(r"\s*@define-color\s+\w+_color\s", line)]
        out.append('@import url("../pattern/current/gtk.css");   /* palette: pattern (SUPER+ALT+P) */')
        save(p, "\n".join(out).rstrip() + "\n", "imports pattern's GTK palette (libadwaita names)")


def hyprland(fallback_wall: str | None, wall_line_re: str | None):
    p = CFG / "hypr/hyprland.lua"
    if not p.exists():
        return
    t = p.read_text()
    if "pattern/current" in t:
        return
    if wall_line_re and fallback_wall:
        t = re.sub(wall_line_re,
                   'local wallpaper = HOME .. "/.config/pattern/current/wallpaper.png"  -- pattern keeps this link on the theme\'s picture\n'
                   'do local f = io.open(wallpaper) if f then f:close() else wallpaper = HOME .. "' + fallback_wall + '" end end',
                   t, count=1)
    t = t.rstrip() + """

------------------------------------------------------------------
-- PATTERN: colour schemes (SUPER+ALT+P). Its file sets borders, glow and the background colour
-- from the active theme; `pattern set` re-runs it live with `hyprctl eval`.
------------------------------------------------------------------
hl.window_rule({
    name   = "pattern-panel",
    match  = { class = "^(dev\\\\.tjabo\\\\.pattern)$" },
    float  = true,
    center = true,
    size   = { 1062, 720 },
    opacity = "1.0 override 1.0 override",
})
hl.bind("SUPER + ALT + P", hl.dsp.exec_cmd(os.getenv("HOME") .. "/.local/bin/pattern panel"))  -- colour schemes
pcall(dofile, os.getenv("HOME") .. "/.config/pattern/current/hyprland.lua")
"""
    save(p, t, "theme borders/glow via pattern, SUPER+ALT+P panel, panel floats")


def main():
    global DRY
    ap = argparse.ArgumentParser()
    ap.add_argument("--home", required=True)
    ap.add_argument("--eww", action="append", default=[])
    ap.add_argument("--wall-fallback")
    ap.add_argument("--wall-line", help="regex of the `local wallpaper = ...` line in hyprland.lua")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    DRY = a.dry_run
    theme = P.load_theme(a.home)
    P.CONF.mkdir(parents=True, exist_ok=True)

    css_file(CFG / "waybar/style.css", theme, "../pattern/current/colors.css")
    rasi_colors(CFG / "rofi/colors.rasi")
    rasi_others(CFG / "rofi", theme)
    for d in a.eww:
        d = Path(d).expanduser()
        for s in sorted(d.glob("*.scss")):
            rel = Path("../" * len(d.relative_to(CFG).parts)) / "pattern/current/colors"
            scss_file(s, theme, str(rel))
    hyprlock(theme)
    dunst(theme)
    alacritty()
    kitty()
    gtk(theme)
    hyprland(a.wall_fallback, a.wall_line)
    print(("DRY RUN\n" if DRY else "") + "\n".join(done) + (f"\nbackups: {BACK}" if done and not DRY else ""))
    print(json.dumps({"changed": len(done)}))


if __name__ == "__main__":
    main()
