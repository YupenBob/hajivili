"""T61 • 切角和内搭舌的局部搜索，另由 OCCT 在完整装配复算。"""
from core import *
import itertools

def zones():
    # 四角折回同一个坐标系，真实斜放插头的凸投影，分层考虑连续预留。
    ps=list(components())
    runs=[]
    for bus,points,r in routes(ps):
        for x,y in zip(points,points[1:]):
            if np.allclose(x,y):continue
            lo,hi=np.minimum(x,y)-r,np.maximum(x,y)+r
            runs.append(a.Part(bus,'Route',len(runs)+1,a.box(*np.stack((lo,hi),axis=1).flatten()),''))
    data=[]
    for q in ps+runs:
        if q.role not in ['Cable','Body','Connector','Route','Motion']:continue
        if any(q.lo[i]>36 and q.hi[i]<v-36 for i,v in enumerate((W,H))):continue
        if q.role=='Motion' or len(q.solid.Vertices())<5:
            shape=box(*q.lo[:2],*q.hi[:2])
        else:shape=sh.MultiPoint([v.toTuple()[:2] for v in q.solid.Vertices()]).convex_hull
        data.append((q,reflect(shape,1 if q.lo[0]<W/2 else -1,1 if q.lo[1]<H/2 else -1)))
    return data
def solve():
    raw=zones()
    def severe(z0,z1):
        return union([s for q,s in raw if q.lo[2]<z1 and q.hi[2]>z0])
    # J 粗 Motion 在 Z>4.3 处大幅过估。只把几何可达的径向范围放入选择条件。
    raw=[(q,s) for q,s in raw if not(q.role=='Motion' and q.owner.startswith('J'))]
    zones3=[severe(lo,hi) for lo,hi in [(front,20),(20,27),(27.1,back)]]
    grid=list(itertools.product(np.arange(20,29.01,.125),np.arange(2,2.81,.05),np.arange(3,7.01,.5)))
    # 同形叠片逐一验算，按保持双侧 2 mm 外部预留筛选。
    rows=[]
    for limit,web,lap in grid:
        q=corner(limit,web,lap)
        gaps=[q.distance(s) for s in zones3]
        rows.append([limit,web,lap,q.area,*gaps])
    tab=np.asarray(rows)
    def pick(col):
        subset=tab[(abs(tab[:,1]-S['web'])<1e-6)&(tab[:,2]==S['lap'])]
        return subset[subset[:,col]>=2][-1].tolist() if max(subset[:,col])>=2 else None
    trials=[pick(i) for i in (4,5,6)]
    rear=corner(C['rear_sum'],relief=C['rear_relief'])
    trap=hexagon(C['x'],C['y'],F['trap_af'])
    lig=trap.distance(rear.boundary)
    stats=[]
    for k in [20,21,22,C['front_sum'],23,24,25,26,27,C['rear_sum'],30]:
        b=corner(k)
        stats.append(dict(limit=k,area=b.area,gap=[b.distance(s) for s in zones3],closest=sorted((b.distance(s),q.tag) for q,s in raw)[:3]))
    print('grid',len(tab),trials, 'ligament',lig,flush=True)
    print(stats,flush=True)
    exact=skin(2500)
    dump('search.json',grid=dict(sum_range=[20,29,.125],web=[2,2.8,.05],lap=[3,7,.5],tested=len(tab),gap_target=2,feasible_early=int((tab[:,4]>=2).sum()),at_design_web_lap=trials,columns=['sum','web','lap','area','front_gap','middle_gap','rear_gap']),examples=stats,trap_ligament=lig,hausdorff_dense=skin().hausdorff_distance(exact),skin_delta_area=exact.area-skin().area)
if __name__=='__main__':solve()
