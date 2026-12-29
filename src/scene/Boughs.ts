import {
  BufferAttribute, BufferGeometry, DoubleSide, Group, InstancedBufferAttribute, InstancedBufferGeometry,
  InterleavedBufferAttribute, InstancedInterleavedBuffer, Mesh, RepeatWrapping, ShaderMaterial, type Texture,
} from 'three'
import { FOLIAGE, NOISE, WIND } from './glsl'
import { type Air, SUN } from './look'

type Range = [offset: number, length: number]
interface Bough { position: Range; normal: Range; uv: Range; index: Range; leaves: Range; count: number }
export interface BoughMeta { right: Bough; left: Bough; leaf: { position: number[]; index: number[] } }

/**
 * Two oak boughs with ten thousand individually modelled leaves. Each leaf has
 * its own day to turn, day to drop and day to grow back, all driven by scroll.
 */
export class Boughs extends Group {
  readonly uniforms
  private right = new Group()
  private left = new Group()

  constructor(meta: BoughMeta, bin: ArrayBuffer, bark: Texture, air: Air) {
    super()
    bark.wrapS = bark.wrapT = RepeatWrapping
    this.uniforms = {
      uTime: { value: 0 }, uWind: { value: 1 }, uYear: { value: 0 }, uSnow: { value: 0 }, uWet: { value: 0 },
      uSunDir: { value: SUN }, uSun: { value: air.sun }, uAmbient: { value: air.ambient }, uLight: { value: 1 },
      uFog: { value: air.fog }, tBark: { value: bark },
    }
    const sway = /* glsl */ `
      vec3 sway(vec3 p){
        float r = length(p); float g = gust(vec3(p.xy, 1.));
        return p + vec3(.018 * g, -.030 * g + .012 * sin(uTime * 1.3 + r * 2.), .02 * g) * r * r * .55;
      }`
    const wood = new ShaderMaterial({
      uniforms: this.uniforms,
      vertexShader: /* glsl */ `${WIND} ${sway} varying vec3 vN, vP; varying vec2 vUv;
        void main(){ vUv = uv; vN = normalize(mat3(modelMatrix) * normal); vec4 w = modelMatrix * vec4(sway(position), 1.); vP = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
      fragmentShader: /* glsl */ `varying vec3 vN, vP; varying vec2 vUv; uniform sampler2D tBark; uniform float uSnow, uWet;
        ${FOLIAGE} ${NOISE}
        void main(){
          vec3 n = normalize(vN), v = normalize(cameraPosition - vP);
          vec3 base = texture2D(tBark, vUv).rgb * mix(.62, .4, uWet);
          float snow = smoothstep(.25, .5, n.y + vnoise(vP.xz * 40.) * .35 - .1) * uSnow;
          base = mix(base, vec3(.93, .95, .98), snow);
          float rim = pow(1. - max(dot(n, v), 0.), 3.) * max(dot(-v, uSunDir), 0.);
          vec3 c = base * uAmbient * (.55 + .3 * n.y) + base * uSun * max(dot(n, uSunDir), 0.) * uLight + rim * uSun * uLight * .25;
          c += uWet * pow(max(n.y, 0.), 6.) * .08;
          gl_FragColor = vec4(c, 1.);
        }`,
    })
    const leaf = new ShaderMaterial({
      side: DoubleSide,
      uniforms: this.uniforms,
      vertexShader: /* glsl */ `
        attribute vec3 iPos, iDir, iNrm; attribute float iSize; attribute vec3 iRnd;
        uniform float uYear; varying vec3 vN, vP; varying float vTurn, vRnd, vFresh, vAo; varying vec2 vL;
        ${WIND} ${sway}
        mat3 axis(vec3 a, float t){ float c = cos(t), s = sin(t), o = 1. - c; return mat3(o*a.x*a.x+c,o*a.x*a.y+a.z*s,o*a.z*a.x-a.y*s,o*a.x*a.y-a.z*s,o*a.y*a.y+c,o*a.y*a.z+a.x*s,o*a.z*a.x+a.y*s,o*a.y*a.z-a.x*s,o*a.z*a.z+c); }
        void main(){
          float y = uYear;
          float turnAt = .35 + iRnd.x * .45, dropAt = 1.02 + iRnd.y * .72, growAt = 2.42 + iRnd.z * .36;
          vTurn = smoothstep(turnAt, turnAt + .28, y) * step(y, 2.3);
          float fall = clamp((y - dropAt) / .16, 0., 1.) * step(y, 2.3);
          float grown = smoothstep(growAt, growAt + .3, y);
          vFresh = grown * (1. - smoothstep(3.3, 3.95, y));
          float gone = step(1., fall) * step(y, 2.3);
          float size = iSize * .135 * (y < 2.3 ? 1. - gone : grown * mix(.8, 1., smoothstep(3.3, 3.95, y)));

          vec3 side = cross(iDir, iNrm);
          float fl = sin(uTime * (3. + iRnd.x * 3.) + iRnd.y * 40.) * .16 * uWind;
          mat3 m = axis(iDir, fl + fall * 9. * (iRnd.x - .3)) * mat3(side, iDir, iNrm);
          vec3 q = vec3(position.x, position.y, position.z) * size;
          vec3 local = m * q;
          vec3 p = sway(iPos) + local;
          float drop = fall * fall;
          p += vec3(sin(fall * 9. + iRnd.x * 6. + uTime * fall) * .18 * fall + fall * .25 * uWind, -drop * 3.4, cos(fall * 7. + iRnd.z * 6.) * .15 * fall);
          vRnd = iRnd.z; vL = position.xy;
          vAo = .55 + .45 * smoothstep(-.5, .5, iPos.y + iNrm.y * .2);
          vN = normalize(mat3(modelMatrix) * (m * normalize(vec3(position.x * 1.1, .15 * position.y, 1.))));
          vec4 w = modelMatrix * vec4(p, 1.); vP = w.xyz;
          gl_Position = projectionMatrix * viewMatrix * w;
        }`,
      fragmentShader: /* glsl */ `
        varying vec3 vN, vP; varying float vTurn, vRnd, vFresh, vAo; varying vec2 vL; uniform float uWet;
        ${FOLIAGE}
        void main(){
          vec3 green = mix(vec3(.24, .37, .08), vec3(.42, .55, .15), vRnd);
          vec3 fresh = mix(vec3(.38, .52, .15), vec3(.58, .68, .27), vRnd);
          vec3 autumn = vRnd < .34 ? mix(vec3(.50, .15, .05), vec3(.72, .27, .07), vRnd * 3.) : mix(vec3(.80, .45, .09), vec3(.86, .66, .18), (vRnd - .34) * 1.5);
          float edge = smoothstep(.02, .24, abs(vL.x)) * .5 + vL.y * .5;
          vec3 base = mix(green, fresh, vFresh);
          base = mix(base, autumn, smoothstep(edge * .6, edge * .6 + .4, vTurn));
          float vein = 1. - smoothstep(.0, .016, abs(vL.x)) * .75 - .25 * smoothstep(.0, .12, abs(fract((vL.y - abs(vL.x) * .8) * 7.) - .5));
          base *= .86 + vein * .28;
          vec3 v = normalize(cameraPosition - vP);
          vec3 c = foliage(base, normalize(vN), v, vAo * (.5 + .5 * fract(vRnd * 7.3)));
          c += uWet * pow(max(dot(reflect(-v, normalize(vN)), vec3(0., 1., 0.)), 0.), 8.) * .14;
          gl_FragColor = vec4(c, 1.);
        }`,
    })

    for (const side of ['right', 'left'] as const) {
      const b = meta[side]
      const g = new BufferGeometry()
      const f32 = (r: Range) => new Float32Array(bin, r[0], r[1])
      g.setAttribute('position', new BufferAttribute(f32(b.position), 3))
      g.setAttribute('normal', new BufferAttribute(f32(b.normal), 3))
      g.setAttribute('uv', new BufferAttribute(f32(b.uv), 2))
      g.setIndex(new BufferAttribute(new Uint32Array(bin, b.index[0], b.index[1]), 1))
      const lg = new InstancedBufferGeometry()
      lg.setAttribute('position', new BufferAttribute(new Float32Array(meta.leaf.position), 3))
      lg.setIndex(meta.leaf.index)
      const rows = new InstancedInterleavedBuffer(f32(b.leaves), 10)
      lg.setAttribute('iPos', new InterleavedBufferAttribute(rows, 3, 0))
      lg.setAttribute('iDir', new InterleavedBufferAttribute(rows, 3, 3))
      lg.setAttribute('iNrm', new InterleavedBufferAttribute(rows, 3, 6))
      lg.setAttribute('iSize', new InterleavedBufferAttribute(rows, 1, 9))
      const rnd = new Float32Array(b.count * 3).map((_, i) => { const s = Math.sin(i * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s) })
      lg.setAttribute('iRnd', new InstancedBufferAttribute(rnd, 3))
      lg.instanceCount = Math.round(b.count * (side === 'right' ? 0.6 : 0.7))
      const w = new Mesh(g, wood), l = new Mesh(lg, leaf)
      w.frustumCulled = l.frustumCulled = false
      const group = side === 'right' ? this.right : this.left
      group.add(w, l)
      this.add(group)
    }
  }

  /** Pin the boughs to the frame edges whatever the window shape. */
  resize(vfov: number, aspect: number) {
    const z = 3, hh = Math.tan((vfov * Math.PI) / 360) * z, hw = hh * aspect
    const s = Math.min(1, 0.45 + aspect * 0.32)
    this.right.scale.setScalar(s)
    this.right.position.set(hw + 0.12, 1.6 + hh * 0.92, -z)
    this.left.scale.setScalar(s * 0.95)
    this.left.position.set(-hw - 0.18, 1.6 + hh * 0.9, -z - 0.2)
  }

  update(year: number, time: number, wind: number, snow: number, wet: number, light: number, shift: number) {
    const u = this.uniforms
    u.uYear.value = ((year % 4) + 4) % 4
    u.uTime.value = time
    u.uWind.value = wind
    u.uSnow.value = snow
    u.uWet.value = wet
    u.uLight.value = light
    this.position.x = shift
  }
}
