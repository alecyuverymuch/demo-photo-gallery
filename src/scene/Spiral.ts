import { DoubleSide, Group, LinearFilter, LinearMipmapLinearFilter, Mesh, PlaneGeometry, type Camera, Raycaster, ShaderMaterial, type Texture, type Vector2, Vector3 } from 'three'
import type { Photo } from '../data'
import { dwell } from '../timeline'
import type { Air } from './look'

const RADIUS = 2.55
const TURN = (Math.PI * 2) / 8.5
const RISE = 0.43
const smooth = (x: number) => { const v = Math.min(1, Math.max(0, x)); return v * v * (3 - 2 * v) }

/** The portfolio, wound on a helix. Whichever print faces you is in focus. */
export class Spiral extends Group {
  readonly prints: Mesh<PlaneGeometry, ShaderMaterial>[]
  private helix = new Group()
  private ray = new Raycaster()
  private hover: number[]
  private corner = new Vector3()

  constructor(photos: Photo[], textures: Texture[], air: Air) {
    super()
    this.hover = photos.map(() => 0)
    this.prints = photos.map((p, i) => {
      const t = textures[i]
      t.minFilter = LinearMipmapLinearFilter
      t.magFilter = LinearFilter
      t.anisotropy = 8
      const [w, h] = p.portrait ? [0.98, 1.225] : [1.62, 1.08]
      const mesh = new Mesh(new PlaneGeometry(w, h, 24, 1), new ShaderMaterial({
        side: DoubleSide,
        transparent: true,
        uniforms: {
          tMap: { value: t }, uBlur: { value: 0 }, uFog: { value: air.fog }, uFar: { value: 0 }, uAlpha: { value: 0 },
          uFlat: { value: 0 }, uHover: { value: 0 }, uSize: { value: [w, h] }, uSun: { value: air.sun },
        },
        vertexShader: /* glsl */ `
          uniform float uFlat; varying vec2 vUv; varying vec3 vN, vV;
          void main(){
            vUv = uv; vec3 p = position;
            float a = p.x / ${RADIUS.toFixed(2)}; vec3 c = vec3(sin(a) * ${RADIUS.toFixed(2)}, p.y, (cos(a) - 1.) * ${RADIUS.toFixed(2)});
            p = mix(c, p, uFlat);
            vec4 mv = modelViewMatrix * vec4(p, 1.); vN = normalMatrix * mix(vec3(sin(a), 0., cos(a)), vec3(0., 0., 1.), uFlat); vV = -mv.xyz;
            gl_Position = projectionMatrix * mv;
          }`,
        fragmentShader: /* glsl */ `
          uniform sampler2D tMap; uniform float uBlur, uFar, uAlpha, uHover; uniform vec3 uFog, uSun; uniform vec2 uSize;
          varying vec2 vUv; varying vec3 vN, vV;
          void main(){
            vec3 n = normalize(vN), v = normalize(vV); float face = dot(n, v);
            vec3 c;
            if(uBlur < .05) c = texture2D(tMap, vUv).rgb;
            else {
              float r = uBlur * .010; c = vec3(0.); float a = 0.;
              for(int i = 0; i < 10; i++){ float q = sqrt((float(i) + .5) / 10.); a += 2.39996; c += texture2D(tMap, vUv + vec2(cos(a), sin(a) * uSize.x / uSize.y) * q * r, uBlur * 1.6).rgb; }
              c /= 10.;
            }
            float sheen = pow(1. - abs(face), 4.);
            if(face < 0.) c = mix(vec3(dot(c, vec3(.33))), c, .7) * .5 * mix(vec3(1.), uSun, .5);   // back of the print, light through paper
            c += sheen * uSun * .25;
            c = mix(c, uFog, uFar * .22);
            c *= 1. + uHover * .07;
            gl_FragColor = vec4(c, uAlpha);
          }`,
      }))
      mesh.userData.index = i
      mesh.rotation.order = 'YXZ'
      this.helix.add(mesh)
      return mesh
    })
    this.add(this.helix)
  }

  pick(pointer: Vector2, camera: Camera): number | null {
    if (!this.visible) return null
    this.ray.setFromCamera(pointer, camera)
    const hit = this.ray.intersectObjects(this.prints, false)[0]
    return hit ? (hit.object.userData.index as number) : null
  }

  /** Screen rectangle of a print, in CSS pixels, for the viewfinder brackets and the enlargement. */
  rect(i: number, camera: Camera, width: number, height: number) {
    const m = this.prints[i]
    const { width: w, height: h } = m.geometry.parameters
    let l = Infinity, t = Infinity, r = -Infinity, b = -Infinity
    for (const sx of [-1, 1]) for (const sy of [-1, 1]) {
      const a = w / 2 / RADIUS
      this.corner.set(sx * Math.sin(a) * RADIUS, (sy * h) / 2, (Math.cos(a) - 1) * RADIUS)
      m.localToWorld(this.corner).project(camera)
      const x = (this.corner.x * 0.5 + 0.5) * width, y = (0.5 - this.corner.y * 0.5) * height
      l = Math.min(l, x); r = Math.max(r, x); t = Math.min(t, y); b = Math.max(b, y)
    }
    return { left: l, top: t, width: r - l, height: b - t }
  }

  update(index: number, spiral: number, outro: number, aspect: number, cameraZ: number, hovered: number | null, look: Vector2, dt: number) {
    this.visible = spiral > 0.001 && outro < 0.995
    if (!this.visible) return
    const at = dwell(index, 0.34)
    const narrow = aspect < 0.9
    // closer on wide screens, further on phones so a print never overflows
    const reach = narrow ? Math.max(4.5, 2.12 / (0.4986 * aspect)) : 4.35
    this.position.set(0, narrow ? 0.1 : 0.03, cameraZ - reach - RADIUS)
    const unwound = 1 - spiral
    this.helix.rotation.set(look.y * 0.03, -at * TURN + look.x * 0.09 - unwound * 3.4 - outro * 1.6, 0)
    this.helix.position.y = at * RISE - unwound * 2.4 + outro * 4.2

    this.prints.forEach((m, i) => {
      const near = 1 - Math.min(1, Math.abs(i - at))
      const f = smooth(near)
      this.hover[i] += ((hovered === i ? 1 : 0) - this.hover[i]) * Math.min(1, dt * 10)
      const hv = this.hover[i]
      const a = i * TURN
      const r = RADIUS * (1 + unwound * 1.1) + f * 0.16 + hv * 0.12
      m.position.set(Math.sin(a) * r, -i * RISE, Math.cos(a) * r)
      m.rotation.set(0, a - look.x * 0.09 * f, 0)
      const s = 0.86 + f * 0.24 + hv * 0.03 * (1 - f)
      m.scale.setScalar(s)
      const angle = Math.cos(a + this.helix.rotation.y) // 1 in front, -1 behind the axis
      const u = m.material.uniforms
      u.uBlur.value = (1 - f) * (1 - hv * 0.8) * (0.55 + (1 - angle) * 0.55)
      u.uFar.value = (1 - angle) / 2
      u.uHover.value = hv
      const y = m.position.y + this.helix.position.y
      u.uAlpha.value = smooth(spiral * 2.2 - Math.abs(i - at) * 0.09) * (1 - smooth((Math.abs(y) - 1.9) / 0.9)) * (1 - smooth(outro * 1.5 - 0.3))
      m.visible = u.uAlpha.value > 0.01
      m.renderOrder = 10 + Math.round((angle + 1) * 20)
    })
  }
}
