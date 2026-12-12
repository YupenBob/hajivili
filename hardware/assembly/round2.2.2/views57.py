"""T57 · 同网格、相机和光照，读取已导出的真实 SVG。NOT FOR FABRICATION。"""
import sys
from hashlib import sha256
import numpy as np
from PIL import Image, ImageDraw
from original import CACHE, OUT, BEFORE, old, record
from star import panels, X, Y
from palette import FACE_ORDER
from showcase import mesh_stream
old.geometry.TEMP=CACHE
import studio
from views import text

def masks():
    mesh=np.load(CACHE/(old.PRODUCT+'.npy'))
    digest=sha256(mesh_stream(mesh)).hexdigest()
    assert digest==old.read(OUT/'structure.json')['vertex_stream_sha256']
    drawings=panels()
    data={}
    for edition,src in [('T54',BEFORE),('T57',OUT)]:
        file=CACHE/(old.PRODUCT+edition+'.raw')
        with file.open('wb') as fp:
            for name in FACE_ORDER:
                g=drawings[name]
                path=src/(g.name+'.svg')
                if edition=='T57':assert path.read_text()==g.svg()
                if name!='front' and name in data:
                    assert path.read_bytes()==(BEFORE/path.name).read_bytes()
                else:
                    mask=old.geometry.alpha(path,g)
                    if edition=='T54' and name=='front':
                        prior=mask
                    data[name]=mask
                array=data[name]
                np.array(array.shape[::-1],'<i4').tofile(fp)
                array.tofile(fp)
        print(edition,old.sha(file),flush=True)
    current=data["front"]
    y,x=np.where(current!=prior)
    scale=old.geometry.SCALE
    box=[int(x.min())/scale,int(y.min())/scale,int(x.max()+1)/scale,int(y.max()+1)/scale]
    assert box[0]>=90 and box[1]>=10 and box[2]<=130 and box[3]<=20,box
    assert current[int(Y*scale),int(X*scale)]==0
    assert current[int(Y*scale),int((X+4.5)*scale)]==255
    print('all alpha changes, mm',box,'pixels',len(x),flush=True)
    record("render.json",vertex_stream_sha256=digest,alpha_scale=scale,alpha_change_bounds=box,alpha_change_pixels=len(x),sources={version: {g.name:old.sha(src/(g.name+'.svg')) for g in drawings.values()} for version,src in [('T54',BEFORE),('T57',OUT)]},texture_sha256={tag:old.sha(CACHE/(old.PRODUCT+tag+'.raw')) for tag in ('T54','T57')})

PAPER='#f8f6ef'
INK='#32251c'
ACCENT='#864220'
NOTE='#675e54'

def board(img,key,heading,caption):
    w,h=img.size
    out=Image.new('RGB',(w,h+184),PAPER)
    out.paste(img,(0,104))
    pen=ImageDraw.Draw(out)
    text(pen,(54,53),heading,40,INK,True)
    text(pen,(w-54,55),'HajiVILI-H1     /     R2.2.2',28,ACCENT,True,'rm')
    text(pen,(54,h+140),caption,26,NOTE)
    text(pen,(w-54,h+140),old.MARK,24,ACCENT,True,'rm')
    out.save(OUT/'preview'/(key+'.jpg'),quality=96,subsampling=0,optimize=True)

def shot(key,*args,**kw):
    # 中断恢复仅在网格、纹理和渲染参数完全匹配时读取缓存。
    recipe=(old.sha(CACHE/(old.PRODUCT+'.npy')),old.sha(CACHE/(old.PRODUCT+kw['scheme']+'.raw')),old.sha(old.V22/'light.cpp'),old.sha(old.V22/'studio.py'),args,kw)
    fp=CACHE/(key+'-'+sha256(repr(recipe).encode()).hexdigest()[:18]+'.png')
    if fp.exists():
        print('reuse',fp.name,flush=True)
        with Image.open(fp) as im:return im.copy()
    image=studio.shot(*args,**kw)
    tmp=fp.with_suffix('.tmp.png')
    image.save(tmp)
    tmp.replace(fp)
    print('saved',fp.name,flush=True)
    return image

def render():
    views={}
    for version in ('T57','T54'):
        views[version]=shot(version+'-band',(1740,420),116,'front',center=(X,Y,0),scheme=version,ss=2,samples=4)
        views[version].save(CACHE/(version+'.png'))
    if 'test' in sys.argv:return
    im=Image.new('RGB',(3620,1560),PAPER)
    pen=ImageDraw.Draw(im)
    for i,(version,title) in enumerate([('T54','R2.2.1   /   描边三叶草'),('T57','R2.2.2   /   星核 H')]):
        x=36+i*1808
        text(pen,(x+76,55),title,38,ACCENT if i else NOTE,True)
        frame=shot(version+'-front',(2420,1320),242,'front',scheme=version,ss=2,samples=5)
        if version=='T57':
            board(frame,'front','正面    /    星核 H','E 型徽记宽 11.5 mm，菱形保留木色     ·     C 短弧与方向标')
        im.paste(frame.resize((1740,949),Image.Resampling.LANCZOS),(x,105))
        im.paste(views[version],(x,1090))
    pen.line((1810,20,1810,1510),fill='#dfd5c4',width=2)
    board(im,'compare','同尺度对照    /    正面与顶带','两列共用同一装配、相机和光源     ·     下排为同倍率顶带特写')
    rear=shot('back',(2420,1320),242,'back',scheme='T57',ss=2,samples=5)
    board(rear,'back','背面    /    小型描边三叶草','背面沿用 R2.2.1 C 原路径     ·     标志、铭文、边框和四角紧固位置均保留')
    hero=shot('light',(2240,1460),278,(-.31,-.49,1),scheme='T57',lens=535,floor=40.60,ss=2,samples=8)
    board(hero,'light-front','光照    /    顶带与整机','HajiVILI_official     /     原装配与实际图层     ·     木纹、光照和材质为模拟')

if __name__=='__main__':
    masks()
    render()
