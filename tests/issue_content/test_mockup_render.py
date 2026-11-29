import contextlib
import io
import pathlib
import tempfile
import unittest
from unittest import mock

import support

mr = support.load_script("shared/issue-content/scripts/mockup_render")

PAGE = """<!doctype html><html><head><style>
:root { --brand: #036; --gap: 8px; }
.a { color: var(--brand); margin: var(--gap); }
.b { color: var(--missing); }
.c { color: var(--other, red); }
.d { background: url("bg.png"); }
.e { background: url(gone.png); }
</style>
<link rel="stylesheet" href="https://cdn.example.com/x.css">
</head><body>
<section data-frame="default" style="height: 1500px">
<img src="logo.png"><img src="//cdn.example.com/y.png"><a href="#top">top</a>
<img src="data:image/png;base64,AAAA">
</section></body></html>
"""


class Checks(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = pathlib.Path(self.tmp.name)
        (self.dir / "bg.png").write_bytes(b"x")
        (self.dir / "logo.png").write_bytes(b"x")
        self.html = self.dir / "holds-mockup.html"
        self.html.write_text(PAGE)

    def test_problems(self):
        self.assertEqual(mr.problems(self.html), [
            "CSS custom property used but not defined: var(--missing)",
            "Missing local reference: gone.png",
            "External reference (the mockup must stand alone): https://cdn.example.com/x.css",
            "External reference (the mockup must stand alone): //cdn.example.com/y.png",
        ])

    def test_no_chrome_still_checks(self):
        out = io.StringIO()
        with mock.patch.object(mr, "find_chrome", return_value=None), contextlib.redirect_stdout(out):
            code = mr.main(["mockup_render", str(self.html)])
        self.assertEqual(code, 1)
        self.assertIn("Render skipped: no Chrome found", out.getvalue())
        self.assertIn("var(--missing)", out.getvalue())

    def test_png_size(self):
        png = self.dir / "x.png"
        png.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\rIHDR" + (1280).to_bytes(4, "big") + (900).to_bytes(4, "big"))
        self.assertEqual(mr.png_size(png), (1280, 900))
        self.assertIsNone(mr.png_size(self.dir / "bg.png"))

    def test_width_option_names_its_own_png(self):
        seen = []

        def fake_render(chrome, html_path, png_path, width):
            seen.append((png_path.name, width))
            return width, 900

        for args, expected in ((["x"], ("holds-mockup.png", 1280)),
                               (["x", "--width", "1330"], ("holds-mockup-1330.png", 1330)),
                               (["x", "--width", "1280"], ("holds-mockup.png", 1280))):
            argv = ["mockup_render", str(self.html)] + args[1:]
            out = io.StringIO()
            with mock.patch.object(mr, "find_chrome", return_value="chrome"), \
                    mock.patch.object(mr, "render", side_effect=fake_render), \
                    contextlib.redirect_stdout(out):
                mr.main(argv)
            self.assertEqual(seen[-1], expected)
            self.assertIn(f"{expected[0]} ({expected[1]}×900)", out.getvalue())

    def test_bad_width_is_a_usage_error(self):
        for args in (["--width"], ["--width", "wide"], ["--width", "0"], ["--wide", "1330"]):
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                code = mr.main(["mockup_render", str(self.html), *args])
            self.assertEqual(code, 2, args)
            self.assertIn("Usage", err.getvalue())


@unittest.skipUnless(mr.find_chrome(), "no Chrome on this machine")
class RenderSmoke(unittest.TestCase):
    def test_renders_full_height(self):
        with tempfile.TemporaryDirectory() as tmp:
            html = pathlib.Path(tmp) / "tall-mockup.html"
            html.write_text('<html><body style="margin:0"><section data-frame="a" '
                            'style="height:1800px;background:#fc0">tall</section></body></html>')
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = mr.main(["mockup_render", str(html)])
            self.assertEqual(code, 0, out.getvalue())
            width, height = mr.png_size(html.with_suffix(".png"))
            self.assertEqual(width, 1280)
            self.assertGreaterEqual(height, 1800)
            self.assertIn("(1280×", out.getvalue())
            self.assertEqual([p.name for p in pathlib.Path(tmp).iterdir() if p.name.startswith(".measure")], [])

    def test_renders_at_another_width(self):
        with tempfile.TemporaryDirectory() as tmp:
            html = pathlib.Path(tmp) / "wide-mockup.html"
            html.write_text('<html><body style="margin:0"><section data-frame="a">x</section></body></html>')
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = mr.main(["mockup_render", str(html), "--width", "1330"])
            self.assertEqual(code, 0, out.getvalue())
            self.assertEqual(mr.png_size(pathlib.Path(tmp) / "wide-mockup-1330.png")[0], 1330)
            self.assertFalse(html.with_suffix(".png").exists())


if __name__ == "__main__":
    unittest.main()
