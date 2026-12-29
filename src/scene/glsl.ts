export const NOISE = /* glsl */ `
float hash(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float vnoise(vec2 p){
  vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash(i), hash(i + vec2(1,0)), f.x), mix(hash(i + vec2(0,1)), hash(i + vec2(1,1)), f.x), f.y);
}
float fbm(vec2 p){ float a = .5, s = 0.; for(int i = 0; i < 5; i++){ s += a * vnoise(p); p = p * 2.03 + 17.1; a *= .5; } return s; }
`

/** Shared wind so grass, flowers and boughs lean with the same gusts. */
export const WIND = /* glsl */ `
uniform float uTime; uniform float uWind;
float gust(vec3 p){ return (sin(p.x * .7 + p.z * .5 + uTime * .9) * .6 + sin(p.x * 1.9 - uTime * 1.7) * .25 + .45) * uWind; }
`

/** Leaf light: sun in front, sun through the blade, sky from above. */
export const FOLIAGE = /* glsl */ `
uniform vec3 uSunDir, uSun, uAmbient; uniform float uLight;
vec3 foliage(vec3 base, vec3 n, vec3 v, float shade){
  if(dot(n, v) < 0.) n = -n;
  float front = max(dot(n, uSunDir), 0.), back = max(dot(-n, uSunDir), 0.);
  vec3 thru = pow(base, vec3(.78)) * vec3(1.22, 1.14, .62);
  vec3 c = base * uAmbient * (.56 + .22 * n.y) + base * uSun * front * uLight * .95 * shade + thru * uSun * back * uLight * 1.55 * shade;
  float sp = pow(max(dot(reflect(-uSunDir, n), v), 0.), 24.) * .22 * uLight * shade;
  return c + sp * uSun;
}
`
