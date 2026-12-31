import {
  CanvasTexture, Color, DirectionalLight, DoubleSide, FrontSide, Group, LinearSRGBColorSpace, Mesh, MeshPhysicalMaterial, MeshStandardMaterial,
  type Object3D, RepeatWrapping, ShaderMaterial, type Texture, Vector2, Vector3,
} from 'three'
import { NOISE } from './glsl'
import type { Theme } from '../timeline'
import type { Air } from './look'

/** Centre of the finder glass in model space (glTF Y-up; the rear faces -Z). */
const FINDER = new Vector3(0.04, 0.385, -0.33)
/** exposure shown on the rear screen */
const OSD: Record<string, string> = { Summer: '1/250   f/4', Fall: '1/125   f/4', Winter: '1/200   f/8', Spring: '1/60   f/4', day: '1/2   f/22', sunset: '1 s   f/16', night: '4 s   f/11', Dunk: '1/1000   f/2.8', Wedding: '1/500   f/2', Race: '1/60   f/11' }
const damp = (a: number, b: number, k: number) => a + (b - a) * k

/** The camera: PBR body with live weathering, and two working screens. */
export class Dslr extends Group {
  private body = new Group()
  private frost = { uSettled: { value: 0 }, uDamp: { value: 0 } }
  private finder: ShaderMaterial
  private screen: ShaderMaterial
  private key = new DirectionalLight(0xffffff, 3)
  private fill = new DirectionalLight(0xfff6ea, 0.9)
  private osd: CanvasTexture
  private osdLabel = ''
  private rings: Partial<Record<Theme, Object3D>> = {}
  private from = new Vector3()
  private eye = new Vector3()

  constructor(model: Object3D, leather: Texture, scene: Texture, private air: Air) {
    super()
    leather.wrapS = leather.wrapT = RepeatWrapping
    leather.colorSpace = LinearSRGBColorSpace
    leather.anisotropy = 8 // the grip is seen at a steep angle

    const cv = document.createElement('canvas')
    cv.width = 768; cv.height = 512
    this.osd = new CanvasTexture(cv)

    const live = (fragment: string, extra = {}) => new ShaderMaterial({
      side: DoubleSide,
      uniforms: { tScene: { value: scene }, uRes: { value: new Vector2(1, 1) }, uMix: { value: 0 }, uAspect: { value: 1.6 }, ...extra },
      vertexShader: /* glsl */ `varying vec2 vUv; varying vec3 vN, vV; void main(){ vUv = vec2(uv.x, 1. - uv.y); vec4 mv = modelViewMatrix * vec4(position, 1.); vN = normalMatrix * normal; vV = -mv.xyz; gl_Position = projectionMatrix * mv; }`,
      fragmentShader: /* glsl */ `varying vec2 vUv; varying vec3 vN, vV; uniform sampler2D tScene; uniform vec2 uRes; uniform float uMix, uAspect;
        vec2 cover(vec2 uv, float box){ vec2 s = vec2(min(1., box / uAspect), min(1., uAspect / box)); return (uv - .5) * s + .5; }
        ${fragment}`,
    })
    // The finder shows the whole scene in miniature, then hands over to the exact
    // screen pixels as the eye arrives, so leaving the camera has no visible cut.
    this.finder = live(/* glsl */ `
      void main(){
        vec2 screen = gl_FragCoord.xy / uRes;
        vec2 uv = mix(cover(vUv, 1.42), screen, uMix);
        vec3 c = texture2D(tScene, uv).rgb;
        vec2 e = abs(vUv - .5) * 2.; float edge = max(e.x, e.y);
        c *= mix(1. - smoothstep(.62, 1.05, edge) * .85, 1., uMix);
        gl_FragColor = vec4(c * mix(.88, 1., uMix), 1.);
      }`)
    this.screen = live(/* glsl */ `
      uniform sampler2D tOsd;
      void main(){
        vec3 c = texture2D(tScene, cover(vUv, 1.5)).rgb;
        vec4 o = texture2D(tOsd, vUv); c = mix(c, o.rgb, o.a);
        float facing = max(dot(normalize(vN), normalize(vV)), dot(-normalize(vN), normalize(vV)));
        c *= mix(.45, .97, smoothstep(.1, .8, facing));
        gl_FragColor = vec4(c + pow(1. - facing, 3.) * .25, 1.);
      }`, { tOsd: { value: this.osd } })

    model.traverse((o) => {
      const m = o as Mesh
      if (!m.isMesh) return
      const src = m.material as MeshStandardMaterial
      const ring = /ring_(seasons|cities|action)/.exec(m.name)
      if (ring) this.rings[ring[1] as Theme] = m
      if (src.name === 'finder') { m.material = this.finder; return }
      if (src.name === 'screen') { m.material = this.screen; return }
      if (src.name === 'glass') {
        m.material = new MeshPhysicalMaterial({
          color: 0x07130f, roughness: 0.015, metalness: 0, transparent: true, opacity: 0.34, depthWrite: false,
          iridescence: 1, iridescenceIOR: 1.75, iridescenceThicknessMaximum: 380, specularIntensity: 1, envMapIntensity: 3.2,
        })
        m.renderOrder = 3
        return
      }
      const mat = new MeshPhysicalMaterial({ color: src.color, roughness: src.roughness, metalness: src.metalness, side: src.name === 'body' || src.name === 'leather' ? FrontSide : DoubleSide })
      if (src.name === 'leather') { mat.normalMap = leather; mat.normalScale = new Vector2(1.5, 1.5) }
      if (src.name === 'lcd') { mat.clearcoat = 1; mat.clearcoatRoughness = 0.03 }
      if (src.name !== 'dark') this.weather(mat, src.name === 'body', /^(body|metal|button|ring_)/.test(src.name))
      m.material = mat
    })
    this.body.add(model)
    this.key.position.set(3.4, 4.2, -2.2)
    this.fill.position.set(-3, 1.5, 4)
    this.add(this.body, this.key, this.fill)
  }

  /** Snow that settles on upward faces, rain that beads, a fine moulded grain, and corners polished by use. */
  private weather(mat: MeshPhysicalMaterial, grain: boolean, worn: boolean) {
    mat.onBeforeCompile = (s) => {
      Object.assign(s.uniforms, this.frost)
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vUp, vObj, vFace;')
        .replace('#include <beginnormal_vertex>', '#include <beginnormal_vertex>\nvUp = normalize(mat3(modelMatrix) * normal); vObj = position; vFace = normal;')
      s.fragmentShader = s.fragmentShader
        .replace('#include <common>', `#include <common>\nvarying vec3 vUp, vObj, vFace; uniform float uSettled, uDamp;\n${NOISE}`)
        .replace('#include <roughnessmap_fragment>', /* glsl */ `#include <roughnessmap_fragment>
          vec3 face = abs(vFace); // project along the facing axis, so the grain never stretches
          vec2 skin = face.x > max(face.y, face.z) ? vObj.yz : face.y > face.z ? vObj.zx + 7. : vObj.xy + 3.;
          float lump = vnoise(vObj.xz * 26.) * .5 + vnoise(vObj.xz * 70. + vObj.y * 30.) * .3;
          float flake = vnoise(skin * 170.);
          float snow = smoothstep(.62 - uSettled * .25, .86 - uSettled * .25, vUp.y + lump * .5 - .22) * step(.02, uSettled) * uSettled;
          snow = max(snow, step(.93, flake) * uSettled * .5);
          float handled = vnoise(skin * 9.) * .6 + vnoise(skin * 31.) * .4;
          roughnessFactor *= mix(.9, 1.1, handled);
          ${worn ? `float bend = length(fwidth(normalize(vNormal))) / max(length(fwidth(vObj)), 1e-5);
          float wear = smoothstep(9., 40., bend) * smoothstep(.36, .62, vnoise(skin * 24.) * .65 + vnoise(skin * 90.) * .35);
          diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.20, .19, .175), wear * .4);
          roughnessFactor = mix(roughnessFactor, .3, wear * .7);` : ''}
          float bead = smoothstep(.74, .82, vnoise(skin * 92.)) * uDamp * .6;
          diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.86, .90, .95), clamp(snow, 0., 1.));
          roughnessFactor = mix(mix(roughnessFactor, roughnessFactor * .55, uDamp), .06, bead);
          roughnessFactor = mix(roughnessFactor, .92, clamp(snow, 0., 1.));`)
        .replace('#include <normal_fragment_maps>', /* glsl */ `#include <normal_fragment_maps>
          vec2 gp = skin * ${grain ? '150.' : '60.'};
          float g0 = vnoise(gp) + vnoise(gp * 2.3) * .5, g1 = vnoise(gp + vec2(.6, 0.)) + vnoise(gp * 2.3 + vec2(.6, 0.)) * .5, g2 = vnoise(gp + vec2(0., .6)) + vnoise(gp * 2.3 + vec2(0., .6)) * .5;
          normal = normalize(normal + vec3(g1 - g0, g2 - g0, 0.) * (${grain ? '.10' : '.0'} + bead * .9 + snow * .5));`)
    }
  }

  /** The front ring is engraved with the four seasons, the three cities or the three moments. */
  engrave(theme: Theme) {
    for (const [t, ring] of Object.entries(this.rings)) ring.visible = t === theme
  }

  private drawOsd(label: string) {
    if (label === this.osdLabel) return
    this.osdLabel = label
    const cv = this.osd.image as HTMLCanvasElement
    const g = cv.getContext('2d')!
    g.clearRect(0, 0, 768, 512)
    g.fillStyle = 'rgba(8,10,8,.62)'
    g.fillRect(0, 440, 768, 72)
    g.fillStyle = '#f3f5ee'
    g.font = '500 32px "Archivo Variable", sans-serif'
    g.textBaseline = 'middle'
    g.fillText(label, 28, 477)
    g.textAlign = 'right'
    g.fillText(OSD[label] ?? OSD[label.split(', ')[1]] ?? '1/60   f/4', 740, 477)
    g.textAlign = 'left'
    g.strokeStyle = '#f3f5ee'; g.lineWidth = 3
    for (const [x, y, dx, dy] of [[314, 176, 1, 1], [454, 176, -1, 1], [314, 276, 1, -1], [454, 276, -1, -1]]) {
      g.beginPath(); g.moveTo(x + dx * 26, y); g.lineTo(x, y); g.lineTo(x, y + dy * 26); g.stroke()
    }
    this.osd.needsUpdate = true
  }

  resize(res: Vector2, aspect: number) {
    for (const m of [this.finder, this.screen]) { m.uniforms.uRes.value.copy(res); m.uniforms.uAspect.value = aspect }
  }

  /**
   * @param cameraZ distance of the fixed viewer from the origin
   * @param look pointer, -1..1
   */
  update(turn: number, zoom: number, time: number, look: Vector2, cameraZ: number, aspect: number, settled: number, wet: number, label: string, calm: boolean) {
    this.visible = zoom < 0.999
    if (!this.visible) return
    this.drawOsd(label)
    this.frost.uSettled.value = settled
    this.frost.uDamp.value = wet

    const hold = 1 - Math.min(1, zoom * 2.4)
    const narrow = aspect < 0.9
    const bob = calm ? 0 : Math.sin(time * 0.8) * 0.018 * hold
    const side = Math.sin(turn)
    this.body.rotation.set(0.10 * Math.cos(turn) * hold + look.y * 0.07 * hold, turn + look.x * 0.16 * hold, side * 0.05 * hold)
    this.body.updateMatrix()

    // resting place on the right, so the scene has the rest of the frame; the zoom brings it to the centre
    const size = narrow ? 0.56 : 1
    this.from.set(narrow ? 0.22 : Math.min(1.3, 0.73 * aspect), (narrow ? 0.3 : 0.12) + bob, 0)
    this.eye.copy(FINDER).applyEuler(this.body.rotation)
    // where the body must sit for the finder to fill the view
    const stop = aspect > 1.42 ? 0.24 / aspect * 1.42 : 0.24
    const z = cameraZ - stop
    const lock = Math.min(1, zoom * 3.2)
    const centre = lock * lock * (3 - 2 * lock)
    const grow = damp(size, 1, centre)
    this.body.scale.setScalar(grow)
    this.body.position.set(
      damp(this.from.x, -this.eye.x, centre),
      damp(this.from.y, -this.eye.y, centre),
      damp(this.from.z, z - this.eye.z, zoom),
    )
    const m = Math.min(1, Math.max(0, (zoom - 0.86) / 0.12))
    this.finder.uniforms.uMix.value = m * m * (3 - 2 * m)

    const sun = this.air.sun
    this.key.color.copy(sun as Color)
    this.key.intensity = this.air.key
    this.fill.intensity = 0.5 + this.air.env * 0.6
  }
}
