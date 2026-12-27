"""Controlled native authoring for NEW python-pptx decks; not a second compiler.

Create directly in memory; record lightweight evidence as objects are placed.
No automatic rendering, acceptance, or mutation of existing decks.
"""
from presentation_defaults import ACTIVE
import copy
import hashlib
import io
import importlib.metadata
import sys
import json
import math
import tempfile
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches
from information_engine import box, render, verify, color
from layout_engine import rect, inside
from token_engine import contrast
from font_install import selected_preflight as preflight
from font_manager import resolve
from asset_engine import audit as asset_audit
from media_formats import inspect as inspect_media
from pptx_compiler import verify_readback, patch_svg, stable_generated_workbooks
from qa_engine import audit as qa_audit, run_fresh, digest
from production_path import validate as validate_path
from typography_engine import audit as type_audit
from editorial_engine import extract, lint, ROLES
from inspect_pptx import inspect
from lxml import etree


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def freeze_file(root, name):
    p = (root / name).resolve()
    require(p.is_relative_to(root) and p.is_file(), "missing or unsafe source path")
    return p


def pos(shape):
    return [shape.left / 914400, shape.top / 914400,
            shape.width / 914400, shape.height / 914400]


def shape_digest(shape):
    return hashlib.sha256(etree.tostring(shape._element, method="c14n")).hexdigest()


class DirectDeck:
    def __init__(self, root, *, authority, font, reason, selection_basis,
                 canvas=(13.333, 7.5), margin=.5, font_decision=None):
        require(authority in ("B", "C"), "new decks only: use preservation workflow for A or existing decks")
        require(selection_basis in ("feature_limit", "composition_freedom"), "existing compiler-first criteria apply")
        require(isinstance(reason, str) and reason.strip(), "state concrete compiler limitation")
        self.root = Path(root).resolve()
        require(self.root.is_dir(), "source root must exist")
        self.authority, self.font, self.reason, self.selection_basis = authority, font, reason, selection_basis
        self.canvas = rect([0, 0, *canvas])
        require(math.isfinite(margin) and margin >= 0, "invalid margin")
        self.safe = rect([margin, margin, canvas[0]-2*margin, canvas[1]-2*margin])
        self.preflight = preflight([font])
        self.font_decision = font_decision
        self.fonts = {}
        self._font(font)
        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = map(Inches, canvas)
        self.sources, self.pages, self.records, self.info, self.svg = {}, {}, [], {}, []
        self.signals, self.media_records, self.failed = [], [], False
        self.asset_registrations = []

    def _font(self, family):
        if family not in self.fonts:
            try: r = resolve(family, "")
            except Exception as e: r = {"status":"UNKNOWN","detail":str(e)}
            require((self.preflight['status'] == 'AVAILABLE' and r['status'] == 'AVAILABLE')
                    or (isinstance(self.font_decision, str) and self.font_decision.strip()),
                    "font preflight needs explicit user-approved decision; no automatic substitution")
            self.fonts[family] = r
        require(len(self.fonts) <= ACTIVE["maximum_family_count"], "family count exceeds the active preset")

    def source(self, id, filename, *, description):
        require(id and id not in self.sources and description.strip(), "unique source ID and description required")
        p = freeze_file(self.root, filename)
        self.sources[id] = {"file": str(p.relative_to(self.root)), "sha256": sha(p), "description": description}

    def _check_sources(self):
        for s in self.sources.values():
            require(sha(freeze_file(self.root, s["file"])) == s["sha256"], "source changed: "+s["file"])

    def page(self, id, *, background="FFFFFF"):
        require(isinstance(id, str) and id.strip() and id not in self.pages, "duplicate or invalid page ID")
        contrast(background, background)
        s = self.prs.slides.add_slide(self.prs.slide_layouts[6])
        s.background.fill.solid()
        s.background.fill.fore_color.rgb = color(background)
        self.pages[id] = {"slide": s, "objects": [], "background": background}
        return s

    def _prepare(self, page, id, q, source_ids, overlaps, bleed_reason):
        require(not self.failed, "discard session after failed native placement")
        self._check_sources()
        p = self.pages[page]
        require(id and all(o["id"] != id for o in p["objects"]), "duplicate object ID")
        require(isinstance(source_ids, (list, tuple)) and all(x in self.sources for x in source_ids), "unregistered source")
        q = rect(q)
        require(inside(q, self.canvas), "outside canvas")
        require(inside(q, self.safe) or (isinstance(bleed_reason, str) and bleed_reason.strip()), "outside safe area without rationale")
        overlaps = overlaps or {}
        require(set(overlaps) <= {o["id"] for o in p["objects"]} and
                all(isinstance(v,str) and v.strip() for v in overlaps.values()), "invalid overlap rationale")
        for o in p["objects"]:
            x,y,w,h = o["absolute_rect"]; X,Y,W,H = q
            if min(x+w,X+W)-max(x,X)>1e-7 and min(y+h,Y+H)-max(y,Y)>1e-7:
                require(o["id"] in overlaps, "undeclared object overlap: "+o["id"])
                self.signals.append({"page":page,"object":id,"overlap":o["id"],"reason":overlaps[o["id"]]})
        return p,q,{"id":id,"absolute_rect":q,"source_ids":list(source_ids),"overlaps":overlaps,"bleed_reason":bleed_reason}

    def _place(self, page, p, o, callback, kind):
        s = p["slide"]
        old = [(sh.shape_id, shape_digest(sh)) for sh in s.shapes]
        try:
            callback(s)
            current = list(s.shapes)
            require([(sh.shape_id, shape_digest(sh)) for sh in current[:len(old)]] == old,
                    "native callback modified preceding objects")
            new = current[len(old):]
            require(new, "no native objects created")
            for j, sh in enumerate(new):
                require(inside(pos(sh), [o["absolute_rect"][0]-.0001,o["absolute_rect"][1]-.0001,
                                        o["absolute_rect"][2]+.0002,o["absolute_rect"][3]+.0002]), "shape outside declared object bounds")
                sh.name = f'{page}/{o["id"]}/{j+1}'
            o["kind"] = kind
            p["objects"].append(o)
            self.records.append({"page_id":page,"object_id":o["id"],"shape_ids":[s.shape_id for s in new],
                                 "shape_digests":[shape_digest(s) for s in new],"kind":kind,"media":o.get("media")})
            return new
        except Exception:
            self.failed = True
            raise

    def text(self, page, id, q, text, *, pt=ACTIVE["body_pt"], font=None, style=None, source_ids=(), locked=False, role="body", overlaps=None):
        p,q,o = self._prepare(page,id,q,source_ids,overlaps,None)
        require(isinstance(text,str) and text.strip() and type(pt) in (float,int) and math.isfinite(pt) and pt>=ACTIVE["minimum_pt"], f"text and >={ACTIVE['minimum_pt']} pt required")
        require(type(locked) is bool and role in ROLES, "explicit lock and valid role required")
        f=font or self.font; self._font(f); style=copy.deepcopy(style or {})
        if contrast(style.get("text_color","171717"),p["background"])<4.5:
            self.signals.append({"page":page,"object":id,"review":"text contrast"})
        o.update(text=text,locked=locked,font_pt=pt,role=role)
        return self._place(page,p,o,lambda s:box(s,q,text,{"font":f,"font_pt":pt,"style":style}),"text")[0]

    def information(self, page, id, q, spec, *, overlaps=None):
        spec=copy.deepcopy(spec)
        source_id=spec["source_id"]
        p,q,o=self._prepare(page,id,q,[source_id],overlaps,None)
        source=json.loads(freeze_file(self.root,self.sources[source_id]["file"]).read_text())
        verify(spec,source)
        self._font(spec["font"])
        ref=f"{page}/{id}"; o["payload_ref"]=ref; self.info[ref]=spec
        def place(s):
            result=render(s,q,spec,source)
            self.signals.extend({"page":page,"object":id,"review":n} for n in result.get("review",[]))
        return self._place(page,p,o,place,spec["kind"])

    def image(self, page, id, q, asset, *, mode="contain", purpose, overlaps=None, bleed_reason=None, briefs=()):
        a=copy.deepcopy(asset)
        p,q,o=self._prepare(page,id,q,[],overlaps,bleed_reason)
        u={"page_id":page,"object_id":id,"asset_id":a["id"],"inches":q[2:],"mode":mode,"purpose":purpose}
        registration={"assets":[a],"placements":[u],"briefs":list(briefs),"review_ppi":150,"similarity_review_distance":.12}
        path=freeze_file(self.root,a["file"])
        self.source(f"asset:{page}/{id}",a["file"],description=a["source"])
        report=asset_audit(registration,self.root)
        require(report["status"] not in ("FAIL","UNKNOWN"),"asset audit blocked")
        preview,m,_=inspect_media(path,a.get("poster_frame"))
        require(m["format"] in ("PNG","JPEG","GIF","SVG"),"explicit compatible derivative required")
        if m["format"]=="JPEG":
            from PIL import Image
            with Image.open(path) as im: require(im.getexif().get(274,1)==1,"EXIF rotation requires explicit normalized derivative")
        raw=path.read_bytes()
        require(hashlib.sha256(raw).hexdigest()==a["sha256"],"asset changed")
        stream=io.BytesIO(raw)
        if m["format"]=="SVG":
            import cairosvg
            stream=io.BytesIO(cairosvg.svg2png(bytestring=raw,output_width=preview.width,output_height=preview.height,unsafe=False))
        placement=report["placements"][0]; aw,ah=placement["actual_inches"]
        x,y,w,h=q; l,t,r,b=placement["crop"]
        def place(s):
            sh=s.shapes.add_picture(stream,*map(Inches,[x+(w-aw)/2,y+(h-ah)/2,aw,ah]))
            sh.crop_left=l;sh.crop_top=t;sh.crop_right=1-r;sh.crop_bottom=1-b
            sh._element.nvPicPr.cNvPr.set("descr",purpose)
        o["media"]={"crop":[l,t,r,b],"sha256":a["sha256"],"format":m["format"]}
        o["source_ids"]=[f"asset:{page}/{id}"]
        sh=self._place(page,p,o,place,"image")[0]
        if m["format"]=="SVG": self.svg.append((list(self.pages).index(page)+1,sh.shape_id,raw))
        self.media_records.append(report)
        self.asset_registrations.append(registration)
        return sh

    def native(self, page, id, q, callback, *, reason, source_ids=(), overlaps=None, bleed_reason=None):
        """Create custom objects natively inside q. Semantic readback remains NOT RUN."""
        require(isinstance(reason,str) and reason.strip(),"native exception rationale required")
        p,q,o=self._prepare(page,id,q,source_ids,overlaps,bleed_reason)
        o["reason"]=reason
        self.signals.append({"page":page,"object":id,"status":"NOT RUN","check":"custom semantic readback","reason":reason})
        return self._place(page,p,o,callback,"custom")

    def save(self, outdir, *, fresh_render=False):
        require(not self.failed and self.pages,"empty or failed session")
        self._check_sources()
        aggregate=None
        if self.asset_registrations:
            assets,briefs,placements={}, {}, []
            for reg in self.asset_registrations:
                a=reg["assets"][0]; key=a["id"]
                require(key not in assets or assets[key]==a,"conflicting asset ID across pages")
                assets[key]=a
                for b in reg["briefs"]:
                    require(b["id"] not in briefs or briefs[b["id"]]==b,"conflicting asset brief ID")
                    briefs[b["id"]]=b
                placements.extend(reg["placements"])
            aggregate=asset_audit({"assets":list(assets.values()),"briefs":list(briefs.values()),
                "placements":placements,"review_ppi":150,"similarity_review_distance":.12},self.root)
            require(aggregate["status"] not in ("FAIL","UNKNOWN"),"aggregate asset audit blocked")
        plans=[{"page_id":pid,"objects":p["objects"]} for pid,p in self.pages.items()]
        require(len(self.prs.slides)==len(plans),"unregistered slides")
        for i,(pid,p) in enumerate(self.pages.items()):
            rec=[r for r in self.records if r["page_id"]==pid]
            actual=list(self.prs.slides[i].shapes)
            require([s.shape_id for s in actual]==[v for r in rec for v in r["shape_ids"]],"unregistered/missing/reordered native objects")
            require([shape_digest(s) for s in actual]==[v for r in rec for v in r["shape_digests"]],"native object changed after registration; regenerate or register final customization")
        outdir=Path(outdir)
        require(not outdir.exists(),"refuse overwrite output directory")
        outdir.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=outdir.parent) as td:
            temp=Path(td)/"deck.pptx"; raw=io.BytesIO();self.prs.save(raw)
            temp.write_bytes(stable_generated_workbooks(patch_svg(raw.getvalue(),self.svg)))
            reopened=Presentation(temp)
            checked=[{"page_id":p["page_id"],"objects":[o for o in p["objects"] if o["kind"]!="custom"]} for p in plans]
            readback=verify_readback(reopened,checked,self.records,self.info,{})
            inv=inspect(temp)
            require(not any(s["missing_dependencies"] for s in inv["slides"]),"missing artifact dependencies")
            typ=type_audit(temp)
            require(not any(f["level"]=="FAIL" for f in typ["findings"]),"output typography failed")
            view=extract(temp,self.authority)
            # Only helper-created text is bound here; other roles/protection need reviewed mapping.
            for plan in plans:
                for ob in plan["objects"]:
                    if ob["kind"]=="text":
                        r=next(x for x in self.records if x["page_id"]==plan["page_id"] and x["object_id"]==ob["id"])
                        b=next(b for b in view["blocks"] if b["page_id"]==f'p{list(self.pages).index(plan["page_id"])+1}' and b["object_id"]==str(r["shape_ids"][0]))
                        b["locked"]=ob["locked"];b["source_ids"]=ob["source_ids"];b["role"]=ob["role"]
            self._check_sources()
            outdir.mkdir(exist_ok=False)
            deck=outdir/"deck.pptx"
            with deck.open("xb") as f:f.write(temp.read_bytes())
        def write(n,v):
            with (outdir/n).open("x",encoding="utf-8") as f:json.dump(v,f,ensure_ascii=False,indent=2)
        report={"status":"REVIEW_REQUIRED","path":"direct","artifact_sha256":sha(deck),"authority":self.authority,
                "reason":self.reason,"selection_basis":self.selection_basis,"sources":self.sources,
                "font_preflight":self.preflight,"font_decision":self.font_decision,"resolved_fonts":self.fonts,
                "plans":plans,"records":self.records,"readback":readback,"media":self.media_records,"aggregate_asset_audit":aggregate,
                "signals":self.signals,"limitations":["Source hashes are not source truth; reviewed claim mapping required.",
                    "Custom native objects have no shared semantic readback.", "Existing-deck protection not implemented by this new-deck helper.",
                    "Source rights, protection of all supplied claims, font rendering and G1–G4 still require review.",
                    "Compiler-specific checks do not run on this path."]}
        write("direct-report.json",report);write("editorial-view.json",view)
        if view["blocks"]:write("editorial-lint.json",lint(view))
        render_error=None
        try: binding,pdf=run_fresh(deck,outdir/"renders") if fresh_render else (None,None)
        except Exception as e:
            binding,pdf=None,None
            render_error=str(e)
        qa=qa_audit(deck,outdir/"renders" if binding else None,pdf=pdf,render_binding=binding)
        if render_error:qa["direct_render_error"]=render_error
        write("qa.json",qa)
        def pending(reason):return {"status":"NOT RUN","reason":reason}
        checks={"sources":pending("File hashes and supported data checked; independent claims and rights review required."),
                "fonts":pending("Preflight and local declarations recorded; actual final font verification required."),
                "content_protection":pending("New deck only; supported text readback performed; source/authorization review pending."),
                "render":({"status":"PASS","evidence":"qa.json render_check and artifact binding"} if qa.get("render_check")=="PASS"
                          else pending("Render and/or font evidence not fully verified; inspect qa.json.")),
                "g1":pending("source-aware review"),"g2":pending("editorial review"),
                "g3":pending("visual review"),"g4":({"status":"FAIL","evidence":"qa.json structural findings"} if qa["status"]=="FAIL" else pending("artifact review"))}
        record={"path":"direct","reason":self.reason,"selection_basis":[self.selection_basis],
                "compiler_unsupported":[self.reason],
                "tools":[{"name":"python","version":sys.version.split()[0],"purpose":"native authoring and evidence"},
                         {"name":"python-pptx","version":importlib.metadata.version("python-pptx"),"purpose":"native editable objects"}],
                "checks":checks,"artifact_sha256":sha(deck),"qa_report_sha256":digest(qa)}
        require(validate_path(record)["status"]=="RECORD_COMPLETE","invalid production path record")
        write("production-path.json",record)
        return {"status":"FAIL" if qa["status"]=="FAIL" else "REVIEW_REQUIRED","artifact":str(deck),"report":report,"qa":qa}
