import { AdditiveBlending, BufferAttribute, DoubleSide, Group, InstancedBufferAttribute, InstancedBufferGeometry, Mesh, NormalBlending, ShaderMaterial, Vector3 } from 'three'
import { type Air, SUN } from './look'

const seeds = (n: number) => new Float32Array(n * 4).map((_, i) => { const s = Math.sin(i * 78.233 + 1.7) * 43758.5453; return s - Math.floor(s) })

function instanced(position: number[], index: number[], n: number) {
  const g = new InstancedBufferGeometry()
  g.setAttribute('position', new BufferAttribute(new Float32Array(position), 3))
  g.setIndex(index)
  g.setAttribute('seed', new InstancedBufferAttribute(seeds(n), 4))
  g.instanceCount = n
  return g
}
const QUAD: [number[], number[]] = [[-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], [0, 1, 2, 0, 2, 3]]

export interface Volume { near: number; far: number; spread: number; height: number; center: Vector3; density: number; scale: number }

/** Snow, rain, falling leaves and summer motes. One draw call each, moved on the GPU. */
export class Weather extends Group {
  private u
  private parts: { mesh: Mesh; key: 'snow' | 'rain' | 'leaves' | 'motes' }[] = []

  constructor(v: Volume, air: Air, leaf: { position: number[]; index: number[] }) {
    super()
    this.u = {
      uTime: { value: 0 }, uSnow: { value: 0 }, uRain: { value: 0 }, uLeaves: { value: 0 }, uMotes: { value: 0 }, uWind: { value: 1 },
      uAspect: { value: 1.6 }, uC: { value: v.center }, uBox: { value: new Vector3(v.near, v.far, v.height) }, uSpread: { value: v.spread }, uScale: { value: v.scale },
      uSun: { value: air.sun }, uAmbient: { value: air.ambient }, uSunDir: { value: SUN },
      uLeafA: { value: air.leafA }, uLeafB: { value: air.leafB }, uMatch: { value: 0 },
    }
    // a slice of the view cone: depth picks how wide the sheet of weather is
    const cone = /* glsl */ `
      attribute vec4 seed; uniform float uTime, uSnow, uRain, uLeaves, uMotes, uWind, uAspect, uSpread, uScale; uniform vec3 uC, uBox;
      vec3 place(vec4 s, float fall, out float d){
        d = mix(uBox.x, uBox.y, s.z * s.z * .7 + s.z * .3);
        float h = uBox.z * d; float y = fract(s.y - fall / h);
        return vec3(uC.x + (s.x * 2. - 1.) * d * uSpread * uAspect, uC.y + (y - .5) * h, uC.z - d);
      }`
    const make = (key: 'snow' | 'rain' | 'leaves' | 'motes', n: number, geo: [number[], number[]], vs: string, fs: string, blending: typeof NormalBlending | typeof AdditiveBlending = NormalBlending) => {
      const mesh = new Mesh(instanced(...geo, Math.round(n * v.density)), new ShaderMaterial({
        transparent: true, depthWrite: false, side: DoubleSide, blending, uniforms: this.u, vertexShader: cone + vs, fragmentShader: fs,
      }))
      mesh.frustumCulled = false
      this.parts.push({ mesh, key })
      this.add(mesh)
      return mesh
    }

    make('snow', 1500, QUAD, /* glsl */ `
      varying vec2 vQ; varying float vA;
      void main(){
        float d; vec3 p = place(seed, uTime * (.34 + seed.w * .3) * uScale, d);
        p.x += (sin(uTime * (.4 + seed.w) + seed.x * 40.) * .10 + uTime * 0. + uWind * .06 * sin(uTime * .3 + p.y)) * uScale;
        vQ = position.xy; float r = (.0045 + seed.w * seed.w * .008) * uScale;
        vA = step(seed.w * .9 + seed.x * .1, uSnow) * smoothstep(uBox.x, uBox.x * 1.5, d) * .92;
        vec4 mv = viewMatrix * vec4(p, 1.); mv.xy += position.xy * r; gl_Position = projectionMatrix * mv;
      }`, /* glsl */ `varying vec2 vQ; varying float vA; void main(){ float r = length(vQ); gl_FragColor = vec4(vec3(.97, .98, 1.), vA * smoothstep(1., .25, r)); }`)

    make('rain', 1300, QUAD, /* glsl */ `
      varying vec2 vQ; varying float vA;
      void main(){
        float d; vec3 p = place(seed, uTime * (6.2 + seed.w * 1.8) * uScale, d);
        float len = (.10 + seed.w * .09) * uScale; p += vec3(.10, 1., 0.) * position.y * len; vQ = position.xy;
        vA = step(seed.w * .8 + seed.x * .2, uRain) * smoothstep(uBox.x, uBox.x * 1.6, d);
        vec4 mv = viewMatrix * vec4(p, 1.); mv.x += position.x * .0016 * uScale * (.6 + d * .22 / uScale); gl_Position = projectionMatrix * mv;
      }`, /* glsl */ `varying vec2 vQ; varying float vA; void main(){ gl_FragColor = vec4(.90, .95, .98, vA * .34 * (1. - abs(vQ.x)) * smoothstep(1., .1, abs(vQ.y))); }`)

    make('motes', 150, QUAD, /* glsl */ `
      varying vec2 vQ; varying float vA; uniform vec3 uSunDir;
      void main(){
        float d; vec3 p = place(seed, -uTime * .02 * uScale, d);
        p += vec3(sin(uTime * .3 + seed.x * 30.), cos(uTime * .23 + seed.w * 30.), 0.) * .09 * uScale;
        vQ = position.xy; vec3 v = normalize(p - cameraPosition);
        vA = uMotes * (.25 + .75 * pow(max(dot(v, uSunDir), 0.), 6.)) * (.5 + .5 * sin(uTime * (.8 + seed.w) + seed.y * 30.));
        vec4 mv = viewMatrix * vec4(p, 1.); mv.xy += position.xy * (.003 + seed.w * .005) * uScale; gl_Position = projectionMatrix * mv;
      }`, /* glsl */ `varying vec2 vQ; varying float vA; uniform vec3 uSun; void main(){ gl_FragColor = vec4(uSun, vA * .8 * smoothstep(1., .0, length(vQ))); }`, AdditiveBlending)

    const leaves = make('leaves', 110, [leaf.position, leaf.index], /* glsl */ `
      varying float vR, vL; uniform vec3 uSunDir;
      void main(){
        float d; float sp = .32 + seed.w * .25; vec3 p = place(seed, uTime * sp * uScale, d);
        float a = uTime * (1.1 + seed.x) + seed.y * 30.;
        p.x += (sin(a) * .16 + uWind * .1) * uScale; p.z += cos(a * .8) * .08 * uScale;
        float cx = cos(a * 1.3), sx = sin(a * 1.3), cz = cos(sin(a) * 1.4 + seed.w * 6.), sz = sin(sin(a) * 1.4 + seed.w * 6.);
        vec3 q = vec3(position.x, position.y - .5, position.z) * (.055 + seed.w * .04) * uScale * step(seed.w * .7 + seed.x * .3, uLeaves);
        q = vec3(cz * q.x - sz * q.y, sz * q.x + cz * q.y, q.z); q = vec3(q.x, cx * q.y - sx * q.z, sx * q.y + cx * q.z);
        vec3 n = vec3(0., -sx, cx); vR = seed.w; vL = .5 + .5 * abs(dot(n, uSunDir));
        gl_Position = projectionMatrix * viewMatrix * vec4(p + q, 1.);
      }`, /* glsl */ `varying float vR, vL; uniform vec3 uSun, uAmbient, uLeafA, uLeafB; uniform float uMatch; void main(){
        vec3 b = vR < .4 ? mix(vec3(.55, .17, .05), vec3(.78, .32, .07), vR * 2.5) : mix(vec3(.84, .48, .1), vec3(.88, .68, .2), (vR - .4) * 1.6);
        gl_FragColor = vec4(mix(b * (uAmbient * .4 + uSun * vL * .75), mix(uLeafA, uLeafB, vR) * (.55 + .5 * vL), uMatch), 1.); }`)
    ;(leaves.material as ShaderMaterial).depthWrite = true
  }

  /** Falling leaves take the colour of the trees in view instead of autumn oak. */
  matchTrees(on: boolean) { this.u.uMatch.value = on ? 1 : 0 }

  resize(aspect: number) { this.u.uAspect.value = Math.max(aspect, 0.8) }

  update(w: { snow: number; rain: number; leaves: number; motes: number }, time: number, wind: number) {
    this.u.uTime.value = time
    this.u.uWind.value = wind
    this.u.uSnow.value = w.snow
    this.u.uRain.value = w.rain
    this.u.uLeaves.value = w.leaves
    this.u.uMotes.value = w.motes
    for (const p of this.parts) p.mesh.visible = w[p.key] > 0.01
  }
}
