import { type DataTexture, LinearSRGBColorSpace, NoColorSpace, type Texture, TextureLoader } from 'three'
import { type GLTF, GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { HDRLoader } from 'three/examples/jsm/loaders/HDRLoader.js'
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js'
import { ACTS } from '../action'
import { PLANS, type Theme } from '../timeline'
import type { BoughMeta } from './Boughs'
import { CITY_KEYS, HOURS } from './City'
import { PLATES } from './look'
import { bitmapTexture, type Reel } from './Reel'

export interface Shared { leather: Texture; env: DataTexture; dslr: GLTF; meta: BoughMeta }
export interface SeasonAssets { theme: 'seasons'; photos: Texture[]; plates: Texture[]; depth: Texture; bark: Texture; boughs: ArrayBuffer }
export interface CityAssets { theme: 'cities'; photos: Texture[]; plates: Texture[]; depths: Texture[]; alt: Texture[] }
export interface ActionAssets { theme: 'action'; photos: Texture[]; reels: Reel[]; stills: Texture[]; depths: Texture[]; tall: boolean }
export type WorldAssets = SeasonAssets | CityAssets | ActionAssets

const loader = new TextureLoader()
const tex = async (url: string, space: string = NoColorSpace, premultiply = false): Promise<Texture> => {
  const t = await loader.loadAsync(url)
  t.colorSpace = space as Texture['colorSpace']
  t.premultiplyAlpha = premultiply
  return t
}
const get = async (url: string) => { const r = await fetch(url); if (!r.ok) throw new Error(`${url} returned ${r.status}`); return r }

/** Counts finished files so the loading text can show how far along it is. */
export class Progress {
  private done = 0
  private total = 0
  constructor(private report: (p: number) => void) {}
  step = <T,>(p: Promise<T>) => { this.total++; return p.then((v) => { this.report(++this.done / this.total); return v }) }
}

/** The camera and its light, used by every theme. */
export async function loadShared({ step }: Progress): Promise<Shared> {
  const [leather, env, dslr, meta] = await Promise.all([
    step(tex('/textures/leather.webp', LinearSRGBColorSpace)),
    step(new HDRLoader().loadAsync('/textures/meadow.hdr')),
    step(new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync('/models/dslr.glb')),
    step(get('/models/boughs.json').then((r) => r.json())),
  ])
  return { leather, env, dslr, meta }
}

export async function loadWorld(theme: Theme, { step }: Progress): Promise<WorldAssets> {
  const prints = Promise.all(PLANS[theme].photos.map((p) => step(tex(`/photos/${p.file}.webp`))))
  if (theme === 'cities') {
    const plate = (n: string) => step(tex(`/plates/cities/${n}.webp`))
    const [photos, plates, depths, alt] = await Promise.all([
      prints,
      Promise.all(CITY_KEYS.flatMap((c) => HOURS.map((h) => plate(`${c}_${h}`)))),
      Promise.all(CITY_KEYS.map((c) => plate(`${c}_depth`))),
      Promise.all(['times_altday', 'times_altnight'].map(plate)),
    ])
    return { theme, photos, plates, depths, alt }
  }
  if (theme === 'action') {
    // upright screens get their own crop around the subject, which is also a third of the download
    const tall = innerHeight > innerWidth, dir = `/action/${tall ? 'tall' : 'wide'}`
    const calm = matchMedia('(prefers-reduced-motion: reduce)').matches
    const file = (key: string, n: string | number) => get(`${dir}/${key}_${n}.webp`).then((r) => r.blob())
    const reels = ACTS.map((a): Reel => ({ frames: Array(a.frames).fill(null), peak: a.peak }))
    const fill = (i: number, wrap: <T>(p: Promise<T>) => Promise<T>) => Promise.all(reels[i].frames.map((_, f) => (f === ACTS[i].peak ? null : wrap(file(ACTS[i].key, f)).then((b) => { reels[i].frames[f] = b }))))
    const [photos, stills, depths] = await Promise.all([
      prints,
      Promise.all(ACTS.map((a) => step(file(a.key, 'peak').then((b) => createImageBitmap(b, { premultiplyAlpha: 'none', colorSpaceConversion: 'none' })).then(bitmapTexture)))),
      Promise.all(ACTS.map((a) => step(tex(`${dir}/${a.key}_depth.webp`)))),
      calm ? null : fill(0, step),
    ])
    // the other two arrive while the first one plays; a frame that never comes is covered by its neighbour
    if (!calm) void fill(1, (p) => p).then(() => fill(2, (p) => p)).catch((e) => console.warn('Some frames did not load.', e))
    return { theme, photos, reels, stills, depths, tall }
  }
  const [photos, plates, depth, bark, boughs] = await Promise.all([
    prints,
    Promise.all(PLATES.map((p) => step(tex(`/plates/${p}.webp`, NoColorSpace, true)))),
    step(tex('/plates/depth.webp')),
    step(tex('/textures/bark.webp')),
    step(get('/models/boughs.bin').then((r) => r.arrayBuffer())),
  ])
  return { theme, photos, plates, depth, bark, boughs }
}
