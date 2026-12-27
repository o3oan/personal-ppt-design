#!/usr/bin/env python3
"""Read-only, partial OOXML inventory; not a visual or compliance validator."""
import argparse, collections, hashlib, json, posixpath, zipfile
import xml.etree.ElementTree as ET
A="http://schemas.openxmlformats.org/drawingml/2006/main"
P="http://schemas.openxmlformats.org/presentationml/2006/main"
R="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PR="http://schemas.openxmlformats.org/package/2006/relationships"
def tag(ns,n): return "{"+ns+"}"+n
def digest(b): return hashlib.sha256(b).hexdigest()
def inspect(path):
    with zipfile.ZipFile(path) as z:
        names=set(z.namelist())
        if len(names)!=len(z.namelist()): raise ValueError("duplicate ZIP names")
        bad=z.testzip()
        if bad: raise ValueError("corrupt member: "+bad)
        def root(n): return ET.fromstring(z.read(n))
        def rels(n):
            folder,leaf=posixpath.split(n); rp=posixpath.join(folder,"_rels",leaf+".rels")
            if rp not in names: return {}
            out={}
            for e in root(rp):
                t=e.attrib["Target"]; external=e.get("TargetMode")=="External"
                out[e.attrib["Id"]]=(t if external else posixpath.normpath(t.lstrip("/") if t.startswith("/") else posixpath.join(folder,t)),external)
            return out
        def closure(n):
            seen={}; todo=[n]; missing=[]
            while todo:
                k=todo.pop()
                if k in seen: continue
                if k not in names: missing.append(k); continue
                seen[k]=digest(z.read(k)); folder,leaf=posixpath.split(k); rp=posixpath.join(folder,"_rels",leaf+".rels")
                if rp in names: seen[rp]=digest(z.read(rp))
                todo.extend(t for t,ext in rels(k).values() if not ext)
            return seen,sorted(set(missing))
        pres="ppt/presentation.xml"; pr=rels(pres); slides=[]
        for i,e in enumerate(root(pres).findall(".//"+tag(P,"sldId")),1):
            n,ext=pr[e.attrib[tag(R,"id")]]
            if ext: raise ValueError("external slide")
            x=root(n); deps,missing=closure(n); fonts=collections.Counter(); sizes=collections.Counter(); unknown=collections.Counter(); chart_count=0
            def inventory(tree,scope):
                for run in tree.iter():
                    if run.tag not in (tag(A,"r"),tag(A,"fld")): continue
                    t=run.find(tag(A,"t"))
                    if t is None or not t.text: continue
                    props=run.find(tag(A,"rPr")); size=props.get("sz") if props is not None else None
                    if size: sizes[str(int(size)/100)]+=1
                    else: unknown[scope+"_size"]+=1
                    fs=[] if props is None else [f.get("typeface") for f in props if f.tag in [tag(A,k) for k in ("latin","ea","cs","sym")] and f.get("typeface")]
                    if fs: fonts.update(fs)
                    else: unknown[scope+"_family"]+=1
            inventory(x,"slide")
            for k in deps:
                if k.startswith("ppt/charts/") and k.endswith(".xml") and "/_rels/" not in k:
                    chart_count+=1; inventory(root(k),"chart")
            slides.append(dict(page=i,part=n,text=[t.text or "" for t in x.iter(tag(A,"t"))],explicit_families=dict(fonts),explicit_sizes_pt=dict(sizes),unresolved_runs=dict(unknown),pictures=len(list(x.iter(tag(P,"pic")))),graphic_frames=len(list(x.iter(tag(P,"graphicFrame")))),chart_parts=chart_count,xml_sha256=digest(z.read(n)),dependencies=deps,missing_dependencies=missing))
        families=collections.Counter(); sizes=collections.Counter()
        for s in slides: families.update(s["explicit_families"]); sizes.update(s["explicit_sizes_pt"])
        return dict(file=str(path),slide_count=len(slides),explicit_families=dict(families),explicit_sizes_pt=dict(sizes),slides=slides,limitations=["Explicit run declarations only; inherited/default/theme/script-specific faces and chart formatting may be unresolved.","No rendered font, numeric emphasis, overflow, editability or full compliance verdict.","Dependency closure may include other slides via notes/layout relationships; changes are conservative signals."])
def main():
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument("deck"); ap.add_argument("--before"); ap.add_argument("--protected",default=""); args=ap.parse_args()
    try:
        report=inspect(args.deck)
        if args.before:
            old=inspect(args.before); pages=[int(v) for v in args.protected.split(",") if v.strip()] or list(range(1,old["slide_count"]+1)); diff=[]
            for i in pages:
                if i<1: raise ValueError("page numbers must be positive")
                if i>min(old["slide_count"],report["slide_count"]): diff.append(dict(page=i,missing=True)); continue
                a,b=old["slides"][i-1],report["slides"][i-1]
                diff.append(dict(page=i,text_equal=a["text"]==b["text"],slide_xml_equal=a["xml_sha256"]==b["xml_sha256"],dependency_fingerprints_equal=a["dependencies"]==b["dependencies"]))
            report["comparison"]=dict(before=args.before,before_slide_count=old["slide_count"],protected=diff)
        print(json.dumps(report,ensure_ascii=False,indent=2))
    except (OSError,zipfile.BadZipFile,ET.ParseError,KeyError,ValueError,TypeError) as e:
        ap.exit(2,"Inspection error: "+str(e)+"\n")
if __name__=="__main__": main()
