import { LinearFilter, NoColorSpace, Texture } from 'three'

/** Frames kept as compressed files. Only those near the one on screen are ever decoded. */
export interface Reel { frames: (Blob | null)[]; peak: number }

const HELD = 9 // decoded frames kept at once, about 50 MB of graphics memory
const BUSY = 3

interface Held { tex: Texture; reel: number; frame: number; used: number }

/** Shows the wanted frame, or the closest one that is ready, and decodes ahead in the direction of travel. */
export class Player {
  private held: Held[] = []
  private pending = new Set<string>()
  private clock = 0
  private last = [0, 0]
  private way = 1
  private gone = false

  /** @param stills the frozen frame of each reel, always decoded */
  constructor(private reels: Reel[], private stills: Texture[]) {}

  frame(reel: number, frame: number): Texture {
    const { peak, frames } = this.reels[reel]
    if (this.last[0] === reel && frame !== this.last[1]) this.way = Math.sign(frame - this.last[1])
    this.last = [reel, frame]
    this.clock++
    for (const d of [0, 1, 2, 3, -1]) {
      const f = frame + d * this.way
      if (f >= 0 && f < frames.length && f !== peak) this.decode(reel, f)
    }
    if (frame === peak) return this.stills[reel]
    let best: Held | null = null
    for (const h of this.held) if (h.reel === reel && (!best || Math.abs(h.frame - frame) < Math.abs(best.frame - frame))) best = h
    if (!best || Math.abs(best.frame - frame) > Math.abs(peak - frame)) return this.stills[reel]
    best.used = this.clock
    return best.tex
  }

  private decode(reel: number, frame: number) {
    const key = `${reel}/${frame}`, blob = this.reels[reel].frames[frame]
    if (!blob || this.pending.size >= BUSY || this.pending.has(key) || this.held.some((h) => h.reel === reel && h.frame === frame)) return
    this.pending.add(key)
    createImageBitmap(blob, { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }).then((bitmap) => {
      if (this.gone) return bitmap.close()
      this.held.sort((a, b) => b.used - a.used)
      while (this.held.length >= HELD) drop(this.held.pop()!.tex)
      this.held.push({ tex: bitmapTexture(bitmap), reel, frame, used: this.clock })
    }).catch(() => { this.reels[reel].frames[frame] = null }).finally(() => this.pending.delete(key))
  }

  dispose() { this.gone = true; for (const h of this.held) drop(h.tex); this.held = [] }
}

const drop = (t: Texture) => { (t.image as ImageBitmap).close(); t.dispose() }

export function bitmapTexture(bitmap: ImageBitmap) {
  const t = new Texture(bitmap)
  t.flipY = false // browsers cannot flip a decoded bitmap on upload; the shader reads it upside down instead
  t.colorSpace = NoColorSpace
  t.generateMipmaps = false
  t.minFilter = t.magFilter = LinearFilter
  t.needsUpdate = true
  return t
}
