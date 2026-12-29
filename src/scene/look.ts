import { Color, Vector3 } from 'three'

/** Light and air for each plate. All colours are display-referred sRGB. */
interface Look {
  skyTop: string; skyLow: string; fog: string; sun: string
  fogAmount: number; glow: number; clouds: number
  leafA: string; leafB: string; light: number; ambient: string
  /** three.js light on the camera body */
  key: number; env: number
}

export const LOOKS: Record<'summer' | 'fall' | 'late' | 'winter' | 'spring', Look> = {
  summer: { skyTop: '#5f97dc', skyLow: '#d9ecfa', fog: '#dfe9c4', sun: '#ffe9a6', fogAmount: 0.42, glow: 0.95, clouds: 0.35, leafA: '#36591a', leafB: '#6f9a2c', light: 1.0, ambient: '#9fb6c9', key: 3.4, env: 0.85 },
  fall: { skyTop: '#7ea6d2', skyLow: '#f7e2bd', fog: '#f2d3a0', sun: '#ffc773', fogAmount: 0.46, glow: 1.0, clouds: 0.4, leafA: '#a43c12', leafB: '#dd9a24', light: 0.95, ambient: '#a9b0bd', key: 3.2, env: 0.75 },
  late: { skyTop: '#9aa9b8', skyLow: '#dcd8d0', fog: '#cfc8bd', sun: '#f7dfc0', fogAmount: 0.62, glow: 0.4, clouds: 0.8, leafA: '#6b3a17', leafB: '#8f5a26', light: 0.6, ambient: '#a9adb3', key: 1.6, env: 0.8 },
  winter: { skyTop: '#a9bccd', skyLow: '#e9ecee', fog: '#dfe6ec', sun: '#fff0dc', fogAmount: 0.72, glow: 0.42, clouds: 0.9, leafA: '#5c4028', leafB: '#6e5236', light: 0.55, ambient: '#c3d0dd', key: 1.8, env: 1.05 },
  spring: { skyTop: '#8193a3', skyLow: '#c5d0d3', fog: '#b9c8c4', sun: '#eef3e6', fogAmount: 0.66, glow: 0.16, clouds: 1.0, leafA: '#5d8026', leafB: '#9db94a', light: 0.62, ambient: '#a8bac2', key: 1.3, env: 0.8 },
}

export const PLATES = ['summer', 'fall', 'late', 'winter', 'spring'] as const
/** when each plate is at full strength, on a four-unit year */
const KEYS = [0, 1, 1.5, 2, 3, 4]

export function plateAt(year: number) {
  const y = ((year % 4) + 4) % 4
  let i = 0
  while (y >= KEYS[i + 1]) i++
  return { from: i % 5, to: (i + 1) % 5, t: (y - KEYS[i]) / (KEYS[i + 1] - KEYS[i]) }
}

const c = (s: string) => new Color().setStyle(s, 'srgb-linear') // keep display values, no conversion

export class Air {
  skyTop = new Color(); skyLow = new Color(); fog = new Color(); sun = new Color()
  leafA = new Color(); leafB = new Color(); ambient = new Color()
  fogAmount = 0; glow = 0; clouds = 0; light = 0; key = 0; env = 0
  private cols = PLATES.map((p) => {
    const l = LOOKS[p]
    return { skyTop: c(l.skyTop), skyLow: c(l.skyLow), fog: c(l.fog), sun: c(l.sun), leafA: c(l.leafA), leafB: c(l.leafB), ambient: c(l.ambient) }
  })

  set(year: number) {
    const { from, to, t } = plateAt(year)
    const a = this.cols[from], b = this.cols[to]
    for (const k of ['skyTop', 'skyLow', 'fog', 'sun', 'leafA', 'leafB', 'ambient'] as const) this[k].copy(a[k]).lerp(b[k], t)
    const la = LOOKS[PLATES[from]], lb = LOOKS[PLATES[to]]
    for (const k of ['fogAmount', 'glow', 'clouds', 'light', 'key', 'env'] as const) this[k] = la[k] + (lb[k] - la[k]) * t
  }
}

/** Same sun as the Blender scene: 20 degrees right of view, 24 up. */
const az = (20 * Math.PI) / 180, el = (24 * Math.PI) / 180
export const SUN = new Vector3(Math.sin(az) * Math.cos(el), Math.sin(el), -Math.cos(az) * Math.cos(el))

const bump = (x: number, a: number, b: number, c2: number, d: number) => {
  const s = (e0: number, e1: number) => { const v = Math.min(1, Math.max(0, (x - e0) / (e1 - e0))); return v * v * (3 - 2 * v) }
  return s(a, b) * (1 - s(c2, d))
}

export function weather(year: number) {
  const y = ((year % 4) + 4) % 4
  return {
    motes: Math.max(bump(y, -1, -0.5, 0.35, 0.8), bump(y, 3.7, 4, 5, 6)),
    leaves: bump(y, 0.55, 1.0, 1.55, 1.85),
    snow: bump(y, 1.6, 1.95, 2.2, 2.6),
    settled: bump(y, 1.7, 2.0, 2.15, 2.55),
    rain: bump(y, 2.6, 2.95, 3.2, 3.65),
  }
}
