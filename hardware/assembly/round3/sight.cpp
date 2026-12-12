// T61 • 对装配内标做穿窗视线抽样。复用光照内核的三角形 BVH。
#include "../round2.2/light.cpp"
extern "C" void sight(const Facet *mesh, int nf, const char *map, const V *pts, const V *normals,
                      int n, const V *targets, int k, int *hits) {
  Scene scene(mesh,nf,map);
#pragma omp parallel for schedule(dynamic, 4)
  for(int i=0;i<n;++i){
    int total=0;
    for(int j=0;j<k;++j){
      V v=targets[j]-pts[i];
      if(dot(v,normals[i])<=0) continue;
      if(scene.hit<true>({pts[i],norm(v)},sqrtf(dot(v,v))+.002f).i<0) ++total;
    }
    hits[i]=total;
  }
}
