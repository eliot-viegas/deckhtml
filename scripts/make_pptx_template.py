"""Build skill-src/pptx.parts.json: the static parts of a minimal 16:9 PowerPoint file (blank layout, notes master),
extracted from python-pptx's default template. Dev-only (needs python-pptx); the Studio fills slides, images and notes.
Run: python scripts/make_pptx_template.py
"""
import io
import json
import re
import zipfile
from pathlib import Path

from pptx import Presentation
from pptx.util import Emu

ROOT = Path(__file__).resolve().parent.parent
p = Presentation()
p.slide_width, p.slide_height = Emu(12192000), Emu(6858000)
s = p.slides.add_slide(p.slide_layouts[6])
s.notes_slide.notes_text_frame.text = "x"
buf = io.BytesIO()
p.save(buf)
z = zipfile.ZipFile(buf)
r = lambda n: z.read(n).decode("utf-8")
parts = {}
# slide master reduced to the blank layout only (renamed slideLayout1)
master = r("ppt/slideMasters/slideMaster1.xml")
master = re.sub(r"<p:sldLayoutIdLst>.*?</p:sldLayoutIdLst>", '<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst>', master)
parts["ppt/slideMasters/slideMaster1.xml"] = master
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
HEAD = "<?xml version='1.0' encoding='UTF-8' standalone='yes'?>\n"
rels = lambda items: HEAD + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + "".join(
    f'<Relationship Id="{i}" Type="{REL}/{t}" Target="{g}"/>' for i, t, g in items) + "</Relationships>"
parts["ppt/slideMasters/_rels/slideMaster1.xml.rels"] = rels([("rId1", "slideLayout", "../slideLayouts/slideLayout1.xml"), ("rId2", "theme", "../theme/theme1.xml")])
parts["ppt/slideLayouts/slideLayout1.xml"] = r("ppt/slideLayouts/slideLayout7.xml")
parts["ppt/slideLayouts/_rels/slideLayout1.xml.rels"] = rels([("rId1", "slideMaster", "../slideMasters/slideMaster1.xml")])
for n in ["ppt/presProps.xml", "ppt/viewProps.xml", "ppt/theme/theme1.xml", "ppt/theme/theme2.xml", "ppt/tableStyles.xml",
          "ppt/notesMasters/notesMaster1.xml", "ppt/notesMasters/_rels/notesMaster1.xml.rels"]:
    parts[n] = r(n)
pres = r("ppt/presentation.xml")
pres = re.sub(r"<p:sldIdLst>.*?</p:sldIdLst>", "<p:notesMasterIdLst><p:notesMasterId r:id=\"rIdNM\"/></p:notesMasterIdLst><p:sldIdLst>%%SLDIDS%%</p:sldIdLst>", pres)
pres = pres.replace(' type="screen4x3"', "")
parts["ppt/presentation.xml"] = pres
note = r("ppt/notesSlides/notesSlide1.xml")
note = re.sub(r"<a:p><a:r><a:t>x</a:t></a:r></a:p>", "%%PARAS%%", note)
assert "%%PARAS%%" in note
tpl = {
    "parts": parts,
    "slide": HEAD + '<p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/><p:pic><p:nvPicPr><p:cNvPr id="2" name="%%NAME%%" descr="%%DESCR%%"/><p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr/></p:nvPicPr><p:blipFill><a:blip r:embed="rId2"/><a:stretch><a:fillRect/></a:stretch></p:blipFill><p:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="12192000" cy="6858000"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic></p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>',
    "notes": note,
    "head": HEAD,
    "rel": REL,
}
(ROOT / "skill-src" / "pptx.parts.json").write_text(json.dumps(tpl, ensure_ascii=False), encoding="utf-8")
print("OK", sum(len(v) for v in parts.values()) // 1024, "KB static parts")
