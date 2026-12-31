import gsap from 'gsap'
import { ACTS, ACTION_PHOTOS } from './action'
import { CITIES, CITY_PHOTOS } from './cities'
import { PHOTOS, SEASONS, type Season } from './data'

export type Theme = 'seasons' | 'cities' | 'action'

/** Everything the scene needs, as a pure function of scroll. */
export interface Shot {
  /** Seasons: 0 summer to 3 spring, then round again. Cities: 0 day, 1 sunset, 2 night, 3 the next city's morning. Action: 0 to 1 is the dunk, 1 to 2 the wedding, 2 to 3 the race. */
  year: number
  /** camera yaw: 0 lens to viewer, PI back to viewer */
  turn: number
  /** 0 floating in the scene, 1 eye at the viewfinder */
  zoom: number
  /** 0 photos hidden, 1 spiral wound */
  spiral: number
  /** photo in focus, fractional while moving */
  index: number
  /** 0..1 spiral leaves, contact arrives */
  outro: number
}

const ZOOM = 3
const WIND = 1.6
const STEP = 0.95
const OUTRO = 2.2
/** viewport heights scrolled per timeline unit */
export const VH_PER_UNIT = 0.7

const clamp = (x: number) => Math.min(1, Math.max(0, x))
const smooth = (x: number) => { const v = clamp(x); return v * v * (3 - 2 * v) }

/** Lingers on whole numbers so each photo and each scene gets its moment. */
export function dwell(x: number, hold = 0.5) {
  const i = Math.floor(x)
  return i + smooth((x - i - hold / 2) / (1 - hold))
}

/**
 * The season to draw. In the hero it lingers on each season; in the gallery it
 * holds still for four photos, then turns while the spiral moves to the next set.
 */
export function sceneYear(s: Shot) {
  if (s.outro > 0) return Math.max(6, s.year)
  if (s.index <= 0) return dwell(s.year, 0.3)
  const set = Math.floor(s.index / 4)
  return Math.min(6, 3 + set + smooth((s.index - set * 4 - 3.05) / 0.9))
}

/** The season a point in the year belongs to. */
export const seasonAt = (year: number): Season => SEASONS[((Math.round(year) % 4) + 4) % 4]

/** Which city, and whether it is day, sunset or night there. */
export function momentAt(hour: number) {
  const n = Math.round(hour) % 9
  return { n, city: CITIES[Math.floor(n / 3)], time: (['day', 'sunset', 'night'] as const)[n % 3] }
}

/** Day and night of each city, three prints at a time, on a second trip round. */
const CITY_SETS = [9, 11, 12, 14, 15, 17]
export function sceneHour(s: Shot) {
  if (s.index <= 0) return Math.min(9, dwell(s.year, 0.36))
  const set = Math.min(5, Math.floor(s.index / 3))
  const next = CITY_SETS[Math.min(5, set + 1)]
  return CITY_SETS[set] + (next - CITY_SETS[set]) * smooth((s.index - set * 3 - 2.05) / 0.9)
}

export interface Playhead {
  /** 0 dunk, 1 wedding, 2 race */
  scene: number
  frame: number
  /** 1 while the moment is frozen */
  held: number
  /** 0..1 as the shutter curtains cross the frame between two scenes */
  curtain: number
}
const PEAK_FROM = 0.46, PEAK_TO = 0.62, CUT = 0.05

/** Which frame of which scene to show. In the gallery only the frozen frames appear. */
export function playhead(beat: number, frozen = false): Playhead {
  const n = Math.floor(beat + 1e-9), u = Math.max(0, beat - n), scene = n % 3
  const { frames, peak } = ACTS[scene]
  const wide = frozen ? 0.3 : CUT
  const curtain = u > 1 - wide ? (u - 1 + wide) / wide / 2 : u < wide && beat > wide ? 0.5 + u / wide / 2 : 0
  if (frozen) return { scene, frame: peak, held: 1, curtain }
  const t = (u - CUT) / (PEAK_FROM - CUT), after = (u - PEAK_TO) / (1 - CUT - PEAK_TO)
  // eases into the peak and away from it, on top of frames already packed closer there
  const frame = u < PEAK_FROM ? peak * Math.sin((clamp(t) * Math.PI) / 2) : peak + (frames - 1 - peak) * (1 - Math.cos((clamp(after) * Math.PI) / 2))
  const held = smooth((u - PEAK_FROM + 0.01) / 0.03) * (1 - smooth((u - PEAK_TO + 0.02) / 0.03))
  return { scene, frame: Math.round(frame), held, curtain }
}

/** Behind the prints everything stays frozen. */
export const stopped = (s: Shot) => s.zoom >= 1 && s.outro === 0

/** The dunk, the wedding and the race behind six prints each, always at their peak. */
export function sceneBeat(s: Shot) {
  if (s.index <= 0) return s.year
  if (s.outro > 0) return 5.54 + s.outro * 0.38 // the last car leaves as the words arrive
  const set = Math.min(2, Math.floor(s.index / 6))
  return set === 2 ? 5.54 : 3.54 + set + smooth((s.index - set * 6 - 5.05) / 0.9)
}

export interface Plan {
  photos: typeof PHOTOS
  /** timeline units until the camera has turned its back */
  turn: number
  length: number
  photoAt(i: number): number
  scene(s: Shot): number
  create(): { shot: Shot; tl: gsap.core.Timeline }
}

function plan(photos: typeof PHOTOS, turn: number, scene: (s: Shot) => number, years: (tl: gsap.core.Timeline, shot: Shot, gallery: number, end: number) => void): Plan {
  const last = photos.length - 1
  const gallery = turn + ZOOM + WIND
  const end = gallery + last * STEP
  const length = end + OUTRO
  return {
    photos, turn, length, scene,
    photoAt: (i) => (gallery + i * STEP) / length,
    create() {
      const shot: Shot = { year: 0, turn: -0.62, zoom: 0, spiral: 0, index: 0, outro: 0 }
      const tl = gsap.timeline({ paused: true, defaults: { ease: 'none' } })
      tl.to(shot, { turn: Math.PI, duration: turn * 0.97, ease: 'sine.inOut' }, 0)
        .to(shot, { zoom: 1, duration: ZOOM, ease: 'power2.in' }, turn)
        .to(shot, { spiral: 1, duration: WIND + 0.5, ease: 'power3.out' }, turn + ZOOM - 0.5)
        .to(shot, { index: last, duration: last * STEP }, gallery)
        .to(shot, { outro: 1, duration: OUTRO * 0.7, ease: 'power2.inOut' }, end + OUTRO * 0.2)
        .to({}, { duration: 0.001 }, length - 0.001)
      years(tl, shot, gallery, end)
      return { shot, tl }
    },
  }
}

export const PLANS: Record<Theme, Plan> = {
  seasons: plan(PHOTOS, 9, sceneYear, (tl, shot, gallery, end) => {
    tl.to(shot, { year: 3, duration: 9 }, 0)
      .to(shot, { year: 6, duration: end - gallery }, gallery)
      .fromTo(shot, { year: 6 }, { year: 7, immediateRender: false, duration: OUTRO * 0.8 }, end + OUTRO * 0.2)
  }),
  // three days in three cities; the next morning breaks while the eye is at the finder
  cities: plan(CITY_PHOTOS, 14, sceneHour, (tl, shot, gallery) => {
    tl.to(shot, { year: 8, duration: 13.4 }, 0)
      .to(shot, { year: 9, duration: 2.6 }, gallery - 2.8)
  }),
  // two whole moments and the start of a third, frozen while the eye comes to the finder
  action: plan(ACTION_PHOTOS, 14, sceneBeat, (tl, shot, gallery) => {
    tl.to(shot, { year: 2.54, duration: 13.4 }, 0)
      .to(shot, { year: 3.54, duration: 1.3, ease: 'sine.inOut' }, gallery - 1.35)
  }),
}

/** The same moment in another theme: same stage of the turn, zoom, gallery or ending. */
export function sameMoment(p: number, from: Theme, to: Theme) {
  const marks = (t: Theme) => { const q = PLANS[t]; return [0, q.turn / q.length, q.photoAt(0), q.photoAt(q.photos.length - 1), 1] }
  const a = marks(from), b = marks(to)
  let i = 0
  while (i < 3 && p > a[i + 1]) i++
  return b[i] + ((p - a[i]) / (a[i + 1] - a[i])) * (b[i + 1] - b[i])
}
