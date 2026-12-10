import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from build import build, inline, markdown, parse, ROOT

class PublicationTests(unittest.TestCase):
    def test_build(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"site"
            build(out,"https://example.org/discover")
            self.assertIn("https://example.org/discover/articles/how-we-choose-what-to-share/",(out/"index.html").read_text())
            self.assertTrue((out/"articles/how-we-choose-what-to-share/index.html").exists())
            self.assertIn("https://example.org/discover/sitemap.xml",(out/"robots.txt").read_text())
            self.assertEqual(len(ET.parse(out/"sitemap.xml").getroot()),2)
            self.assertEqual(len(ET.parse(out/"feed.xml").findall("./channel/item")),1)
    def test_system_appearance(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"site"
            build(out,"https://example.org")
            css=(out/"assets/style.css").read_text()
            self.assertIn("color-scheme:light dark",css)
            self.assertIn("prefers-color-scheme: dark",css)
            for path in ("index.html","articles/how-we-choose-what-to-share/index.html"):
                page=(out/path).read_text()
                self.assertIn('name="color-scheme" content="light dark"',page)
                self.assertIn('media="(prefers-color-scheme: dark)"',page)
                self.assertIn('id="appearance"',page)
                self.assertIn('class="theme-sun"',page)
                self.assertIn('class="theme-moon"',page)
                self.assertNotIn('<select id="appearance"',page)
                self.assertIn("orchestrate-appearance",page)
            self.assertIn('data-theme="dark"',css)
    def test_responsive_layout(self):
        css=(ROOT/"assets/style.css").read_text()
        self.assertIn("@media (max-width:640px)",css)
        self.assertIn("flex-wrap:nowrap",css)
        self.assertIn("width:44px;height:44px",css)
        self.assertIn("overflow-wrap:break-word",css)

    def test_compact_header_and_footer_attribution(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"site"
            build(out,"https://example.org")
            for path in ("index.html","articles/how-we-choose-what-to-share/index.html"):
                page=(out/path).read_text()
                self.assertNotIn('<nav aria-label="Main navigation">',page)
                self.assertIn('<span>A publication by <a class="publisher-link" href="https://orchestrate.solutions/">Orchestrate</a></span>',page)
                self.assertIn('class="footer-brand" href="https://example.org/">Discover.</a>',page)
                self.assertIn('class="rss-link" href="https://example.org/feed.xml" aria-label="RSS feed"',page)
                self.assertIn('class="footer-copyright">© 2026 Orchestrate LLC</small>',page)
                self.assertEqual(page.count('href="https://orchestrate.solutions/"'),1)

    def test_public_brand_and_link_style(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"site"
            build(out,"https://discover.example.org")
            for name in ("index.html","articles/how-we-choose-what-to-share/index.html"):
                text=(out/name).read_text()
                self.assertNotIn("Orchestrate Solutions",text)
                self.assertIn("A publication by ",text)
            css=(out/"assets/style.css").read_text()
            self.assertIn("header nav a{color:var(--muted);text-decoration:none",css)
            self.assertIn(".entry h2 a{text-decoration:none}",css)
            self.assertIn(".article p a,.article li a{color:var(--accent);text-decoration:underline",css)

    def test_escape(self):
        self.assertIn("&lt;script&gt;",markdown("<script>"))
        with self.assertRaises(ValueError): inline("[unsafe](javascript:alert)")
    def test_metadata(self):
        a=parse(ROOT/"articles/how-we-choose-what-to-share.md")
        self.assertEqual(a["status"],"published")
        self.assertIsNone(a["experiment_id"])

if __name__=="__main__": unittest.main()
