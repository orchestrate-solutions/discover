"""Deterministic, dependency-free static publication build. JSON front matter is a YAML subset."""
import argparse
import datetime as dt
import html
import json
from pathlib import Path
import re
import shutil
from string import Template
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
ESC = html.escape
SITE = json.loads((ROOT / "publication.json").read_text())
PAGE = Template((ROOT / "templates/page.html").read_text())
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")

def parse(path):
    raw = path.read_text(encoding="utf-8")
    if not raw.startswith("---\n"):
        raise ValueError(f"{path}: missing front matter")
    _, meta, body = raw.split("---\n", 2)
    a = json.loads(meta)
    for key in ("title","description","slug","published","category","status"):
        if not isinstance(a.get(key), str) or not a[key].strip():
            raise ValueError(f"{path}: invalid {key}")
    if not SLUG.fullmatch(a["slug"]):
        raise ValueError("Invalid slug")
    dt.date.fromisoformat(a["published"])
    if a["status"] not in ("draft","published"):
        raise ValueError("Invalid publication status")
    a["body"] = body.strip()
    return a

def inline(s):
    parts=[]; end=0
    for m in re.finditer(r"\[([^\]\n]+)\]\(([^)\s]+)\)",s):
        parts.append(ESC(s[end:m.start()]))
        label,url=m.groups()
        if urlsplit(url).scheme not in ("http","https") or not urlsplit(url).netloc:
            raise ValueError("Article links must use absolute HTTP(S) URLs")
        parts.append(f'<a href="{ESC(url,quote=True)}">{ESC(label)}</a>')
        end=m.end()
    parts.append(ESC(s[end:]))
    return "".join(parts)

def markdown(s):
    """MVP Markdown subset: paragraphs, H2/H3, unordered lists, safe links."""
    blocks=[]
    for block in re.split(r"\n\s*\n",s.strip()):
        lines=block.splitlines()
        if len(lines)==1 and lines[0].startswith(("## ","### ")):
            level=3 if lines[0].startswith("### ") else 2
            blocks.append(f"<h{level}>{inline(lines[0][level+1:])}</h{level}>")
        elif all(line.startswith("- ") for line in lines):
            blocks.append("<ul>"+"".join("<li>"+inline(line[2:])+"</li>" for line in lines)+"</ul>")
        else:
            blocks.append("<p>"+inline(" ".join(lines))+"</p>")
    return "\n".join(blocks)

def page(base,title,description,canonical,body,schema,kind="website"):
    return PAGE.substitute(base=ESC(base,quote=True),title=ESC(title,quote=True),
        description=ESC(description,quote=True),canonical=ESC(canonical,quote=True),
        body=body,og_type=kind,schema=json.dumps(schema,ensure_ascii=False).replace("<","\\u003c"))

def write_xml(path,root):
    ET.ElementTree(root).write(path,encoding="utf-8",xml_declaration=True)

def build(output, base):
    base=base.rstrip("/")
    parsed=urlsplit(base)
    if parsed.scheme not in ("https","http") or not parsed.netloc or parsed.query or parsed.fragment:
        raise ValueError("Invalid base URL")
    articles=[parse(p) for p in sorted((ROOT/"articles").glob("*.md"))]
    if len({a["slug"] for a in articles})!=len(articles):
        raise ValueError("Duplicate article slug")
    articles=sorted((a for a in articles if a["status"]=="published"),key=lambda a:(a["published"],a["slug"]),reverse=True)
    if output.exists():
        if output.resolve() != (ROOT/"dist").resolve():
            raise ValueError("Refusing to overwrite non-default output directory")
        shutil.rmtree(output)
    output.mkdir(parents=True)
    shutil.copytree(ROOT/"assets",output/"assets")
    (output/".nojekyll").touch()
    items=[]
    sitemap=ET.Element("urlset",xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    rss=ET.Element("rss",version="2.0"); channel=ET.SubElement(rss,"channel")
    for key,val in [("title",SITE["name"]),("link",base+"/"),("description",SITE["description"])]:
        ET.SubElement(channel,key).text=val
    ET.SubElement(ET.SubElement(sitemap,"url"),"loc").text=base+"/"
    for a in articles:
        url=base+"/articles/"+a["slug"]+"/"
        items.append(f'<article class="entry"><span class="eyebrow">{ESC(a["category"])}</span><h2><a href="{ESC(url)}">{ESC(a["title"])}</a></h2><p>{ESC(a["description"])}</p><time datetime="{a["published"]}">{a["published"]}</time></article>')
        body=f'<article class="article"><a class="back" href="{ESC(base)}/">← All discoveries</a><p class="eyebrow">{ESC(a["category"])}</p><h1>{ESC(a["title"])}</h1><p class="intro">{ESC(a["description"])}</p><time datetime="{a["published"]}">{a["published"]}</time>{markdown(a["body"])}</article>'
        schema={"@context":"https://schema.org","@type":"Article","headline":a["title"],"description":a["description"],"datePublished":a["published"],"mainEntityOfPage":url,"author":{"@type":"Organization","name":SITE["publisher"]},"publisher":{"@type":"Organization","name":SITE["publisher"]}}
        dest=output/"articles"/a["slug"]; dest.mkdir(parents=True)
        (dest/"index.html").write_text(page(base,a["title"]+" | Discover",a["description"],url,body,schema,"article"),encoding="utf-8")
        node=ET.SubElement(sitemap,"url"); ET.SubElement(node,"loc").text=url; ET.SubElement(node,"lastmod").text=a["published"]
        item=ET.SubElement(channel,"item")
        for key,val in [("title",a["title"]),("link",url),("guid",url),("description",a["description"])]:
            ET.SubElement(item,key).text=val
    home='<section class="hero"><p class="eyebrow">A publication by Orchestrate Solutions</p><h1>Useful things.<br>Worth discovering.</h1><p class="intro">'+ESC(SITE["description"])+'</p></section><section class="entries" aria-label="Latest articles"><h2>Latest discoveries</h2>'+''.join(items)+'</section>'
    schema={"@context":"https://schema.org","@type":"WebSite","name":SITE["name"],"url":base+"/","description":SITE["description"],"publisher":{"@type":"Organization","name":SITE["publisher"]}}
    (output/"index.html").write_text(page(base,"Discover | Orchestrate Solutions",SITE["description"],base+"/",home,schema),encoding="utf-8")
    write_xml(output/"sitemap.xml",sitemap);write_xml(output/"feed.xml",rss)
    (output/"robots.txt").write_text("User-agent: *\nAllow: /\nSitemap: "+base+"/sitemap.xml\n")
    print(f"Built {len(articles)} published articles at {base}")

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--base-url",required=True);p.add_argument("--output",type=Path,default=ROOT/"dist");a=p.parse_args();build(a.output,a.base_url)
