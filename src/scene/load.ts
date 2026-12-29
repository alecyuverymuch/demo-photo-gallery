import { LinearSRGBColorSpace, LoadingManager, NoColorSpace, type Texture, TextureLoader } from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { HDRLoader } from 'three/examples/jsm/loaders/HDRLoader.js'
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js'
import { PHOTOS } from '../data'
import type { Assets } from './Engine'
import { PLATES } from './look'

export async function loadAssets(onProgress: (p: number) => void): Promise<Assets> {
  let done = 0
  const total = PLATES.length + PHOTOS.length + 7
  const step = <T,>(p: Promise<T>) => p.then((v) => { onProgress(++done / total); return v })
  const manager = new LoadingManager()
  const tl = new TextureLoader(manager)
  const tex = async (url: string, space: string = NoColorSpace, premultiply = false): Promise<Texture> => {
    const t = await tl.loadAsync(url)
    t.colorSpace = space as Texture['colorSpace']
    t.premultiplyAlpha = premultiply
    return t
  }
  const get = async (url: string) => { const r = await fetch(url); if (!r.ok) throw new Error(`${url} returned ${r.status}`); return r }

  const [plates, photos, depth, bark, leather, env, dslr, boughs, boughsBin] = await Promise.all([
    Promise.all(PLATES.map((p) => step(tex(`/plates/${p}.webp`, NoColorSpace, true)))),
    Promise.all(PHOTOS.map((p) => step(tex(`/photos/${p.file}.webp`)))),
    step(tex('/plates/depth.webp')),
    step(tex('/textures/bark.webp')),
    step(tex('/textures/leather.webp', LinearSRGBColorSpace)),
    step(new HDRLoader(manager).loadAsync('/textures/meadow.hdr')),
    step(new GLTFLoader(manager).setMeshoptDecoder(MeshoptDecoder).loadAsync('/models/dslr.glb')),
    step(get('/models/boughs.json').then((r) => r.json())),
    step(get('/models/boughs.bin').then((r) => r.arrayBuffer())),
  ])
  return { plates, photos, depth, bark, leather, env, dslr, boughs, boughsBin }
}
