import { existsSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { ACTION_PHOTOS, ACTS } from '../src/action'
import { CITY_PHOTOS } from '../src/cities'
import { PHOTOS, SEASONS, type Season } from '../src/data'
import { dwell, momentAt, PLANS, playhead, sameMoment, sceneYear, seasonAt, type Shot, stopped, type Theme } from '../src/timeline'

const { length: LENGTH, turn: TURN, photoAt: progressForPhoto } = PLANS.seasons
const createTimeline = PLANS.seasons.create
const progressForSeason = (s: Season) => ((SEASONS.indexOf(s) / 3) * TURN) / LENGTH

const at = (p: number, theme: Theme = 'seasons') => {
  const { shot, tl } = PLANS[theme].create()
  tl.progress(p)
  return shot
}

describe('scroll timeline', () => {
  it('lasts as long as the page assumes', () => {
    expect(createTimeline().tl.duration()).toBeCloseTo(LENGTH, 5)
  })
  it('starts in summer with the lens towards the viewer', () => {
    const s = at(0)
    expect(seasonAt(s.year)).toBe('Summer')
    expect(Math.cos(s.turn)).toBeGreaterThan(0.7)
  })
  it('jumps to each season', () => {
    for (const s of SEASONS) expect(seasonAt(at(progressForSeason(s)).year)).toBe(s)
  })
  it('shows its back before zooming in', () => {
    const s = at(progressForSeason('Spring'))
    expect(s.turn).toBeCloseTo(Math.PI, 2)
    expect(s.zoom).toBeCloseTo(0, 3)
  })
  it('is through the viewfinder before the first photo', () => {
    const s = at(progressForPhoto(0))
    expect(s.zoom).toBe(1)
    expect(s.spiral).toBeCloseTo(1, 5)
  })
  it('puts each photo in front of its own season', () => {
    PHOTOS.forEach((p, i) => {
      const s = at(progressForPhoto(i))
      expect(s.index).toBeCloseTo(i, 4)
      const y = sceneYear(s)
      expect(seasonAt(y)).toBe(p.set)
      expect(y).toBeCloseTo(Math.round(y), 5)
    })
  })
  it('never jumps between seasons', () => {
    const { shot, tl } = createTimeline()
    let last = 0
    for (let p = 0; p <= 1; p += 0.0005) {
      tl.progress(p)
      const y = sceneYear(shot)
      expect(y - last).toBeGreaterThanOrEqual(-1e-6)
      expect(y - last).toBeLessThan(0.08)
      last = y
    }
  })
  it('runs backwards to the same state', () => {
    const { shot, tl } = createTimeline()
    tl.progress(0.3); const a = { ...shot }
    tl.progress(0.9); tl.progress(0.3)
    for (const k of ['year', 'turn', 'zoom', 'spiral', 'index', 'outro'] as (keyof Shot)[]) expect(shot[k]).toBeCloseTo(a[k], 6)
  })
})

describe('cities timeline', () => {
  const { length, turn, photoAt, scene, create } = PLANS.cities
  it('lasts as long as the page assumes', () => expect(create().tl.duration()).toBeCloseTo(length, 5))
  it('visits every city by day, sunset and night before the finder', () => {
    const seen: number[] = []
    for (let p = 0; p <= turn / length; p += 0.0005) { const n = Math.round(scene(at(p, 'cities'))); if (seen.at(-1) !== n) seen.push(n) }
    expect(seen).toEqual([0, 1, 2, 3, 4, 5, 6, 7, 8])
  })
  it('puts each print in front of its own city, by day or by night', () => {
    const place: Record<string, string> = { 'Times Square': 'New York', Jiufen: 'Jiufen', 'Las Ramblas': 'Barcelona' }
    CITY_PHOTOS.forEach((p, i) => {
      const h = scene(at(photoAt(i), 'cities'))
      expect(h).toBeCloseTo(Math.round(h), 5)
      expect(place[momentAt(h).city]).toBe(p.set)
      expect(momentAt(h).time).toBe(i % 6 < 3 ? 'day' : 'night')
    })
  })
  it('never jumps or runs back', () => {
    const { shot, tl } = create()
    let last = 0
    for (let p = 0; p <= 1; p += 0.0005) { tl.progress(p); const h = scene(shot); expect(h - last).toBeGreaterThanOrEqual(-1e-6); expect(h - last).toBeLessThan(0.1); last = h }
  })
})

describe('action timeline', () => {
  const { length, turn, photoAt, scene, create } = PLANS.action
  const headAt = (p: number) => { const s = at(p, 'action'); return playhead(scene(s), stopped(s)) }
  it('lasts as long as the page assumes', () => expect(create().tl.duration()).toBeCloseTo(length, 5))
  it('plays every frame in order and freezes each scene once', () => {
    const seen: number[][] = [[], [], []], froze: number[] = []
    for (let p = 0; p <= turn / length; p += 0.0002) {
      const h = headAt(p), list = seen[h.scene]
      if (list.at(-1) !== h.frame) { expect(h.frame).toBeGreaterThan(list.at(-1) ?? -1); list.push(h.frame) }
      if (h.held > 0.5) { expect(h.frame).toBe(ACTS[h.scene].peak); if (froze.at(-1) !== h.scene) froze.push(h.scene) }
    }
    expect(froze).toEqual([0, 1, 2])
    expect(seen[0]).toHaveLength(48); expect(seen[1]).toHaveLength(48); expect(seen[2].at(-1)).toBe(ACTS[2].peak)
  })
  it('hides every change of scene behind the closed shutter', () => {
    let last = headAt(0)
    for (let p = 0; p <= 1; p += 0.0001) {
      const h = headAt(p)
      if (h.scene !== last.scene) { expect(Math.abs(h.curtain - 0.5)).toBeLessThan(0.06); expect(Math.abs(last.curtain - 0.5)).toBeLessThan(0.06) }
      last = h
    }
  })
  it('puts each print in front of its own frozen scene', () => {
    ACTION_PHOTOS.forEach((_, i) => {
      const h = headAt(photoAt(i))
      expect(h).toMatchObject({ scene: Math.floor(i / 6), frame: ACTS[Math.floor(i / 6)].peak, held: 1, curtain: 0 })
    })
  })
})

it('changing theme keeps the same stage of the page, and changing back returns to the same place', () => {
  for (const p of [0, 0.1, 0.3, 0.5, 0.8, 0.97, 1]) {
    const q = sameMoment(p, 'seasons', 'cities')
    expect(sameMoment(q, 'cities', 'seasons')).toBeCloseTo(p, 6)
    const a = at(p), b = at(q, 'cities')
    expect(b.zoom).toBeCloseTo(a.zoom, 1); expect(b.outro).toBeCloseTo(a.outro, 1)
  }
})

it('dwell holds on whole numbers and never goes backwards', () => {
  expect(dwell(2.1)).toBe(2)
  expect(dwell(2.9)).toBe(3)
  let last = -1
  for (let x = 0; x < 4; x += 0.01) { expect(dwell(x)).toBeGreaterThanOrEqual(last); last = dwell(x) }
})

it('has a file and a description for every photo', () => {
  for (const p of [...PHOTOS, ...CITY_PHOTOS, ...ACTION_PHOTOS]) {
    expect(existsSync(`public/photos/${p.file}.webp`), p.file).toBe(true)
    expect(p.alt.length).toBeGreaterThan(20)
  }
})

it('has every frame, still and depth map for wide and upright screens', () => {
  for (const shape of ['wide', 'tall']) for (const a of ACTS) {
    for (let i = 0; i < a.frames; i++) if (i !== a.peak) expect(existsSync(`public/action/${shape}/${a.key}_${i}.webp`), `${a.key} ${i}`).toBe(true)
    for (const n of ['peak', 'depth']) expect(existsSync(`public/action/${shape}/${a.key}_${n}.webp`)).toBe(true)
  }
})
