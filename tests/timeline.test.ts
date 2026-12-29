import { existsSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { PHOTOS, SEASONS, type Season } from '../src/data'
import { createTimeline, dwell, LENGTH, progressForPhoto, sceneYear, seasonAt, TURN, type Shot } from '../src/timeline'

const progressForSeason = (s: Season) => ((SEASONS.indexOf(s) / 3) * TURN) / LENGTH

const at = (p: number) => {
  const { shot, tl } = createTimeline()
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
      expect(seasonAt(y)).toBe(p.season)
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

it('dwell holds on whole numbers and never goes backwards', () => {
  expect(dwell(2.1)).toBe(2)
  expect(dwell(2.9)).toBe(3)
  let last = -1
  for (let x = 0; x < 4; x += 0.01) { expect(dwell(x)).toBeGreaterThanOrEqual(last); last = dwell(x) }
})

it('has a file and a description for every photo', () => {
  for (const p of PHOTOS) {
    expect(existsSync(`public/photos/${p.file}.webp`), p.file).toBe(true)
    expect(p.alt.length).toBeGreaterThan(20)
  }
})
