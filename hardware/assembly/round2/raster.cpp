// STL 风格三角面正交投影，保留深度与面内纹理坐标。NOT FOR FABRICATION
#include <algorithm>
#include <cmath>

extern "C" void raster(int w,int h,int count,const float* tri,const float* uv,
                       int id,float* depth,int* owner,float* tex,float* intensity) {
    for(int k=0;k<count;++k,tri+=9,uv+=6){
        auto a=tri, b=tri+3,c=tri+6;
        float x=b[0]-a[0],y=b[1]-a[1],z=b[2]-a[2];
        float u=c[0]-a[0],v=c[1]-a[1],r=c[2]-a[2];
        float area=x*v-y*u;
        if(area>=-1e-6f) continue;
        float nx=y*r-z*v,ny=z*u-x*r;
        float light=(-.34f*nx-.46f*ny-.82f*area)/std::sqrt(nx*nx+ny*ny+area*area);
        float shade=.57f+.53f*std::max(0.f,light);
        int left=std::max(0,int(std::min({a[0],b[0],c[0]})));
        int right=std::min(w-1,int(std::max({a[0],b[0],c[0]})));
        int top=std::max(0,int(std::min({a[1],b[1],c[1]})));
        int bottom=std::min(h-1,int(std::max({a[1],b[1],c[1]})));
        for(int j=top;j<=bottom;j++) for(int i=left;i<=right;i++){
            float t=((i-a[0])*v-(j-a[1])*u)/area;
            float s=(x*(j-a[1])-y*(i-a[0]))/area;
            if(t<-.000001f || s<-.000001f || t+s>1.000001f) continue;
            int n=j*w+i;
            float d=a[2]+t*z+s*r;
            if(d>=depth[n]) continue;
            depth[n]=d;
            owner[n]=id;
            intensity[n]=shade;
            for(int q=0;q<2;++q) tex[2*n+q]=(1-t-s)*uv[q]+t*uv[q+2]+s*uv[q+4];
        }
    }
}
