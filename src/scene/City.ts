import { LinearFilter, LinearMipmapLinearFilter, Mesh, PlaneGeometry, ShaderMaterial, type Texture, Vector2 } from 'three'
import { NOISE } from './glsl'
import type { Air, Look } from './look'

export const CITY_KEYS = ['times', 'jiufen', 'ramblas'] as const
export const HOURS = ['day', 'dusk', 'night'] as const

/** What the camera body, the back of the prints and the rain pick up from each street. */
const look = (sun: string, fog: string, key: number, env: number, leafA = '#50522e', leafB = '#86834b'): Look => ({
  skyTop: fog, skyLow: fog, fog, sun, ambient: fog, leafA, leafB, fogAmount: 0, glow: 0, clouds: 0, light: Math.min(1, env), key, env,
})
const LOOKS: Look[] = [
  look('#fff0dc', '#9fb2c8', 2.8, 0.85), look('#ff9a5c', '#8a5a58', 2.2, 0.5), look('#ff6f9a', '#2b2440', 2.0, 0.26),
  look('#fff6e8', '#b4c1c2', 2.0, 0.85), look('#ff7a42', '#6a4246', 2.0, 0.42), look('#ff4a1e', '#24161a', 2.0, 0.2),
  // leaf colours are sampled from the plane trees in each plate
  look('#ffeccb', '#a9bccd', 3.2, 0.85), look('#ff9c50', '#94664e', 2.4, 0.5, '#473d1f', '#564d2d'), look('#ffb469', '#211c22', 1.8, 0.24, '#241f14', '#3a3220'),
]

/** Path-traced streets that pass from day to night with their lights coming on one by one. */
export class City extends Mesh<PlaneGeometry, ShaderMaterial> {
  /** @param plates nine plates, city by city; @param alt Times Square by day and night with other adverts showing */
  constructor(private plates: Texture[], private depths: Texture[], private alt: Texture[]) {
    for (const t of [...plates, ...alt]) { t.minFilter = LinearMipmapLinearFilter; t.magFilter = LinearFilter }
    for (const t of depths) t.minFilter = LinearFilter
    super(
      new PlaneGeometry(2, 2),
      new ShaderMaterial({
        depthTest: false, depthWrite: false,
        uniforms: {
          tA: { value: plates[0] }, tB: { value: plates[1] }, tDA: { value: depths[0] }, tDB: { value: depths[0] }, tAltA: { value: plates[0] }, tAltB: { value: plates[1] },
          uT: { value: 0 }, uHour: { value: 0 }, uCityA: { value: 0 }, uCityB: { value: 0 }, uTime: { value: 0 }, uMove: { value: 1 }, uPush: { value: 0 }, uShift: { value: new Vector2() }, uCover: { value: new Vector2(1, 1) },
        },
        vertexShader: /* glsl */ `varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 1., 1.); }`,
        fragmentShader: /* glsl */ `
          varying vec2 vUv;
          uniform sampler2D tA, tB, tDA, tDB, tAltA, tAltB;
          uniform float uT, uHour, uCityA, uCityB, uTime, uMove, uPush; uniform vec2 uCover, uShift;
          ${NOISE}
          float bright(vec3 c){ return smoothstep(.42, .86, max(c.r, max(c.g, c.b))); }
          vec2 slide(sampler2D t, vec2 uv, out float d){                 // near things pass over far ones
            vec2 q = uv; d = texture2D(t, uv).r; d *= d;
            for(int i = 0; i < 3; i++){ float s = texture2D(t, uv - uShift * d).r; d = s * s; }
            return uv - uShift * d;
          }
          vec3 street(sampler2D t, sampler2D alt, sampler2D depth, vec2 at, float city, float night){
            float d; vec2 uv = slide(depth, at, d);
            vec3 c = texture2D(t, uv).rgb;
            if(city < .5){                                               // adverts change with a wipe across the square
              float turn = uTime / 7.5, n = floor(turn), k = clamp(fract(turn) * 6. - uv.x * 1.6 - vnoise(uv * 30.) * .12, 0., 1.);
              c = mix(c, texture2D(alt, uv).rgb, (mod(n, 2.) < .5 ? k : 1. - k) * uMove);
            } else if(city < 1.5){                                       // lanterns swing, mist climbs the steps
              vec2 s = vec2(sin(uTime * 1.1 + uv.x * 23. + uv.y * 9.), 0.) * .0016 * uMove * smoothstep(.36, .5, uv.y);
              vec3 l = texture2D(t, uv + s).rgb; float red = smoothstep(.14, .3, min(l.r - l.g, l.r - l.b)) * step(.19, uv.x);
              c = mix(c, l, max(red, smoothstep(.14, .3, min(c.r - c.g, c.r - c.b)) * step(.19, uv.x)));
              float far = 1. - smoothstep(.02, .16, d); float m = fbm(vec2(uv.x * 3. + uTime * .02, uv.y * 4. - uTime * .035));
              c = mix(c, mix(vec3(.80, .85, .87), vec3(.23, .12, .11), night), far * smoothstep(.42, .8, m) * .34);
            } else {                                                     // the crowns of the plane trees stir
              float g = smoothstep(.02, .10, c.g - c.b) * smoothstep(.45, .6, uv.y);
              vec2 s = (vec2(vnoise(uv * 46. + uTime * 1.1), vnoise(uv * 51. - uTime * .9)) - .5) * .0042 * uMove;
              c = mix(c, texture2D(t, uv + s).rgb, g);
            }
            float tw = vnoise(floor(uv * vec2(190., 107.)) + floor(uTime * 5.));
            // the square is lit by its signs, so everything between them drops away after dark
            if(city < .5) c *= mix(vec3(1.), mix(vec3(.56, .58, .74), vec3(1.), smoothstep(.22, .72, max(c.r, max(c.g, c.b)))), smoothstep(.5, 1., night));
            return c * (1. + (tw - .5) * (city < .5 ? .02 : .10) * bright(c) * night * uMove);
          }
          void main(){
            vec2 uv = (vUv - .5) * uCover * (.955 - uPush * .05) + .5;
            float nightA = uHour > 1.5 ? 1. : uHour * .5, nightB = uHour > 1.5 ? 0. : uHour > .5 ? 1. : .5;
            vec3 a = street(tA, tAltA, tDA, uv, uCityA, nightA), c = a;
            if(uT > .001){
              vec3 b = street(tB, tAltB, tDB, uv, uCityB, nightB);
              float n = vnoise(uv * vec2(14., 8.) + 3.7);                 // neighbouring lights share a moment
              if(uHour < 1.5){                                           // the sky goes first, then each light catches
                float lit = clamp((max(b.r, max(b.g, b.b)) - max(a.r, max(a.g, a.b))) * 4., 0., 1.);
                float sky = smoothstep(0., 1., uT + (.5 - uv.y) * .3 * sin(uT * 3.1416)), on = smoothstep(.15 + n * .4, .6 + n * .4, uT);
                c = mix(a, b, mix(sky, on, lit));
              } else {                                                   // lights out, then first light on the next street
                float off = smoothstep(n * .4, n * .4 + .4, uT * 2.1);
                vec3 x = mix(a, a * vec3(.10, .12, .2), off * bright(a)) * mix(1., .5, smoothstep(.2, 1., uT * 2.));
                float d = smoothstep(.40, 1., uT);
                vec3 dawn = mix(vec3(.09, .13, .28), vec3(1.), d) + vec3(.5, .2, .04) * (1. - abs(d * 2. - 1.)) * smoothstep(.95, .3, abs(uv.y - .55) * 2.);
                c = mix(x, b * dawn, smoothstep(.36, .6, uT));
              }
            }
            c += (hash(gl_FragCoord.xy + fract(uTime)) - .5) * .014;
            gl_FragColor = vec4(c, 1.);
          }`,
      }),
    )
    this.frustumCulled = false
    this.renderOrder = -10
  }

  resize(aspect: number) {
    this.material.uniforms.uCover.value.set(Math.min(1, aspect / (16 / 9)), Math.min(1, 16 / 9 / aspect))
  }

  update(hour: number, time: number, air: Air, shift: Vector2, push: number, calm: boolean) {
    const u = this.material.uniforms
    const i = Math.floor(hour + 1e-6), t = Math.max(0, hour - i), a = i % 9, b = (i + 1) % 9
    const altOf = (k: number) => (k === 0 ? this.alt[0] : k === 2 ? this.alt[1] : this.plates[k])
    u.tA.value = this.plates[a]; u.tB.value = this.plates[b]
    u.tAltA.value = altOf(a); u.tAltB.value = altOf(b)
    u.uCityA.value = Math.floor(a / 3); u.uCityB.value = Math.floor(b / 3)
    u.tDA.value = this.depths[Math.floor(a / 3)]; u.tDB.value = this.depths[Math.floor(b / 3)]
    u.uT.value = t; u.uHour.value = a % 3; u.uTime.value = time; u.uMove.value = calm ? 0 : 1; u.uPush.value = push
    u.uShift.value.copy(shift)
    air.mix(LOOKS[a], LOOKS[b], t)
  }
}

/** A few plane leaves on the Ramblas. The streets stay dry. */
export function streetWeather(hour: number) {
  const near = Math.max(0, 1 - Math.abs((hour % 9) - 6.6) / 1.1)
  return { snow: 0, motes: 0, rain: 0, leaves: Math.min(1, near * 1.4) * 0.35 }
}
