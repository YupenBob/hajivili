"""T57 · E 型星核 H 与两对侧线。其余分面沿用 T54。NOT FOR FABRICATION。"""
import re
from original import old, BEFORE, OUT, locked, record
import palette
import curves

D = "M-15 -12H-9V-5H-5L0 -10L5 -5H9V-12H15V12H9V5H5L0 10L-5 5H-9V12H-15Z M0 -4L4 0L0 4L-4 0Z"
WIDTH = 11.5
SCALE = WIDTH/30
X, Y = old.p.mid, old.p.strip
INK="#542b19"
LENGTH = 10.25
CLEAR = 3.25
GAP = 1.50
WEIGHTS=(0.43,0.30)
TAG="star-core-H"
LABEL="E-star-core-H"

def rings(d,x,y,scale):
    """按任务书的绝对坐标指令转换为 CAD 闭合折线，不对节点拟合或简化。"""
    for sub in d.strip().split("Z")[:-1]:
        points=[]
        for cmd,data in re.findall(r"([MLHV])([^MLHV]+)",sub):
            values=list(map(float,data.split()))
            if cmd in "ML":
                u,v=values
            elif cmd=="H":
                u,=values
            else:
                v,=values
            points.append((x+scale*u,y+scale*v))
        yield points

def symbol(transform=""):
    return f'<path aria-label="{LABEL}" fill="{INK}" fill-rule="evenodd"{transform} d="{D}"/>'

class Front(old.art.Drawing):
    def __init__(self,source):
        super().__init__(source.name,source.w,source.h,source.color)
        assert source.svg()==(BEFORE/(self.name+".svg")).read_text()
        for name,group in source.layers.items():
            if name=="clover-outline":
                self.put(TAG,list(rings(D,X,Y,SCALE)),LABEL)
            elif name=="header":
                upper,lower=WEIGHTS
                for side in (-1,1):
                    start=X+side*(WIDTH/2+CLEAR)-(LENGTH if side<0 else 0)
                    top=Y-(upper+GAP+lower)/2
                    self.rect(name,start,top,LENGTH,upper)
                    self.rect(name,start,top+upper+GAP,LENGTH,lower)
            elif name!="clover-veins":
                self.layers[name]=group

    def svg(self):
        # SVG 保留原 d，CAD 中才展开同一变换。显式约定每个视口单位为 1 mm。
        xml=super().svg()
        transform=f' transform="translate({X:g} {Y:g}) scale({SCALE!r})"'
        xml,count=re.subn(f'<path aria-label="{LABEL}" [^>]+/>',symbol(transform),xml)
        assert count==1
        return xml.replace('width="2640" height="1416"',f'width="{self.w}mm" height="{self.h}mm"')

def panels():
    drawings=palette.panels()
    drawings['front']=Front(drawings['front'])
    return drawings

def export():
    locked()
    source=old.ROOT/'docs/astra-r2.2.2-brief.md'
    assert " ".join(source.read_text().split("```")[1].split())==D
    assert D in (old.ROOT/"docs/handoffs/astra-r2.2.2.md").read_text()
    standalone=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-15 -12 30 24" width="{WIDTH}mm" height="{24*SCALE:g}mm">\n<title>{old.PRODUCT} · {LABEL} · {old.MARK}</title>\n{symbol()}\n</svg>\n'
    (OUT/(LABEL+'.svg')).write_text(standalone)
    for name,g in panels().items():
        dst=OUT/(g.name+'.svg')
        if name!='front':assert g.svg()==(BEFORE/dst.name).read_text()
        dst.write_text(g.svg())
    print(old.MARK,D,flush=True)

def cad():
    from unittest.mock import patch
    with patch.multiple(curves,OUT=OUT,drawings=panels):
        data=curves.export()
    previous=old.read(BEFORE/'layers.json')
    unchanged={k:v for k,v in previous["layers"].items() if k not in ("front-clover-outline","front-clover-veins","front-header")}
    assert set(data['layers'])==set(unchanged)|{'front-'+TAG,'front-header'}
    for key,prior in unchanged.items():
        now=data["layers"][key]
        for attr in ('labels','closed','edges'):
            assert prior[attr]==list(now[attr]) if attr=='labels' else prior[attr]==now[attr]
        assert abs(now['length']-prior['length'])<1e-7
    record("layers.json",scheme="C",depth=None,mechanical_sha256=previous["mechanical_sha256"],svg={g.name:old.sha(OUT/(g.name+'.svg')) for g in panels().values()},unchanged_groups=list(unchanged),**data)
    print(len(data["layers"]),"CAD layers,",len(unchanged),"unchanged,",sum(q['closed'] for q in data['layers'].values()),"closed loops")

if __name__=="__main__":
    export()
    cad()
