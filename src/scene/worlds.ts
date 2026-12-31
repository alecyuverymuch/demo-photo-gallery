import { Scene, Vector2, Vector3 } from 'three'
import { ACTS } from '../action'
import { momentAt, playhead, seasonAt, type Shot, stopped } from '../timeline'
import { Action } from './Action'
import { Backdrop } from './Backdrop'
import { Boughs } from './Boughs'
import { City, streetWeather } from './City'
import type { ActionAssets, CityAssets, SeasonAssets, Shared, WorldAssets } from './load'
import { type Air, weather } from './look'
import { Meadow } from './Meadow'
import { Weather } from './Weather'

export interface Moment {
  /** season, or city and time of day, as shown on the camera's screen */
  label: string
  rain: number; leaves: number; snow: number; motes: number
  /** snow lying on the ground and the camera, 0..1 */
  settled: number
  wind: number
  /** how far to darken the foot of the picture behind the text */
  shade: number
  /** 1 keeps that shade to the left, under the text */
  side: number
  /** extra softness behind the prints */
  soft: number
}

/** What the camera is looking at. */
export interface World {
  scene: Scene
  resize(aspect: number, fov: number): void
  update(year: number, time: number, shot: Shot, look: Vector2, calm: boolean): Moment
}

const farWeather = (air: Air, shared: Shared) => new Weather({ near: 2.2, far: 14, spread: 0.45, height: 0.85, center: new Vector3(0, 1.6, 0), density: 1, scale: 1 }, air, shared.meta.leaf)

class Clearing implements World {
  readonly scene = new Scene()
  private backdrop: Backdrop
  private boughs: Boughs
  private meadow
  private far: Weather
  private shift = new Vector2()

  constructor(a: SeasonAssets, shared: Shared, private air: Air, private sunAt: Vector2) {
    this.backdrop = new Backdrop(a.plates, a.depth, air)
    this.boughs = new Boughs(shared.meta, a.boughs, a.bark, air)
    this.meadow = Meadow.build(air)
    this.far = farWeather(air, shared)
    this.scene.add(this.backdrop, this.boughs, ...this.meadow.meshes, this.far)
  }

  resize(aspect: number, fov: number) {
    this.backdrop.resize(aspect)
    this.boughs.resize(fov, aspect)
    this.meadow.uniforms.uSpread.value = Math.min(1, aspect / 1.6)
    this.far.resize(aspect)
    const cover = this.backdrop.material.uniforms.uCover.value as Vector2
    this.sunAt.set(0.5 + 0.257 / cover.x / 0.955, 0.5 + 0.32 / cover.y / 0.955)
  }

  update(year: number, time: number, shot: Shot, look: Vector2, calm: boolean): Moment {
    this.air.set(year)
    const w = weather(year)
    const wind = calm ? 0 : 0.85 + w.leaves * 0.7 + w.rain * 0.35 - w.snow * 0.45
    this.shift.set(look.x * 0.014 + (shot.turn + 0.6) * 0.002, -look.y * 0.006)
    this.backdrop.update(year, time, this.air, w.rain, this.shift, shot.zoom)
    this.boughs.update(year, time, wind, w.settled, w.rain, this.air.light, -look.x * 0.05)
    const mu = this.meadow.uniforms
    mu.uTime.value = time; mu.uWind.value = wind; mu.uYear.value = ((year % 4) + 4) % 4; mu.uSnow.value = w.settled; mu.uLight.value = this.air.light
    this.far.update(calm ? { snow: 0, rain: 0, leaves: 0, motes: 0 } : w, time, wind)
    return { ...w, label: seasonAt(year), wind, shade: 1 - w.settled * 0.85, side: 0, soft: 0 }
  }
}

class Streets implements World {
  readonly scene = new Scene()
  private city: City
  private far: Weather
  private shift = new Vector2()

  constructor(a: CityAssets, shared: Shared, private air: Air) {
    this.city = new City(a.plates, a.depths, a.alt)
    this.far = farWeather(air, shared)
    this.far.matchTrees(true)
    this.scene.add(this.city, this.far)
  }

  resize(aspect: number) { this.city.resize(aspect); this.far.resize(aspect) }

  update(hour: number, time: number, shot: Shot, look: Vector2, calm: boolean): Moment {
    // the view drifts a little between morning and night, as a person standing there would
    this.shift.set(look.x * 0.012 + (calm ? 0 : Math.sin(((hour % 3) - 1) * 0.9) * 0.007), -look.y * 0.005)
    this.city.update(hour, time, this.air, this.shift, shot.zoom, calm)
    const w = streetWeather(hour)
    this.far.update(calm ? { snow: 0, rain: 0, leaves: 0, motes: 0 } : w, time, 0.7)
    const { city, time: when } = momentAt(hour)
    return { ...w, label: `${city}, ${when}`, settled: 0, wind: 0.7, shade: 1.4, side: 1, soft: 0.25 }
  }
}

class Moments implements World {
  readonly scene = new Scene()
  private action: Action
  private far: Weather
  private shift = new Vector2()

  constructor(a: ActionAssets, shared: Shared, private air: Air) {
    this.action = new Action(a.reels, a.stills, a.depths, a.tall ? 2 / 3 : 16 / 9, ACTS.map((s) => (a.tall ? 0.5 : s.centre)))
    this.far = farWeather(air, shared)
    this.scene.add(this.action, this.far)
  }

  resize(aspect: number) { this.action.resize(aspect); this.far.resize(aspect) }

  update(beat: number, time: number, shot: Shot, look: Vector2, calm: boolean): Moment {
    const at = playhead(beat, calm || stopped(shot))
    const { name } = ACTS[at.scene]
    // a slow drift around the frozen moment, on top of the pointer
    this.shift.set(look.x * 0.016 + (calm ? 0 : Math.sin(time * 0.45) * 0.005), -look.y * 0.007 + (calm ? 0 : Math.cos(time * 0.37) * 0.002))
    this.action.update(at, time, this.air, this.shift, shot.zoom, shot.outro, calm)
    const w = { snow: 0, rain: 0, leaves: 0, motes: calm ? 0 : at.scene === 1 ? 0.6 * (1 - at.curtain) : 0 }
    this.far.update(w, time, 0.4)
    return { ...w, label: name, settled: 0, wind: 0.4, shade: 1.4, side: 1, soft: 0.25 }
  }
}

export const buildWorld = (a: WorldAssets, shared: Shared, air: Air, sunAt: Vector2): World =>
  a.theme === 'seasons' ? new Clearing(a, shared, air, sunAt) : a.theme === 'cities' ? new Streets(a, shared, air) : new Moments(a, shared, air)

