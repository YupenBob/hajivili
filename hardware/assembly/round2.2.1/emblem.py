"""T54 · 按原三层 SVG 变换保留三次曲线，浅色部分留木色。NOT FOR FABRICATION。"""
from functools import lru_cache
import re
from xml.etree import ElementTree as ET
from lineage import REF,art,sha
@lru_cache(None)
def paths(x,y,width):
    source=REF/'clover-logo.svg'
    assert sha(source)=='13f4b661527b886b055c6bd3e89ed9b4f0a890a97bb0fe46ca8fb79037395102'
    def values(s):return [float(f) for f in re.findall(r'-?\d+(?:\.\d+)?',s)]
    root=ET.parse(source).getroot().find('{*}g')
    ox,oy,k=values(root.get('transform'))
    curves=[]
    for group in root.findall('{*}g'):
        sx,b,c,sy,tx,ty=values(group.get('transform'))
        assert b==c==0 and sx==sy
        path=group.find('{*}path')
        dx,dy=values(path.get('transform'))
        pts=[]
        for cmd,raw in re.findall('([MLC])([^MLCz]+)',path.get('d')):
            v=values(raw)
            assert len(v)==(6 if cmd=='C' else 2)
            output=[]
            for u,t in zip(v[::2],v[1::2]):
                output.extend((x+width/512*(ox-256+k*(sx*(u+dx)+tx)),y+width/512*(oy-256+k*(sy*(t+dy)+ty))))
            pts.append(tuple(output))
        curves.append(pts)
    assert [curves[0],curves[2]]==art.logo(x,y,width)
    return curves
def add(g,x,y,w):
    outer,leaf,vein=paths(x,y,w)
    g.put('clover-outline',[outer,leaf],'clover-logo.svg · 1 − 2')
    g.put('clover-veins',[vein],'clover-logo.svg · 3')
