import { LinearFilter, Mesh, PlaneGeometry, ShaderMaterial, Texture, Vector2 } from 'three'
import { NOISE } from './glsl'
import { type Air, plateAt } from './look'

/** The path-traced clearing: morphs plates, moves grass, adds sky, mist and sun. */
export class Backdrop extends Mesh<PlaneGeometry, ShaderMaterial> {
  constructor(private plates: Texture[], depth: Texture, air: Air) {
    depth.minFilter = LinearFilter
    super(
      new PlaneGeometry(2, 2),
      new ShaderMaterial({
        depthTest: false,
        depthWrite: false,
        uniforms: {
          tA: { value: plates[0] }, tB: { value: plates[1] }, tDepth: { value: depth },
          uT: { value: 0 }, uTime: { value: 0 }, uWind: { value: 1 }, uCover: { value: new Vector2(1, 1) },
          uShift: { value: new Vector2() }, uWet: { value: 0 }, uPush: { value: 0 },
          uSkyTop: { value: air.skyTop }, uSkyLow: { value: air.skyLow }, uFog: { value: air.fog }, uSunCol: { value: air.sun },
          uFogAmount: { value: 0 }, uGlow: { value: 0 }, uClouds: { value: 0 },
        },
        vertexShader: /* glsl */ `varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 1., 1.); }`,
        fragmentShader: /* glsl */ `
          varying vec2 vUv;
          uniform sampler2D tA, tB, tDepth;
          uniform float uT, uTime, uWind, uFogAmount, uGlow, uClouds, uWet, uPush;
          uniform vec2 uCover, uShift;
          uniform vec3 uSkyTop, uSkyLow, uFog, uSunCol;
          ${NOISE}
          const vec2 SUN = vec2(.757, .82);
          float near(vec2 uv){ float s = texture2D(tDepth, uv).r; return s * s; }
          vec4 plate(sampler2D t, vec2 uv){ return texture2D(t, uv); }
          void main(){
            vec2 uv = (vUv - .5) * uCover * (.955 - uPush * .05) + .5;
            // parallax: march the depth map a little so near grass slides over far trees
            float d = near(uv);
            for(int i = 0; i < 3; i++) d = near(uv - uShift * d);
            uv -= uShift * d;
            // breeze: rolling gusts in the meadow, small shivers in the crowns
            float ground = smoothstep(.5, .3, uv.y);
            float g = vnoise(vec2(uv.x * 5. - uTime * .55, uv.y * 14. + uTime * .12)) - .5;
            float f = vnoise(uv * vec2(90., 60.) + vec2(uTime * 1.4, 0.)) - .5;
            float near01 = clamp(d * 2.2, 0., 1.);
            vec2 sway = vec2(g * .010 * near01 + f * .0032 * near01, -abs(g) * .003 * near01) * ground;
            sway += (vec2(vnoise(uv * 38. + uTime * .8), vnoise(uv * 41. - uTime * .7)) - .5) * .0016 * (1. - ground);
            uv += sway * uWind;

            // seasons arrive in patches, leaf by leaf, rather than as a flat fade
            float n = fbm(uv * vec2(9., 7.)) * .68 + hash(floor(uv * vec2(1500., 850.))) * .08 + vnoise(uv * 160.) * .24;
            n = clamp((n - .22) / .56, 0., 1.);
            float k = smoothstep(n - .12, n + .12, uT * 1.24 - .12);
            vec4 c = mix(plate(tA, uv), plate(tB, uv), k);

            // sky
            vec2 s = uv; s.x *= 1.78;
            float h = clamp((uv.y - .5) * 2., 0., 1.);
            vec3 sky = mix(uSkyLow, uSkyTop, pow(h, .8));
            vec2 cp = vec2(s.x * 1.5, (uv.y - .45) * 4.4) + vec2(uTime * .008, 0.);
            float cl = smoothstep(.62 - uClouds * .34, .95 - uClouds * .2, fbm(cp + fbm(cp * 1.7) * .6));
            sky = mix(sky, mix(uSkyLow, vec3(1.), .55) * (1. - .16 * uClouds * fbm(cp * 2.3)), cl * (.55 + .3 * uClouds));
            float sd = distance(s, SUN * vec2(1.78, 1.));
            sky += uSunCol * (exp(-sd * 26.) * 1.4 + exp(-sd * 5.) * .45) * uGlow;

            // mist by real distance, thicker towards the sun
            float dist = 2. / max(d, .012);
            float air = 1. - exp(-pow(max(dist - 7., 0.) / 62., 1.25) * (uFogAmount * 1.5));
            float toSun = exp(-sd * 2.1);
            vec3 mist = mix(uFog, uSunCol, toSun * .75 * uGlow);
            vec3 land = c.rgb / max(c.a, .001);
            land = mix(land, mist, clamp(air * (1. + toSun * .5 * uGlow), 0., .9));
            float gl = dot(land, vec3(.3, .6, .1));
            land = mix(land, land * (.78 + gl * .5), uWet * .5);
            vec3 col = mix(sky, land, c.a);

            // sun spilling through gaps in the canopy
            if(uGlow > .05){
              vec2 st = (SUN - uv) / 14.; vec2 p = uv + st * hash(gl_FragCoord.xy); float ray = 0., w = 1.;
              for(int i = 0; i < 12; i++){ ray += (1. - texture2D(tA, p).a) * w * step(p.y, 1.); p += st; w *= .9; }
              col += uSunCol * ray * .030 * uGlow * exp(-sd * 1.9);
            }
            col = 1. - (1. - clamp(col, 0., 1.)) * (1. - uSunCol * uGlow * exp(-sd * 3.2) * .28);
            col += (hash(gl_FragCoord.xy + fract(uTime)) - .5) * .012;
            gl_FragColor = vec4(col, 1.);
          }`,
      }),
    )
    this.frustumCulled = false
    this.renderOrder = -10
  }

  resize(aspect: number) {
    const plate = 16 / 9
    this.material.uniforms.uCover.value.set(Math.min(1, aspect / plate), Math.min(1, plate / aspect))
  }

  update(year: number, time: number, air: Air, wet: number, shift: Vector2, push: number) {
    const u = this.material.uniforms
    const { from, to, t } = plateAt(year)
    u.tA.value = this.plates[from]
    u.tB.value = this.plates[to]
    u.uT.value = t
    u.uTime.value = time
    u.uFogAmount.value = air.fogAmount
    u.uGlow.value = air.glow
    u.uClouds.value = air.clouds
    u.uWet.value = wet
    u.uPush.value = push
    u.uShift.value.copy(shift)
  }
}
