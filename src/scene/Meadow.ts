import { BufferAttribute, BufferGeometry, DoubleSide, InstancedBufferAttribute, InstancedBufferGeometry, Mesh, ShaderMaterial } from 'three'
import { FOLIAGE, WIND } from './glsl'
import { type Air, SUN } from './look'

/** Tiny builder: triangles with a colour and a "bloom" flag that only summer opens. */
class Builder {
  p: number[] = []; c: number[] = []; b: number[] = []; i: number[] = []
  vert(x: number, y: number, z: number, col: number[], bloom = 0) { this.p.push(x, y, z); this.c.push(...col); this.b.push(bloom); return this.p.length / 3 - 1 }
  quad(a: number, b: number, c: number, d: number) { this.i.push(a, b, c, a, c, d) }
  strip(pts: [number, number, number, number][], col: number[], dir = 0) {
    let last: number[] | null = null
    for (const [x, y, z, w] of pts) {
      const dx = Math.cos(dir) * w, dz = Math.sin(dir) * w
      const row = [this.vert(x - dx, y, z - dz, col), this.vert(x + dx, y, z + dz, col)]
      if (last) this.quad(last[0], last[1], row[1], row[0])
      last = row
    }
  }
  geometry(rows: Float32Array, count: number) {
    const g = new InstancedBufferGeometry()
    g.setAttribute('position', new BufferAttribute(new Float32Array(this.p), 3))
    g.setAttribute('color', new BufferAttribute(new Float32Array(this.c), 3))
    g.setAttribute('bloom', new BufferAttribute(new Float32Array(this.b), 1))
    g.setIndex(this.i)
    const t = new BufferGeometry(); t.setAttribute('position', g.getAttribute('position')); t.setIndex(this.i); t.computeVertexNormals()
    g.setAttribute('normal', t.getAttribute('normal'))
    g.setAttribute('iPlace', new InstancedBufferAttribute(rows, 4))
    g.instanceCount = count
    return g
  }
}

const STEM = [0.2, 0.32, 0.09]
const stalk = (b: Builder, h: number, bend: number) => {
  const pts = (w: number): [number, number, number, number][] => [0, 0.35, 0.7, 1].map((t) => [bend * t * t, h * t, 0, w * (1 - t * 0.4)])
  b.strip(pts(0.0022), STEM, 0); b.strip(pts(0.0022), STEM, Math.PI / 2)
}

function flower(b: Builder, h: number, petals: number, r: number, width: number, cup: number, col: number[], tip: number[], heart: number[], heartR: number) {
  const bend = 0.05
  stalk(b, h, bend)
  for (let k = 0; k < 3; k++) { // stem leaves
    const a = k * 2.3, y = h * (0.2 + k * 0.17)
    b.strip([[bend * 0.1, y, 0, 0.004], [Math.cos(a) * 0.05, y + 0.05, Math.sin(a) * 0.05, 0.007], [Math.cos(a) * 0.1, y + 0.06, Math.sin(a) * 0.1, 0.0006]], STEM, a + 1.57)
  }
  const P = (a: number, q: number, y: number) => [bend + Math.cos(a) * q * r, h + y * r + Math.sin(a) * q * r * 0.35, Math.sin(a) * q * r * 0.94] as const
  for (let k = 0; k < petals; k++) {
    const a = (k / petals) * Math.PI * 2 + (k % 2) * 0.05, w = width
    const v = [P(a, 0.12, 0), P(a - w, 0.62, cup * 0.6), P(a - w * 0.55, 0.97, cup), P(a, 0.93, cup * 0.96), P(a + w * 0.55, 0.97, cup), P(a + w, 0.62, cup * 0.6)]
      .map((q, n) => b.vert(q[0], q[1], q[2], n > 1 && n < 5 ? tip : col, 1))
    b.quad(v[0], v[1], v[2], v[3]); b.quad(v[0], v[3], v[4], v[5])
  }
  const c = b.vert(...P(0, 0, heartR * 0.7), heart, 1)
  const ring = Array.from({ length: 9 }, (_, k) => b.vert(...P((k / 8) * Math.PI * 2, heartR, 0.05), heart, 1))
  for (let k = 0; k < 8; k++) b.i.push(c, ring[k + 1], ring[k])
}

const rand = (seed: number) => () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647 }

/** Live flowers and seeding grass along the bottom edge, close enough to touch. */
export class Meadow {
  static build(air: Air) {
    const uniforms = {
      uTime: { value: 0 }, uWind: { value: 1 }, uYear: { value: 0 }, uSnow: { value: 0 }, uSpread: { value: 1 },
      uSunDir: { value: SUN }, uSun: { value: air.sun }, uAmbient: { value: air.ambient }, uLight: { value: 1 },
    }
    const material = new ShaderMaterial({
      side: DoubleSide,
      uniforms,
      vertexShader: /* glsl */ `
        attribute vec4 iPlace; attribute vec3 color; attribute float bloom; uniform float uYear, uSpread;
        varying vec3 vN, vP, vC; varying float vB, vH; ${WIND}
        void main(){
          float rnd = fract(iPlace.w * 91.7);
          float c = cos(iPlace.w * 6.283), s = sin(iPlace.w * 6.283); mat3 r = mat3(c, 0., -s, 0., 1., 0., s, 0., c);
          float open = 1. - smoothstep(.25 + rnd * .3, .6 + rnd * .3, uYear) + smoothstep(3.35 + rnd * .3, 3.7 + rnd * .3, uYear);
          float down = smoothstep(1.35, 1.9, uYear) * (1. - smoothstep(2.6, 3.3, uYear));
          vec3 p = position;
          float top = max(position.y, .0);
          if(bloom > .5) p = mix(vec3(.05, position.y - .012, 0.), p, open);
          p.y *= mix(1., bloom > .5 || rnd > .4 ? .35 : .62, down) * iPlace.z;
          p = r * p;
          vec3 w = vec3(iPlace.x * uSpread, 0., iPlace.y) + p;
          float g = gust(w) ; float k = top * top;
          w.x += g * .17 * k + sin(uTime * 2.3 + rnd * 20.) * .012 * k * uWind; w.z += g * .05 * k; w.y -= g * g * .03 * k;
          vN = normalize(r * normal); vP = w; vC = color; vB = bloom * step(.02, open); vH = top;
          gl_Position = projectionMatrix * viewMatrix * vec4(w, 1.);
        }`,
      fragmentShader: /* glsl */ `
        varying vec3 vN, vP, vC; varying float vB, vH; uniform float uYear, uSnow; ${FOLIAGE}
        void main(){
          float dry = smoothstep(.5, 1.1, uYear) * (1. - smoothstep(2.5, 3.1, uYear));
          vec3 base = mix(vC, mix(vec3(.62, .47, .24), vC * .5 + .12, vB * .3), dry);
          base = mix(base, vec3(.9, .93, .96), uSnow * .45 * smoothstep(.2, .6, vH));
          vec3 c = foliage(base, normalize(vN), normalize(cameraPosition - vP), mix(.35, 1., smoothstep(.1, .55, vH)));
          c += base * vB * .28;
          gl_FragColor = vec4(c, 1.);
        }`,
    })

    const r = rand(77)
    const place = (n: number, near: number, far: number, lo: number, hi: number) => {
      const a = new Float32Array(n * 4)
      for (let i = 0; i < n; i++) {
        const z = near + (far - near) * r()
        // thin out the middle so the camera and the name stay readable
        let x = r() * 2 - 1
        if (Math.abs(x) < 0.45 && r() < 0.6) x = Math.sign(x || 1) * (0.45 + r() * 0.55)
        a.set([x * z * 0.78, -z, lo + (hi - lo) * r(), r()], i * 4)
      }
      return a
    }
    const grass = new Builder()
    for (let k = 0; k < 9; k++) {
      const a = k * 2.4, lean = 0.12 + (k % 4) * 0.07, h = 0.42 + ((k * 37) % 10) * 0.045, ox = Math.cos(a * 1.7) * 0.05, oz = Math.sin(a * 1.7) * 0.05
      const col = k % 3 ? [0.33, 0.45, 0.14] : [0.62, 0.58, 0.3]
      const head = k % 3 === 0
      grass.strip([0, 0.3, 0.6, 0.82, 1].map((t) => [ox + Math.cos(a) * lean * t * t, h * (head ? 1.35 : 1) * t, oz + Math.sin(a) * lean * t * t,
        head ? (t > 0.75 ? 0.0055 * (t < 1 ? 1 : 0.2) : 0.0012) : 0.0032 * (1 - t * t) + 0.0003]), col, a + 1.57)
    }
    const daisy = new Builder(); flower(daisy, 0.62, 17, 0.034, 0.17, 0.06, [0.93, 0.93, 0.9], [0.98, 0.98, 0.95], [0.93, 0.66, 0.08], 0.34)
    const poppy = new Builder(); flower(poppy, 0.66, 5, 0.045, 0.72, 0.5, [0.62, 0.07, 0.04], [0.88, 0.14, 0.07], [0.09, 0.08, 0.06], 0.24)
    const corn = new Builder(); flower(corn, 0.64, 11, 0.032, 0.2, 0.34, [0.24, 0.24, 0.78], [0.35, 0.42, 0.93], [0.3, 0.12, 0.5], 0.3)
    const specs: [Builder, Float32Array][] = [
      [grass, place(420, 1.5, 4.6, 0.75, 1.3)], [daisy, place(70, 1.7, 4.4, 0.85, 1.3)], [poppy, place(34, 1.7, 4.4, 0.85, 1.3)], [corn, place(46, 1.7, 4.4, 0.85, 1.3)],
    ]
    const meshes = specs.map(([b, rows]) => { const m = new Mesh(b.geometry(rows, rows.length / 4), material); m.frustumCulled = false; return m })
    return { meshes, uniforms }
  }
}
