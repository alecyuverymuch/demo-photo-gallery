import {
  LinearFilter, LinearMipmapLinearFilter, Mesh, NoColorSpace, PerspectiveCamera, PlaneGeometry, PMREMGenerator, Scene, ShaderMaterial,
  type Texture, UnsignedByteType, Vector2, Vector3, WebGLRenderer, WebGLRenderTarget, AgXToneMapping, type DataTexture,
} from 'three'
import type { GLTF } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { createTimeline, sceneYear, seasonAt, type Shot } from '../timeline'
import type { Season } from '../data'
import { Backdrop } from './Backdrop'
import { type BoughMeta, Boughs } from './Boughs'
import { Dslr } from './Dslr'
import { Air, weather } from './look'
import { Meadow } from './Meadow'
import { Spiral } from './Spiral'
import { Weather } from './Weather'

export interface Assets {
  plates: Texture[]; depth: Texture; bark: Texture; leather: Texture; photos: Texture[]
  env: DataTexture; dslr: GLTF; boughs: BoughMeta; boughsBin: ArrayBuffer
}
export interface Frame { shot: Shot; season: Season; snowy: boolean; focus: number; rect: { left: number; top: number; width: number; height: number } | null; hovered: number | null }

const CAMERA_Z = 6
const HALF_W = 18 / 26 // half width of the plate at unit distance

export class Engine {
  private renderer: WebGLRenderer
  private world = new Scene()
  private stage = new Scene()
  private worldCam = new PerspectiveCamera(42.6, 1, 0.1, 60)
  private stageCam = new PerspectiveCamera(28, 1, 0.01, 40)
  private target: WebGLRenderTarget
  private screen: ShaderMaterial
  private air = new Air()
  private backdrop: Backdrop
  private boughs: Boughs
  private meadow
  private dslr: Dslr
  private spiral: Spiral
  private far: Weather
  private near: Weather
  private tl = createTimeline()
  private size = new Vector2(1, 1)
  private pointer = new Vector2(0, 0)
  private look = new Vector2()
  private pointerOn = false
  private wanted = 0
  private current = 0
  private raf = 0
  private last = 0
  private time = 20
  private dpr = 1
  private slow = 0
  private hovered: number | null = null
  readonly calm: boolean

  constructor(private canvas: HTMLCanvasElement, a: Assets, private onFrame: (f: Frame) => void) {
    this.calm = matchMedia('(prefers-reduced-motion: reduce)').matches
    this.renderer = new WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' })
    this.renderer.autoClear = false
    this.renderer.toneMapping = AgXToneMapping
    this.renderer.toneMappingExposure = 1.25
    this.dpr = Math.min(devicePixelRatio, innerWidth < 700 ? 1.75 : 1.3)

    this.target = new WebGLRenderTarget(4, 4, { samples: 4, type: UnsignedByteType, generateMipmaps: true, minFilter: LinearMipmapLinearFilter, magFilter: LinearFilter })
    this.target.texture.colorSpace = NoColorSpace
    this.air.set(0)

    this.backdrop = new Backdrop(a.plates, a.depth, this.air)
    this.boughs = new Boughs(a.boughs, a.boughsBin, a.bark, this.air)
    this.meadow = Meadow.build(this.air)
    this.far = new Weather({ near: 2.2, far: 14, spread: 0.45, height: 0.85, center: new Vector3(0, 1.6, 0), density: 1, scale: 1 }, this.air, a.boughs.leaf)
    this.world.add(this.backdrop, this.boughs, ...this.meadow.meshes, this.far)
    this.worldCam.position.set(0, 1.6, 0)
    this.worldCam.rotation.x = (0.5 * Math.PI) / 180

    this.screen = new ShaderMaterial({
      depthTest: false, depthWrite: false,
      uniforms: { tScene: { value: this.target.texture }, uBlur: { value: 0 }, uRes: { value: this.size }, uShade: { value: 1 }, uSun: { value: this.air.sun }, uGlow: { value: 0 }, uSunAt: { value: new Vector2(0.757, 0.82) } },
      vertexShader: /* glsl */ `varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 1., 1.); }`,
      fragmentShader: /* glsl */ `varying vec2 vUv; uniform sampler2D tScene; uniform float uBlur, uShade, uGlow; uniform vec2 uRes, uSunAt; uniform vec3 uSun;
        void main(){
          vec3 c;
          if(uBlur < .02) c = texture2D(tScene, vUv).rgb;
          else { c = vec3(0.); float a = 0., t = 0.; for(int i = 0; i < 22; i++){ float q = sqrt((float(i) + .5) / 22.); a += 2.39996;
            vec3 s = textureLod(tScene, vUv + vec2(cos(a), sin(a)) * q * uBlur * .020 * vec2(uRes.y / uRes.x, 1.), uBlur * 2.4).rgb; float w = 1. + pow(dot(s, vec3(.333)), 4.) * 3.; c += s * w; t += w; } c /= t; }
          // the sun flares over the leaves in front of it, as it would in a lens
          vec2 sd = (vUv - uSunAt) * vec2(uRes.x / uRes.y, 1.); float r = length(sd), an = atan(sd.y, sd.x);
          float star = pow(abs(sin(an * 4. + .4)), 24.) * exp(-r * 11.) * .26;
          c = 1. - (1. - c) * (1. - clamp(uSun * uGlow * (exp(-r * 13.) * .85 + exp(-r * 3.6) * .34 + star), 0., 1.));
          vec2 e = vUv - .5; c *= 1. - dot(e, e) * .42;
          c *= 1. - smoothstep(.5, 0., vUv.y) * .5 * uShade;
          gl_FragColor = vec4(c, 1.);
        }`,
    })
    const quad = new Mesh(new PlaneGeometry(2, 2), this.screen)
    quad.frustumCulled = false
    quad.renderOrder = -10

    this.dslr = new Dslr(a.dslr.scene, a.leather, this.target.texture, this.air)
    this.spiral = new Spiral(a.photos, this.air)
    this.near = new Weather({ near: 1.6, far: 8, spread: 0.28, height: 0.56, center: new Vector3(0, 0, CAMERA_Z), density: 0.35, scale: 0.8 }, this.air, a.boughs.leaf)
    this.near.renderOrder = 60
    this.stage.add(quad, this.dslr, this.spiral, this.near)
    this.stageCam.position.z = CAMERA_Z
    const pm = new PMREMGenerator(this.renderer)
    this.stage.environment = pm.fromEquirectangular(a.env).texture
    this.stage.environmentRotation.y = 2.2
    a.env.dispose(); pm.dispose()

    addEventListener('resize', this.resize)
    addEventListener('pointermove', this.move, { passive: true })
    document.addEventListener('visibilitychange', this.wake)
    this.resize()
    this.renderer.compile(this.world, this.worldCam)
    this.renderer.compile(this.stage, this.stageCam)
    this.raf = requestAnimationFrame(this.tick)
  }

  /** 0..1 page progress. The engine eases towards it. */
  scroll(p: number) { this.wanted = p }

  /** Which print is under a point in CSS pixels. */
  hit(x: number, y: number) {
    return this.spiral.pick(new Vector2((x / innerWidth) * 2 - 1, 1 - (y / innerHeight) * 2), this.stageCam)
  }

  private wake = () => { this.last = 0 }
  private move = (e: PointerEvent) => {
    if (e.pointerType === 'touch') return
    this.pointerOn = true
    this.pointer.set((e.clientX / innerWidth) * 2 - 1, 1 - (e.clientY / innerHeight) * 2)
  }

  private resize = () => {
    const w = this.canvas.clientWidth || innerWidth, h = this.canvas.clientHeight || innerHeight, aspect = w / h
    this.renderer.setPixelRatio(this.dpr)
    this.renderer.setSize(w, h, false)
    this.renderer.getDrawingBufferSize(this.size)
    this.target.setSize(this.size.x, this.size.y)
    const hv = aspect > 16 / 9 ? HALF_W / aspect : HALF_W / (16 / 9)
    this.worldCam.fov = (Math.atan(hv) * 360) / Math.PI
    this.worldCam.aspect = this.stageCam.aspect = aspect
    this.worldCam.updateProjectionMatrix()
    this.stageCam.updateProjectionMatrix()
    this.backdrop.resize(aspect)
    this.boughs.resize(this.worldCam.fov, aspect)
    this.meadow.uniforms.uSpread.value = Math.min(1, aspect / 1.6)
    this.dslr.resize(this.size, aspect)
    this.far.resize(aspect)
    this.near.resize(aspect)
  }

  /** Trade resolution for frame rate on slower machines. */
  private govern(dt: number) {
    this.slow = dt > 0.024 ? this.slow + 1 : Math.max(0, this.slow - 0.25)
    if (this.slow > 24 && this.dpr > 0.8) { this.dpr = Math.max(0.8, this.dpr * 0.85); this.slow = 0; this.resize() }
  }

  private tick = (now: number) => {
    this.raf = requestAnimationFrame(this.tick)
    const raw = this.last ? (now - this.last) / 1000 : 0.016
    this.last = now
    if (raw < 0.2) this.govern(raw)
    const dt = Math.min(raw, 0.05)
    this.time += this.calm ? 0 : dt
    this.current += (this.wanted - this.current) * (this.calm ? 1 : 1 - Math.exp(-dt * 6.5))
    if (Math.abs(this.wanted - this.current) < 1e-6) this.current = this.wanted
    this.draw(dt)
  }

  private draw(dt: number) {
    const { shot, tl } = this.tl
    tl.progress(this.current)
    const year = sceneYear(shot), season = seasonAt(year)
    const aspect = this.size.x / this.size.y
    const ease = 1 - Math.exp(-dt * 4)
    const calm = this.calm
    this.look.x += ((calm ? 0 : this.pointer.x) - this.look.x) * ease
    this.look.y += ((calm ? 0 : -this.pointer.y) - this.look.y) * ease

    this.air.set(year)
    const w = weather(year)
    const wind = calm ? 0 : 0.85 + w.leaves * 0.7 + w.rain * 0.35 - w.snow * 0.45
    const inside = Math.min(1, shot.spiral)
    const shift = new Vector2(this.look.x * 0.014 + (shot.turn + 0.6) * 0.002, -this.look.y * 0.006)

    this.backdrop.update(year, this.time, this.air, w.rain, shift, shot.zoom)
    this.boughs.update(year, this.time, wind, w.settled, w.rain, this.air.light, -this.look.x * 0.05)
    const mu = this.meadow.uniforms
    mu.uTime.value = this.time; mu.uWind.value = wind; mu.uYear.value = ((year % 4) + 4) % 4; mu.uSnow.value = w.settled; mu.uLight.value = this.air.light
    this.worldCam.position.x = this.look.x * 0.05
    this.far.update(calm ? { snow: 0, rain: 0, leaves: 0, motes: 0 } : w, this.time, wind)
    this.near.update(calm ? { snow: 0, rain: 0, leaves: 0, motes: 0 } : { ...w, motes: 0 }, this.time + 40, wind)

    this.dslr.update(shot.turn, shot.zoom, this.time, this.look, CAMERA_Z, aspect, w.settled, w.rain, season, calm)
    this.spiral.update(shot.index, shot.spiral, shot.outro, aspect, CAMERA_Z, this.hovered, this.look, dt)
    this.stage.environmentIntensity = this.air.env
    this.screen.uniforms.uBlur.value = inside * 0.55 * (1 - shot.outro)
    this.screen.uniforms.uGlow.value = this.air.glow ** 2 * (1 - inside * 0.45)
    const cover = this.backdrop.material.uniforms.uCover.value as Vector2
    this.screen.uniforms.uSunAt.value.set(0.5 + 0.257 / cover.x / 0.955, 0.5 + 0.32 / cover.y / 0.955)
    this.screen.uniforms.uShade.value = 1 - w.settled * 0.85

    this.renderer.setRenderTarget(this.target)
    this.renderer.clear()
    this.renderer.render(this.world, this.worldCam)
    this.renderer.setRenderTarget(null)
    this.renderer.clear()
    this.renderer.render(this.stage, this.stageCam)

    const active = shot.spiral > 0.9 && shot.outro < 0.05
    this.hovered = active && this.pointerOn ? this.spiral.pick(this.pointer, this.stageCam) : null
    const focus = Math.round(shot.index)
    this.onFrame({ shot, season, snowy: w.settled > 0.6, focus, hovered: this.hovered, rect: active ? this.spiral.rect(focus, this.stageCam, innerWidth, innerHeight) : null })
  }

  dispose() {
    cancelAnimationFrame(this.raf)
    removeEventListener('resize', this.resize)
    removeEventListener('pointermove', this.move)
    document.removeEventListener('visibilitychange', this.wake)
    this.tl.tl.kill()
    this.target.dispose()
    this.renderer.dispose()
  }
}
