import { Mesh, PlaneGeometry, ShaderMaterial, type Texture, Vector2 } from 'three'
import type { Playhead } from '../timeline'
import { NOISE } from './glsl'
import type { Air, Look } from './look'
import { Player, type Reel } from './Reel'

const look = (sun: string, fog: string, key: number, env: number): Look => ({
  skyTop: fog, skyLow: fog, fog, sun, ambient: fog, leafA: fog, leafB: fog, fogAmount: 0, glow: 0, clouds: 0, light: Math.min(1, env), key, env,
})
/** What the camera body picks up from the arena, the lawn and the track. */
const LOOKS: Look[] = [look('#fff2e0', '#39435c', 2.6, 0.4), look('#ffc98a', '#b08e62', 3.0, 0.7), look('#ffd9a8', '#a89682', 2.8, 0.75)]

/** Three moments that run with the scroll and stop at their peak. */
export class Action extends Mesh<PlaneGeometry, ShaderMaterial> {
  private player: Player
  private snap = 9
  private snapped = -9
  private was = 0

  /** @param shape width over height of the frames; @param centre where a narrow screen should look, 0..1 across */
  constructor(reels: Reel[], private stills: Texture[], private depths: Texture[], private shape: number, private centre: number[]) {
    super(
      new PlaneGeometry(2, 2),
      new ShaderMaterial({
        depthTest: false, depthWrite: false,
        uniforms: {
          tFrame: { value: stills[0] }, tDepth: { value: depths[0] },
          uScene: { value: 0 }, uHeld: { value: 0 }, uCurtain: { value: 0 }, uSnap: { value: 0 }, uTime: { value: 0 }, uMove: { value: 1 }, uPush: { value: 0 }, uEnd: { value: 0 },
          uShift: { value: new Vector2() }, uCover: { value: new Vector2(1, 1) }, uCentre: { value: 0.5 },
        },
        vertexShader: /* glsl */ `varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 1., 1.); }`,
        fragmentShader: /* glsl */ `
          varying vec2 vUv;
          uniform sampler2D tFrame, tDepth;
          uniform float uScene, uHeld, uCurtain, uSnap, uTime, uMove, uPush, uEnd, uCentre; uniform vec2 uCover, uShift;
          ${NOISE}
          float near(vec2 uv){ float d = texture2D(tDepth, uv).r; return d * d; }
          void main(){
            vec2 room = uCover * (.965 - uPush * .05);
            vec2 uv = (vUv - .5) * room + vec2(clamp(uCentre, room.x * .5 + .012, 1. - room.x * .5 - .012), .5);
            if(uHeld > .001){                                            // the frozen moment has depth
              vec2 q = uv; for(int i = 0; i < 4; i++) q = uv - uShift * uHeld * near(q);
              uv = q;
            }
            if(uScene > 1.5){                                            // heat over the asphalt
              float band = smoothstep(.42, .5, uv.y) * smoothstep(.72, .56, uv.y);
              uv += (vec2(vnoise(vec2(uv.x * 60., uv.y * 90. - uTime * 2.6)), vnoise(vec2(uv.x * 55. + 9., uv.y * 80. - uTime * 2.2))) - .5) * vec2(.0016, .0022) * band * uMove;
            }
            vec3 c = texture2D(tFrame, vec2(uv.x, 1. - uv.y)).rgb;
            if(uScene < .5 && uMove > .5){                               // phones and cameras in the stands, about two a second
              float n = floor(uTime * 2.1), age = fract(uTime * 2.1);
              vec2 at = vec2(hash(vec2(n, 3.1)), .40 + .33 * hash(vec2(n, 7.7)));
              vec2 d = (uv - at) * vec2(1.78, 1.); float r = length(d);
              float dark = 1. - smoothstep(.30, .55, max(c.r, max(c.g, c.b)));
              c += vec3(.86, .93, 1.) * (exp(-r * 420.) * 1.4 + exp(-r * 60.) * .16 * dark) * exp(-age * 7.);
            }
            c *= 1. + uSnap * .22;
            c *= 1. - uEnd * mix(.25, .62, smoothstep(.85, .25, vUv.x));   // quiet behind the closing words
            // between scenes the shutter curtains travel down the frame: the first closes, the second opens
            float y = 1. - vUv.y, k = uCurtain;
            float shut = k < .5 ? 1. - smoothstep(k * 2.3 - .16, k * 2.3, y) : smoothstep((k - .5) * 2.3 - .16, (k - .5) * 2.3, y);
            c *= 1. - (k > 0. && k < 1. ? shut : 0.);
            c += (hash(gl_FragCoord.xy + fract(uTime)) - .5) * .014;
            gl_FragColor = vec4(c, 1.);
          }`,
      }),
    )
    this.player = new Player(reels, stills)
    this.frustumCulled = false
    this.renderOrder = -10
  }

  resize(aspect: number) {
    this.material.uniforms.uCover.value.set(Math.min(1, aspect / this.shape), Math.min(1, this.shape / aspect))
  }

  update(at: Playhead, time: number, air: Air, shift: Vector2, push: number, end: number, calm: boolean) {
    const u = this.material.uniforms, { scene, held } = at
    // the shutter fires as the moment freezes, never more than twice a second
    if (held > 0.5 && this.was <= 0.5 && time - this.snapped > 0.5) { this.snap = 0; this.snapped = time }
    this.snap = calm ? 9 : time - this.snapped
    this.was = held
    u.tFrame.value = calm ? this.stills[scene] : this.player.frame(scene, at.frame)
    u.tDepth.value = this.depths[scene]
    u.uScene.value = scene; u.uCentre.value = this.centre[scene]
    u.uHeld.value = u.tFrame.value === this.stills[scene] ? held : 0
    u.uCurtain.value = at.curtain
    u.uSnap.value = Math.exp(-Math.max(0, this.snap) * 9)
    u.uTime.value = time; u.uMove.value = calm ? 0 : 1; u.uPush.value = push; u.uEnd.value = end
    u.uShift.value.copy(shift)
    air.mix(LOOKS[scene], LOOKS[scene], 0)
  }
}
