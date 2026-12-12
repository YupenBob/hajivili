// T44 • mm • NOT FOR FABRICATION. 连续角度的矩形分离轴预筛，末端再做 STEP 布尔。
#include <algorithm>
#include <cmath>
using namespace std;
struct Pt{
    double x,y;
    Pt operator+(Pt b)const{return {x+b.x,y+b.y};}
    Pt operator-(Pt b)const{return {x-b.x,y-b.y};}
    Pt operator*(double a)const{return {a*x,a*y};}
    double dot(Pt b)const{return x*b.x+y*b.y;}
};
struct Rect{
    Pt c,u,v;
    double a,b;
    double rad(Pt e)const{return a*abs(u.dot(e))+b*abs(v.dot(e));}
    double gap(Rect q)const{
        Pt d=c-q.c;
        double m=-1e6;
        for(Pt e:{u,v,q.u,q.v})m=max(m,abs(d.dot(e))-rad(e)-q.rad(e));
        return m;
    }
    double disk(Pt p,double r)const{
        Pt d=c-p;
        double x=abs(u.dot(d))-a,y=abs(v.dot(d))-b;
        return (min(x,y)<0?max(x,y):sqrt(x*x+y*y))-r;
    }
};
Rect block(double x,double y,double w,double h){
    return {{x,y},{1,0},{0,1},w/2,h/2};
}
// 角度四个，轴距边，下沿距，J 纵距。之字形插线按 Sol 两实体外投影。
extern "C" void batch(int n,const double* X,double* out,double r,double w,double h,double band,int scope){
    for(int t=0;t<n;t++){
        auto z=X+t*7;
        double x=z[4],y=h-z[5],j=z[6];
        Pt base[4]={{x,y-r},{x+r,y},{x,y+r},{x-r,y}};
        Rect k[4][2];
        double g=100;
        for(int i=0;i<4;i++){
            double ang=z[i]*M_PI/180;
            Pt u={cos(ang),sin(ang)},v={-u.y,u.x};
            k[i][0]={base[i]+u*1.5,u,v,9.95,6.65};
            k[i][1]={base[i]+u*18.45,u,v,7,3.81};
            for(auto q:k[i]){
                if(scope>=1){
                    for(int l=0;l<i;l++)for(auto p:k[l])g=min(g,q.gap(p));
                }else for(int l=0;l<i;l++)g=min(g,k[i][0].gap(k[l][0]));
                if(scope<2)continue;
                double a=q.rad({1,0}),b=q.rad({0,1});
                g=min({g,q.c.x-a-2,h-2-q.c.y-b,q.disk({x,j},16.915),
                    q.gap(block(w/2,h/2,108.04,61.74)),q.gap(block(8,h-8,6,6)),
                    q.gap(block(w/2-41-band,h-15,18.5,15.6))});
                for(double s:{-1.,1.})g=min(g,q.gap(block(x+19.5*s,j+11,3,4)));
            }
        }
        out[t]=-g;
    }
}
