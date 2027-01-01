"""What Chrome on Android needs for "Install app" (infrastructure WEBAPP_PROJECT_STANDARD.md §17b, owner 2027-01-01).

The same file in every Python app; only FOLDER and PAGES differ. New icons: infrastructure scripts/app-icons.py.
"""
import hashlib
import json
import re
import struct
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FOLDER = ROOT / "install"  # manifest.json and the icons
PAGES = sorted((ROOT / "templates").glob("*.html"))  # every file that holds the head of a page


class InstallApp(unittest.TestCase):
    APP = json.loads((FOLDER / "manifest.json").read_text(encoding="utf-8"))

    def test_chrome_offers_to_install_it(self):
        self.assertTrue(self.APP["name"])
        self.assertTrue(0 < len(self.APP["short_name"]) <= 12, "Android cuts a longer name under the icon")
        self.assertEqual(self.APP["display"], "standalone")
        self.assertNotIn("prefer_related_applications", self.APP)
        plain = [(i["sizes"], i["type"]) for i in self.APP["icons"] if "purpose" not in i]
        self.assertEqual(plain, [("192x192", "image/png"), ("512x512", "image/png")], "an SVG alone is not enough")
        self.assertEqual([i.get("purpose") for i in self.APP["icons"]].count("maskable"), 1)

    def test_it_stays_in_its_own_path(self):
        # many apps share one host name: a scope of "/" would take the pages of the others too
        self.assertEqual((self.APP["start_url"], self.APP["scope"]), ("./", "./"))
        for icon in self.APP["icons"]:
            self.assertRegex(icon["src"], r"^[a-z0-9-]+\.png\?v=[0-9a-f]{8}$")

    def test_every_page_links_it_with_the_login_cookie(self):
        # without use-credentials the browser gets the login page in place of the file, and offers only a bookmark
        self.assertTrue(PAGES)
        link = re.compile(r'<link rel="manifest" href="[^"]*manifest\.json" crossorigin="use-credentials"( /)?>')
        for page in PAGES:
            self.assertRegex(page.read_text(encoding="utf-8"), link, page.name)

    def test_the_thin_line_with_icon_and_version(self):
        # an installed app has no browser title and no reload button (§17c, owner 2027-01-01)
        for page in PAGES:
            text = page.read_text(encoding="utf-8")
            self.assertIn('<div class="app-line"><svg class="g-app-icon"', text, page.name)
            self.assertRegex(text, r'<script src="[^"]*fresh\.js', "a new version loads by itself")

    def test_the_status_bar_has_the_colour_of_the_page(self):
        for page in PAGES:
            for colour in re.findall(r'<meta name="theme-color" content="(#[0-9a-fA-F]{6})"', page.read_text(encoding="utf-8")):
                self.assertEqual(self.APP["theme_color"], colour, page.name)

    def test_the_icons_have_the_size_they_say(self):
        for icon in self.APP["icons"]:
            name, _, mark = icon["src"].partition("?v=")
            data = (FOLDER / name).read_bytes()
            self.assertEqual(mark, hashlib.sha256(data).hexdigest()[:8], "Chrome sees a new icon only by its name")
            head = data[:26]
            self.assertEqual(head[:8], b"\x89PNG\r\n\x1a\n", icon["src"])
            width, height, _, colours = struct.unpack(">IIBB", head[16:26])
            self.assertEqual(f"{width}x{height}", icon["sizes"], icon["src"])
            if icon.get("purpose") == "maskable":  # Android cuts the form itself: clear corners would be white
                self.assertEqual(colours, 2, "RGB, no alpha")


if __name__ == "__main__":
    unittest.main()
