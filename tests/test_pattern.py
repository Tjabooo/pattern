"""python3 -m unittest discover tests"""
import importlib.machinery
import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_l = importlib.machinery.SourceFileLoader("pattern_core", str(ROOT / "pattern"))
_s = importlib.util.spec_from_loader("pattern_core", _l)
P = importlib.util.module_from_spec(_s)
_l.exec_module(P)


class Themes(unittest.TestCase):
    def test_all_load_and_render(self):
        themes = P.all_themes()
        self.assertGreaterEqual(len(themes), 17)
        for t in themes:
            self.assertEqual(len(t.term), 16)
            for name, fn in P.BUILTIN.items():
                self.assertTrue(fn(t), f"{t.id} {name}")

    def test_readable(self):
        for t in P.all_themes():
            self.assertGreater(P.contrast(t.c["fg"], t.c["bg"]), 7, t.id)
            self.assertGreater(P.contrast(t.c["accent"], t.c["bg"]), 3, t.id)


class Templates(unittest.TestCase):
    def setUp(self):
        self.ember = P.load_theme("ember")
        self.abyss = P.load_theme("abyss")

    def test_formats(self):
        r = P.render("{{accent}} {{accent.hex}} {{accent.rgb}} {{accent.hypr:80}} {{accent.upper}}", self.ember)
        self.assertEqual(r, "#ff8c1a ff8c1a 255, 140, 26 rgba(ff8c1a80) FF8C1A")

    def test_mix_and_unknown(self):
        self.assertEqual(P.render("{{mix(bg,white,0.5)}}", self.ember), P.mix("#120d0a", "#ffffff", 0.5))
        self.assertEqual(P.render("{{ .Path }} {{ end }}", self.ember), "{{ .Path }} {{ end }}")

    def test_adopt_round_trip(self):
        src = "a = #ff8c1a\nb = rgba(ff8c1aff)\nc = rgba(255, 140, 26, 0.5)\ngpu_color=FF8C1A,E5484D\n"
        tmpl, n, missed = P.templatize(src, self.ember)
        self.assertEqual(n, 5)
        self.assertEqual(P.render(tmpl, self.ember), src)
        self.assertIn(self.abyss.c["accent"], P.render(tmpl, self.abyss))

    def test_ansi(self):
        src = '"keys": "38;2;255;140;26", x\x1b[48;2;18;13;10m'
        tmpl, n, _ = P.templatize(src, self.ember)
        self.assertEqual(n, 2)
        self.assertIn("{{accent.ansi}}", tmpl)
        self.assertEqual(P.render(tmpl, self.ember), src)

    def test_inline_css(self):
        out, n, _ = P.inline_vars("a { color: #ff8c1a; background: rgba(18, 13, 10, 0.5); }", self.ember, "css")
        self.assertEqual(out, "a { color: @accent; background: alpha(@bg, 0.5); }")
        out, n, _ = P.inline_vars("a { color: #ff8c1a; }", self.ember, "scss")
        self.assertEqual(out, "a { color: $accent; }")


_vl = importlib.machinery.SourceFileLoader("pattern_vivaldi", str(ROOT / "pattern-vivaldi"))
_vs = importlib.util.spec_from_loader("pattern_vivaldi", _vl)
V = importlib.util.module_from_spec(_vs)
_vl.exec_module(V)


class Vivaldi(unittest.TestCase):
    def test_theme_and_css(self):
        s = {"font": "JetBrainsMono Nerd Font", "radius": 0, "flags": []}
        for t in P.all_themes():
            p = __import__("json").loads(P.out_json(t))
            th = V.theme_json(p, s)
            self.assertEqual(th["id"], V.THEME_ID)
            self.assertEqual(th["colorHighlightBg"], t.c["accent"])
            css = V.theme_css(p, s)
            self.assertEqual(css.count("{"), css.count("}"), t.id)
            self.assertIn(t.c["accent"], css)
            self.assertIn('"JetBrainsMono Nerd Font"', css)
        self.assertNotIn("font-family", V.theme_css(p, {"font": "", "radius": 6, "flags": []}).split("*/", 1)[1]
                         .replace("--sansSerifFont", ""))


    def test_prefs_seed(self):
        import json, tempfile
        with tempfile.TemporaryDirectory() as d:
            V.VIV = Path(d)
            (Path(d) / "Default").mkdir()
            (Path(d) / "Default" / "Preferences").write_text('{"vivaldi": {"tabs": {"x": 1}}}')
            p = json.loads(P.out_json(P.all_themes()[0]))
            s = {"font": "", "radius": 0, "flags": [], "live": False,
                 "prefs": {"vivaldi.tabs.activation.on_close": 2, "vivaldi.tabs.cycle_by_recent_order": False}}
            self.assertEqual(V.seed_profiles(p, s), 1)
            out = json.loads((Path(d) / "Default" / "Preferences").read_text())["vivaldi"]
            self.assertEqual(out["tabs"], {"x": 1, "activation": {"on_close": 2}, "cycle_by_recent_order": False})
            self.assertEqual(out["themes"]["current"], V.THEME_ID)

    def test_root_shortcuts(self):
        import sqlite3, tempfile
        with tempfile.TemporaryDirectory() as d:
            V.VIV = Path(d)
            prof = Path(d) / "Default"
            prof.mkdir()
            (prof / "Preferences").write_text("{}")
            con = sqlite3.connect(prof / "Shortcuts")
            con.execute("CREATE TABLE omni_box_shortcuts(id VARCHAR PRIMARY KEY,text VARCHAR,fill_into_edit VARCHAR,"
                        "url VARCHAR,document_type INTEGER,contents VARCHAR,contents_class VARCHAR,description VARCHAR,"
                        "description_class VARCHAR,transition INTEGER,type INTEGER,keyword VARCHAR,"
                        "last_access_time INTEGER,number_of_hits INTEGER)")
            rows = [("a", "youtube", "https://www.youtube.com/signin?next=%2F", 5, 1),
                    ("b", "youtube", "https://www.youtube.com/?authuser=1", 9, 2),
                    ("c", "github.com/ivall", "https://github.com/ivall/xcl", 1, 1),
                    ("d", "github", "https://github.com/", 1, 3),
                    ("e", "gith", "https://github.com/login", 7, 1),
                    ("f", "cats", "https://www.google.com/search?q=cats", 1, 1)]
            con.executemany("INSERT INTO omni_box_shortcuts(id,text,fill_into_edit,url,last_access_time,number_of_hits)"
                            " VALUES (?,?,?,?,?,?)", [(i, t, u, u, a, h) for i, t, u, a, h in rows])
            con.commit()
            self.assertEqual(V.root_shortcuts(), 3)
            got = {r[0]: r[1:] for r in con.execute("SELECT id, url, number_of_hits, last_access_time FROM omni_box_shortcuts")}
            self.assertEqual(got["a"], ("https://www.youtube.com/", 3, 9))  # the two youtube rows fold into one
            self.assertNotIn("b", got)
            self.assertEqual(got["c"][0], "https://github.com/ivall/xcl")   # typed a path: left alone
            self.assertEqual(got["e"][0], "https://github.com/")
            self.assertEqual(got["f"][0], "https://www.google.com/search?q=cats")
            self.assertEqual(V.root_shortcuts(), 0)

    def test_unstick_fullscreen(self):
        import tempfile
        on = (b'"fullScreen":true,"visibleUI":{"bookmarksBar":false,"addressBar":false,"mailBar":false,'
              b'"panelToggle":false,"tabs":false,"statusBar":"overlay"}')
        off = (b'"fullScreen":false,"visibleUI":{"bookmarksBar":false,"addressBar":true,"mailBar":true,'
               b'"panelToggle":false,"tabs":true,"statusBar":"on"}')
        with tempfile.TemporaryDirectory() as d:
            V.VIV = Path(d)
            prof = Path(d) / "Default"
            (prof / "Sessions").mkdir(parents=True)
            (prof / "Preferences").write_text("{}")
            a = b"SNSS\x03\x00{" + on + b"}\x00\x01{" + off + b"}\x00\x02{" + on + b"}"
            (prof / "Sessions" / "Session_1").write_bytes(a)
            (prof / "Sessions" / "Session_2").write_bytes(b"SNSS{" + on + b"}")
            self.assertEqual(V.unstick_fullscreen(), 3)
            got = (prof / "Sessions" / "Session_1").read_bytes()
            self.assertEqual(len(got), len(a))                      # same length: the binary framing stays valid
            self.assertNotIn(b'"fullScreen":true', got)
            self.assertIn(b'"bookmarksBar":false,"addressBar":true', got)  # took the window's own normal layout
            j = __import__("json").loads(got[got.index(b"\x02{") + 1:].decode())
            self.assertTrue(j["visibleUI"]["addressBar"])
            got2 = (prof / "Sessions" / "Session_2").read_bytes()
            self.assertIn(b'"bookmarksBar":true,"addressBar":true', got2)  # no normal record: the default
            self.assertEqual(V.unstick_fullscreen(), 0)


if __name__ == "__main__":
    unittest.main()
