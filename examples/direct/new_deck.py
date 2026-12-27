"""Small new-deck authoring example; synthetic text, no fixed design template.
Run only after actual font preflight; use the approved font and reason for the task.
"""
import argparse
import sys
from pathlib import Path
from pptx.util import Inches
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts"))
from direct_production import DirectDeck

def build(root,out,font,font_decision=None,render=False):
    d=DirectDeck(root,authority="B",font=font,
                 reason="custom freeform annotation not represented by compiler primitives",
                 selection_basis="composition_freedom",font_decision=font_decision)
    d.page("intro",background="F9F6EF")
    d.text("intro","title",[.6,.6,12,.85],"資料核對流程",pt=28,role="title",style={"bold":True})
    d.text("intro","steps",[.6,1.8,5.5,2.2],"來源確認\n資料核對\n成品審閱",pt=20,style={"valign":"top"})
    # A custom native drawing, constrained by a declared group envelope.
    def annotation(slide):
        from pptx.enum.shapes import MSO_SHAPE
        from pptx.dml.color import RGBColor
        from information_engine import no_effect
        fb=slide.shapes.build_freeform(Inches(7), Inches(2))
        fb.add_line_segments([(Inches(10),Inches(2)),(Inches(11),Inches(3.5)),(Inches(8),Inches(4))],close=True)
        sh=fb.convert_to_shape();sh.fill.solid();sh.fill.fore_color.rgb=RGBColor.from_string("8C3D36");sh.line.fill.background();no_effect(sh)
    d.native("intro","annotation",[7,2,4,2],annotation,reason="native freeform annotation; inspect visual and meaning")
    return d.save(out,fresh_render=render)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",required=True);p.add_argument("--out",required=True);p.add_argument("--font",required=True)
    p.add_argument("--font-decision",help="Record actual user-approved font decision, not a bypass")
    p.add_argument("--render",action="store_true");a=p.parse_args()
    r=build(a.root,a.out,a.font,a.font_decision,a.render);print(r["status"],r["artifact"])
    raise SystemExit(1 if r["status"]=="FAIL" else 3)
