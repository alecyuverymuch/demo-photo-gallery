import { useCallback, useEffect, useLayoutEffect, useRef } from 'react'
import gsap from 'gsap'
import type { Photo } from '../data'

interface Props { photos: Photo[]; index: number; from: DOMRect | null; onClose(): void; onChange(i: number): void }

export function Enlarged({ photos, index, from, onClose, onChange }: Props) {
  const dialog = useRef<HTMLDialogElement>(null)
  const img = useRef<HTMLImageElement>(null)
  const origin = useRef(from)
  const photo = photos[index]
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches

  // the print lifts off the spiral from exactly where it was
  useLayoutEffect(() => {
    const d = dialog.current!
    d.showModal()
    document.documentElement.classList.add('held')
    if (calm) return () => document.documentElement.classList.remove('held')
    const ctx = gsap.context(() => {
      gsap.from(d, { '--dim': 0, duration: 0.45, ease: 'power2.out' })
      const o = origin.current, r = img.current!.getBoundingClientRect()
      if (o && r.width) gsap.from(img.current, { x: o.left + o.width / 2 - r.left - r.width / 2, y: o.top + o.height / 2 - r.top - r.height / 2, scale: o.width / r.width, duration: 0.7, ease: 'expo.out' })
      gsap.from('.enlarged-foot', { autoAlpha: 0, y: 12, duration: 0.5, delay: 0.15, ease: 'expo.out' })
    }, d)
    return () => { ctx.revert(); document.documentElement.classList.remove('held') }
  }, [calm])

  const close = useCallback(() => {
    if (calm) return onClose()
    gsap.to(dialog.current, { '--dim': 0, opacity: 0, duration: 0.22, ease: 'power2.in', onComplete: onClose })
  }, [calm, onClose])
  const step = useCallback((d: number) => onChange((index + d + photos.length) % photos.length), [index, onChange, photos.length])

  useEffect(() => {
    const key = (e: KeyboardEvent) => { if (e.key === 'ArrowRight') step(1); if (e.key === 'ArrowLeft') step(-1) }
    addEventListener('keydown', key)
    return () => removeEventListener('keydown', key)
  }, [step])

  return (
    <dialog ref={dialog} className="enlarged" aria-label={photo.title} onCancel={(e) => { e.preventDefault(); close() }}
      onClick={(e) => { if (e.target === dialog.current) close() }}>
      <img ref={img} src={`/photos/${photo.file}.webp`} alt={photo.alt} width={photo.portrait ? 1024 : 1440} height={photo.portrait ? 1280 : 960} />
      <div className="enlarged-foot">
        <p><strong>{photo.title}</strong> <span>{photo.set}{photo.shutter && `, ${photo.shutter} s at f/${photo.aperture}`}</span>
          {photo.credit && <a href={photo.credit.page} target="_blank" rel="noreferrer">Photo by {photo.credit.by}, {photo.credit.licence}, cropped</a>}</p>
        <div>
          <button onClick={() => step(-1)}>Previous</button>
          <button onClick={() => step(1)}>Next</button>
          <button onClick={close} autoFocus>Close</button>
        </div>
      </div>
    </dialog>
  )
}
