// HajiVILI-H1 / T47 / NOT FOR FABRICATION
// Orthographic and pinhole cameras. Double-sided BVH, area key, cosine-weighted
// ambient visibility and a matte studio receiver. All marks come from SVG
// alpha.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <vector>
using namespace std;
namespace {
struct V {
  float x, y, z;
  float operator[](int i) const { return i == 0 ? x : i == 1 ? y : z; }
  V operator+(V b) const { return {x + b.x, y + b.y, z + b.z}; }
  V operator-(V b) const { return {x - b.x, y - b.y, z - b.z}; }
  V operator*(float b) const { return {x * b, y * b, z * b}; }
  V operator*(V b) const { return {x * b.x, y * b.y, z * b.z}; }
};
const V white = {1, 1, 1};
V lo(V a, V b) { return {min(a.x, b.x), min(a.y, b.y), min(a.z, b.z)}; }
V hi(V a, V b) { return {max(a.x, b.x), max(a.y, b.y), max(a.z, b.z)}; }
float dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
V cross(V a, V b) {
  return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x};
}
V norm(V a) { return a * (1.f / sqrtf(dot(a, a) + 1.e-25f)); }
float sat(float s) { return max(0.f, min(1.f, s)); }
V mix(V a, V b, float v) { return a + (b - a) * v; }
struct RNG {
  uint32_t s;
  float f() {
    s ^= s << 13;
    s ^= s >> 17;
    s ^= s << 5;
    return float(s >> 8) / 16777216.f;
  }
  V cube() { return {f() - .5f, f() - .5f, f() - .5f}; }
  V hemi(V n) {
    V r;
    do {
      r = cube();
    } while (dot(r, r) > .25f);
    return norm(n + norm(r));
  }
};
struct Map {
  int w, h;
  vector<unsigned char> a;
  void read(FILE *f) {
    if (fread(&w, 4, 1, f) != 1 || fread(&h, 4, 1, f) != 1)
      abort();
    a.resize(w * h);
    if (fread(a.data(), 1, w * h, f) != a.size())
      abort();
  }
  float at(float u, float v) const {
    u = clamp(u * w - .5f, 0.f, w - 1.01f);
    v = clamp(v * h - .5f, 0.f, h - 1.01f);
    int x = u, y = v;
    u -= x;
    v -= y;
    auto p = a.data() + x + w * y;
    return ((1 - v) * ((1 - u) * p[0] + u * p[1]) +
            v * ((1 - u) * p[w] + u * p[w + 1])) /
           255.f;
  }
  float ink(int id, V q) const {
    switch (id) {
    case 1:
    case 7:
      return at(q.x / 220, q.y / 118);
    case 2:
      return at(1 - q.x / 220, q.y / 118);
    case 3:
      return at(q.x / 220, 1 - q.z / 40.5f);
    case 4:
      return at(q.x / 220, q.z / 40.5f);
    case 5:
      return at(q.y / 118, q.z / 40.5f);
    case 6:
      return at(1 - q.y / 118, q.z / 40.5f);
    default:
      return 0;
    }
  }
};
struct Facet {
  V a, b, c, n0, n1, n2, color;
  float material, id, group;
};
static_assert(sizeof(Facet) == 24 * 4);
struct Tri {
  V a, e, f;
  int id;
};
struct Ray {
  V o, d, inv;
  Ray(V p, V v)
      : o(p), d(v),
        inv{1 / (v.x + 1.e-30f), 1 / (v.y + 1.e-30f), 1 / (v.z + 1.e-30f)} {}
};
struct Hit {
  float t, u = 0, v = 0;
  int i = -1;
};
struct Node {
  V mn, mx;
  int left, right, axis;
  bool pass(const Ray &r, float far) const {
    V p = (mn - r.o) * r.inv, q = (mx - r.o) * r.inv, l = lo(p, q),
      h = hi(p, q);
    return max(max(l.x, l.y), max(.001f, l.z)) <=
           min(min(h.x, h.y), min(far, h.z));
  }
};
struct Scene {
  vector<Node> tree;
  vector<Tri> triangles;
  const Facet *src;
  Map maps[8];
  const float *offsets = nullptr;
  int build(int i, int j) {
    V mn = white * 1.e7f, mx = mn * (-1);
    for (int k = i; k < j; k++) {
      auto &a = triangles[k];
      mn = lo(mn, a.a + lo({}, lo(a.e, a.f)));
      mx = hi(mx, a.a + hi({}, hi(a.e, a.f)));
    }
    int id = tree.size();
    tree.push_back({mn - white * .0002f, mx + white * .0002f, i, j, -1});
    if (j - i > 6) {
      V l = mx - mn;
      int axis = l.x > l.y ? 0 : 1;
      if (l.z > l[axis])
        axis = 2;
      int m = (i + j) / 2;
      nth_element(triangles.begin() + i, triangles.begin() + m,
                  triangles.begin() + j, [axis](const Tri &a, const Tri &b) {
                    return (a.a * 3 + a.e + a.f)[axis] <
                           (b.a * 3 + b.e + b.f)[axis];
                  });
      int left = build(i, m), right = build(m, j);
      tree[id].left = left;
      tree[id].right = right;
      tree[id].axis = axis;
    }
    return id;
  }
  Scene(const Facet *v, int n, const char *path) : src(v) {
    FILE *f = fopen(path, "rb");
    if (!f)
      abort();
    for (int j = 1; j <= 7; j++)
      maps[j].read(f);
    fclose(f);
    for (int i = 0; i < n; i++)
      triangles.push_back({v[i].a, v[i].b - v[i].a, v[i].c - v[i].a, i});
    build(0, n);
  }
  template <bool shadow = false>
  Hit hit(const Ray &r, float far = 1.e6f) const {
    Hit best{far};
    int stack[64] = {0};
    int count = 1;
    while (count) {
      const auto &node = tree[stack[--count]];
      if (!node.pass(r, best.t))
        continue;
      if (node.axis >= 0) {
        bool neg = r.d[node.axis] < 0;
        stack[count++] = neg ? node.left : node.right;
        stack[count++] = neg ? node.right : node.left;
        continue;
      }
      for (int i = node.left; i < node.right; i++) {
        const auto &t = triangles[i];
        V p = cross(r.d, t.f);
        float det = dot(t.e, p);
        if (abs(det) < 1.e-11f)
          continue;
        V s = r.o - t.a;
        float u = dot(s, p) / det;
        if (u < -.000025f || u > 1.000025f)
          continue;
        V q = cross(s, t.e);
        float v = dot(r.d, q) / det;
        if (v < -.000025f || u + v > 1.000025f)
          continue;
        float z = dot(t.f, q) / det;
        if (z > .001f && z < best.t) {
          best = {z, u, v, t.id};
          if (shadow)
            return best;
        }
      }
    }
    return best;
  }
  V sample(Ray ray, RNG &rng, V key, V fill, int samples, float floorZ,
           float bg, float vignette, float spread) const {
    auto h = hit(ray);
    bool floor = h.i < 0;
    V P, N, base;
    int mat = 0;
    float ink = 0;
    if (floor) {
      base = bg > 0 ? V{.878f, .863f, .826f} * (1.06f - .09f * vignette)
                    : V{.972f, .964f, .938f};
      if (!floorZ)
        return base;
      P = ray.o + ray.d * ((floorZ - ray.o.z) / ray.d.z);
      N = {0, 0, ray.d.z > 0 ? -1.f : 1.f};
    } else {
      auto &m = src[h.i];
      P = m.a * (1 - h.u - h.v) + m.b * h.u + m.c * h.v;
      N = norm(m.n0 * (1 - h.u - h.v) + m.n1 * h.u + m.n2 * h.v);
      if (dot(N, ray.d) > 0)
        N = N * (-1);
      mat = int(m.material);
      base = m.color;
      int id = m.id;
      if (id)
        ink = maps[id].ink(id, P - V{0, 0, offsets[int(m.group)]});
      if (mat == 1) {
        float x = P.x + .4f * P.y;
        float y = abs(N.z) > .6f ? P.y : P.z;
        float t = y + .8f * sinf(.034f * x + .11f * y) +
                  .18f * sinf(.129f * x - .21f * y) +
                  1.64f * sinf(.012f * x + .06f * y);
        float grain = .016f * sinf(2.72f * t) + .013f * cosf(13.3f * t) +
                      .015f * sinf(1.4f * t) + .012f * sinf(.41f * t) +
                      .013f * sinf(.077f * x - .58f * t);
        grain -=
            .065f * powf(abs(cosf(3.47f * t + .28f * sinf(.6f * x))), 16.f);
        grain += .06f * (rng.f() - .5f);
        base = base + V{.68f, .84f, 1} * grain;
        base = mix(base, V{.329f, .169f, .091f} + white * (grain * .26f), ink);
      } else if (id == 7)
        base = mix(base, {1, .97f, .9f}, ink);
    }
    V eye = ray.d * (-1);
    float ndv = sat(dot(N, eye));
    float smoothness = (mat == 2 || mat == 4) ? 95
                       : mat == 5             ? 55
                       : mat == 3             ? 40
                       : mat == 6             ? 30
                                              : 15;
    float spec = (mat == 4   ? .7f
                  : mat == 2 ? .25f
                  : mat == 5 ? .3f
                  : mat == 3 ? .17f
                  : mat == 6 ? .085f
                  : mat == 1 ? .009f
                             : .036f);
    float diffuse = 0, ao = 0, gloss = 0;
    V bias = P + N * .007f;
    for (int k = 0; k < samples; k++) {
      V L = norm(key + rng.cube() * spread);
      float l = sat(dot(N, L));
      if (l > 0 && hit<true>({bias, L}, 420).i < 0) {
        diffuse += .82f * sat(dot(N, key)) + .18f * l;
        if (!floor)
          gloss += spec * .62f *
                   powf(sat(dot(N, norm(key + eye))), smoothness * .67f);
      }
      V dir = rng.hemi(N);
      float reach = floor ? 75.f : 21.f;
      auto z = hit({bias, dir}, reach);
      ao += z.i < 0 ? 1.f : sqrtf(z.t / reach);
    }
    diffuse /= samples;
    ao /= samples;
    gloss /= samples;
    if (floor)
      return base * sqrtf(.28f + .38f * ao +
                          .34f * sat(diffuse / max(dot(N, key), .2f)));
    float rim = sat(dot(fill, N));
    V light = V{.385f, .41f, .46f} * (.23f + .77f * ao) +
              V{.765f, .72f, .667f} * diffuse +
              V{.19f, .205f, .23f} * (rim * ao);
    V color = base * base * light + white * (gloss * ao);
    if (mat == 2) {
      float s = (P.y - 59) * .85f + (P.x - 110) * .34f;
      float refl = .006f + .035f * sat(.47f - s / 56) +
                   .049f * sat((-s - 9) * .42f) + .068f * powf(1 - ndv, 3);
      color = color + V{.58f, .82f, 1} * refl * (.48f + .52f * ao);
    } else if (mat == 4 || mat == 3 || mat == 6 || mat == 5) {
      color = color +
              white * ((mat == 5 ? .2f : .096f) * powf(1 - ndv, 3) * ao) +
              base * (mat == 4 ? .22f : .009f);
    }
    return {sqrtf(color.x), sqrtf(color.y), sqrtf(color.z)};
  }
};
} // namespace
extern "C" void render(const Facet *mesh, int count, const char *path,
                       unsigned char *rgb, int w, int h, const float *cfg,
                       int ss, int samples) {
  Scene scene(mesh, count, path);
  scene.offsets = cfg + 14;
  V center = {cfg[0], cfg[1], cfg[2]}, D = norm({cfg[3], cfg[4], cfg[5]}),
    right = norm(cross({cfg[6], cfg[7], cfg[8]}, D)), down = cross(D, right);
  float lens = cfg[10], pixel = cfg[9] / w;
  V key = norm(right * -.68f + down * -.84f - D * 1.21f);
  V fill = norm(right * .92f - down * .34f - D * .44f);
#pragma omp parallel for schedule(dynamic, 3)
  for (int y = 0; y < h; y++)
    for (int x = 0; x < w; x++) {
      RNG rng{uint32_t((y * w + x + 1) * 2747636419u)};
      V result = {};
      for (int i = 0; i < ss; i++)
        for (int j = 0; j < ss; j++) {
          float u = x + (i + .5f) / ss - w * .5f,
                v = y + (j + .5f) / ss - h * .5f;
          V shift = (right * u + down * v) * pixel;
          Ray r = lens > 0 ? Ray(center - D * lens, norm(D * lens + shift))
                           : Ray(center + shift - D * 600, D);
          result = result + scene.sample(r, rng, key, fill, samples, cfg[11],
                                         cfg[12], (u * u + v * v) / (w * h),
                                         cfg[13]);
        }
      for (int j = 0; j < 3; j++)
        rgb[(y * w + x) * 3 + j] =
            uint8_t(sat(result[j] / (ss * ss)) * 255 + .5f);
    }
}
