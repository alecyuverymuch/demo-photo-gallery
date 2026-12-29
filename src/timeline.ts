import gsap from 'gsap'
import { PHOTOS, SEASONS, type Season } from './data'

/** Everything the scene needs, as a pure function of scroll. */
export interface Shot {
  /** 0 summer, 1 fall, 2 winter, 3 spring, 4 summer again */
  year: number
  /** camera yaw: 0 lens to viewer, PI back to viewer */
  turn: number
  /** 0 floating in the clearing, 1 eye at the viewfinder */
  zoom: number
  /** 0 photos hidden, 1 spiral wound */
  spiral: number
  /** photo in focus, fractional while moving */
  index: number
  /** 0..1 spiral leaves, contact arrives */
  outro: number
}

export const TURN = 9
const ZOOM = 3
const WIND = 1.6
const STEP = 0.95
const LAST = PHOTOS.length - 1
const OUTRO = 2.2

const GALLERY_AT = TURN + ZOOM + WIND
export const LENGTH = GALLERY_AT + LAST * STEP + OUTRO
/** viewport heights scrolled per timeline unit */
export const VH_PER_UNIT = 0.7

export function createTimeline() {
  const shot: Shot = { year: 0, turn: -0.62, zoom: 0, spiral: 0, index: 0, outro: 0 }
  const tl = gsap.timeline({ paused: true, defaults: { ease: 'none' } })
  tl.to(shot, { year: 3, duration: TURN }, 0)
    .to(shot, { turn: Math.PI, duration: TURN * 0.97, ease: 'sine.inOut' }, 0)
    .to(shot, { zoom: 1, duration: ZOOM, ease: 'power2.in' }, TURN)
    .to(shot, { spiral: 1, duration: WIND + 0.5, ease: 'power3.out' }, TURN + ZOOM - 0.5)
    .to(shot, { index: LAST, duration: LAST * STEP }, GALLERY_AT)
    .to(shot, { year: 6, duration: LAST * STEP }, GALLERY_AT)
    .to(shot, { outro: 1, duration: OUTRO * 0.7, ease: 'power2.inOut' }, GALLERY_AT + LAST * STEP + OUTRO * 0.2)
    .fromTo(shot, { year: 6 }, { year: 7, immediateRender: false, duration: OUTRO * 0.8 }, GALLERY_AT + LAST * STEP + OUTRO * 0.2)
  return { shot, tl }
}

export const progressForPhoto = (i: number) => (GALLERY_AT + i * STEP) / LENGTH

/** Lingers on whole numbers so each photo and each season gets its moment. */
export function dwell(x: number, hold = 0.5) {
  const i = Math.floor(x)
  const f = Math.min(1, Math.max(0, (x - i - hold / 2) / (1 - hold)))
  return i + f * f * (3 - 2 * f)
}

/**
 * The season to draw. In the hero it lingers on each season; in the gallery it
 * holds still for four photos, then turns while the spiral moves to the next set.
 */
export function sceneYear(s: Shot) {
  if (s.outro > 0) return Math.max(6, s.year)
  if (s.index <= 0) return dwell(s.year, 0.3)
  const set = Math.floor(s.index / 4)
  const f = Math.min(1, Math.max(0, s.index - set * 4 - 3.05) / 0.9)
  return Math.min(6, 3 + set + f * f * (3 - 2 * f))
}

export const seasonAt = (year: number): Season => SEASONS[Math.round(year) % 4]
