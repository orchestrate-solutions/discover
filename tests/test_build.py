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
    def test_escape(self):
        self.assertIn("&lt;script&gt;",markdown("<script>"))
        with self.assertRaises(ValueError): inline("[unsafe](javascript:alert)")
    def test_metadata(self):
        a=parse(ROOT/"articles/how-we-choose-what-to-share.md")
        self.assertEqual(a["status"],"published")
        self.assertIsNone(a["experiment_id"])

if __name__=="__main__": unittest.main()
