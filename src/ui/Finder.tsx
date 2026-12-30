import { forwardRef, useImperativeHandle, useRef } from 'react'
import type { Photo } from '../data'
import type { Frame } from '../scene/Engine'

export interface FinderHandle { track(f: Frame): void }
interface Props { photos: Photo[]; active: boolean; focus: number; onOpen(): void; onFocusPhoto(i: number): void }

/** What you see with your eye to the camera: focus brackets and the exposure readout. */
export const Finder = forwardRef<FinderHandle, Props>(function Finder({ photos, active, focus, onOpen, onFocusPhoto }, ref) {
  const box = useRef<HTMLDivElement>(null)
  const caption = useRef<HTMLDivElement>(null)
  const photo = photos[focus]

  useImperativeHandle(ref, () => ({
    track({ rect, shot, focus: i }) {
      const el = box.current
      if (!el || !caption.current) return
      if (!rect) { el.style.opacity = '0'; return }
      const off = Math.min(1, Math.abs(shot.index - i) * 2)
      const locked = off < 0.42
      const pad = locked ? 10 : 10 + (off - 0.42) * 44
      el.style.opacity = locked ? '1' : String(Math.max(0.25, 1 - off))
      el.style.transform = `translate(${rect.left - pad}px, ${rect.top - pad}px)`
      el.style.width = `${rect.width + pad * 2}px`
      el.style.height = `${rect.height + pad * 2}px`
      el.dataset.locked = String(locked)
      caption.current.dataset.locked = String(locked)
    },
  }), [])

  return (
    <section className="finder" data-active={active} inert={!active} aria-label="Portfolio">
      <h2 className="sr-only">Portfolio</h2>
      <div ref={box} className="brackets" aria-hidden="true"><i /><i /><i /><i /></div>
      <div className="readout">
        <div ref={caption} className="caption" aria-live="polite">
          <strong>{photo.title}</strong>
          <button onClick={onOpen}>Enlarge</button>
        </div>
        <dl className="exposure">
          <div><dt className="sr-only">Shutter</dt><dd>{photo.shutter ?? '----'}</dd></div>
          <div><dt className="sr-only">Aperture</dt><dd>F{photo.aperture ?? '--'}</dd></div>
          <div className="iso"><dt>ISO</dt><dd>{photo.iso ?? '---'}</dd></div>
          <div><dt className="sr-only">Frame</dt><dd>{String(focus + 1).padStart(2, '0')}</dd></div>
        </dl>
      </div>
      <ul className="sr-only">
        {photos.map((p, i) => <li key={p.file}><button onFocus={() => active && onFocusPhoto(i)} onClick={onOpen}>{p.title}. {p.alt}</button></li>)}
      </ul>
    </section>
  )
})
