import { useCallback, useEffect, useRef, useState } from 'react'
import gsap from 'gsap'
import { ScrollTrigger } from 'gsap/ScrollTrigger'
import { EMAIL, PHOTOS, type Season, VISITS } from './data'
import type { Engine, Frame } from './scene/Engine'
import { LENGTH, progressForPhoto, VH_PER_UNIT } from './timeline'
import { Enlarged } from './ui/Enlarged'
import { Fallback } from './ui/Fallback'
import { Finder, type FinderHandle } from './ui/Finder'

gsap.registerPlugin(ScrollTrigger)

type Phase = 'clearing' | 'approach' | 'finder' | 'contact'
type Status = 'loading' | 'ready' | 'failed'

export function App() {
  const canvas = useRef<HTMLCanvasElement>(null)
  const track = useRef<HTMLDivElement>(null)
  const engine = useRef<Engine | null>(null)
  const finder = useRef<FinderHandle>(null)
  const trip = useRef<gsap.core.Tween | null>(null)
  const progressText = useRef<HTMLSpanElement>(null)
  const frame = useRef<Frame | null>(null)
  const [status, setStatus] = useState<Status>('loading')
  const [season, setSeason] = useState<Season>('Summer')
  const [snowy, setSnowy] = useState(false)
  const [phase, setPhase] = useState<Phase>('clearing')
  const [focus, setFocus] = useState(0)
  const [open, setOpen] = useState<{ index: number; from: DOMRect | null } | null>(null)

  const goTo = useCallback((p: number, smooth = true) => {
    trip.current?.kill()
    const max = document.documentElement.scrollHeight - innerHeight
    const calm = matchMedia('(prefers-reduced-motion: reduce)').matches
    scrollTo({ top: p * max, behavior: smooth && !calm ? 'smooth' : 'instant' })
  }, [])

  /** Scrolls slowly enough to watch the seasons turn. Any input hands control back. */
  const travel = useCallback((p: number) => {
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) return goTo(p)
    trip.current?.kill()
    const max = document.documentElement.scrollHeight - innerHeight
    const at = { y: scrollY }
    const seconds = gsap.utils.clamp(1.2, 8, (Math.abs(p * max - scrollY) / max) * 18)
    trip.current = gsap.to(at, { y: p * max, duration: seconds, ease: 'sine.inOut', onUpdate: () => scrollTo({ top: at.y, behavior: 'instant' }) })
  }, [goTo])

  useEffect(() => {
    const stop = () => trip.current?.kill()
    const inputs = ['wheel', 'touchstart', 'pointerdown', 'keydown'] as const
    inputs.forEach((e) => addEventListener(e, stop, { passive: true }))
    return () => { stop(); inputs.forEach((e) => removeEventListener(e, stop)) }
  }, [])

  const enlarge = useCallback((index: number) => {
    const r = frame.current?.focus === index ? frame.current.rect : null
    setOpen({ index, from: r ? new DOMRect(r.left, r.top, r.width, r.height) : null })
  }, [])

  // load, then hand the canvas to the engine
  useEffect(() => {
    let gone = false
    const onFrame = (f: Frame) => {
      frame.current = f
      setSeason(f.season)
      setSnowy(f.snowy)
      setFocus(f.focus)
      setPhase(f.shot.outro > 0.35 ? 'contact' : f.shot.zoom > 0.995 ? 'finder' : f.shot.zoom > 0.04 ? 'approach' : 'clearing')
      document.documentElement.style.cursor = f.hovered !== null ? 'pointer' : ''
      finder.current?.track(f)
    }
    const scene = Promise.all([import('./scene/Engine'), import('./scene/load')])
    scene.then(([, { loadAssets }]) => loadAssets((p) => { if (progressText.current) progressText.current.textContent = `${Math.round(p * 100)}%` }))
      .then(async (assets) => {
        const [{ Engine }] = await scene
        await document.fonts.ready
        if (gone || !canvas.current) return
        engine.current = new Engine(canvas.current, assets, onFrame)
        setStatus('ready')
      })
      .catch((e) => { console.error(e); if (!gone) setStatus('failed') })
    return () => { gone = true; engine.current?.dispose(); engine.current = null }
  }, [])

  useEffect(() => {
    if (status !== 'ready') return
    const st = ScrollTrigger.create({
      trigger: track.current, start: 'top top', end: 'bottom bottom',
      onUpdate: (s) => engine.current?.scroll(s.progress),
      onRefresh: (s) => engine.current?.scroll(s.progress),
    })
    engine.current?.scroll(st.progress)
    return () => st.kill()
  }, [status])

  // click a print to bring it round, click the one in focus to enlarge it; drag to spin
  useEffect(() => {
    if (status !== 'ready') return
    let start: { x: number; y: number; scroll: number; moved: boolean } | null = null
    const ui = (t: EventTarget | null) => t instanceof Element && !!t.closest('a, button, dialog')
    const down = (e: PointerEvent) => {
      if (e.button !== 0 || e.pointerType === 'touch' || ui(e.target)) return
      start = { x: e.clientX, y: e.clientY, scroll: scrollY, moved: false }
    }
    const move = (e: PointerEvent) => {
      if (!start || !frame.current?.rect) return
      const dx = start.x - e.clientX
      if (Math.abs(dx) > 6) start.moved = true
      if (start.moved) scrollTo({ top: start.scroll + dx * 2.2, behavior: 'instant' })
    }
    const up = () => { const s = start; start = null; if (s?.moved) addEventListener('click', (e) => e.stopPropagation(), { capture: true, once: true }) }
    const click = (e: MouseEvent) => {
      if (ui(e.target) || !frame.current?.rect) return
      const i = engine.current?.hit(e.clientX, e.clientY)
      if (i == null) return
      if (i === frame.current.focus) enlarge(i)
      else goTo(progressForPhoto(i))
    }
    const key = (e: KeyboardEvent) => {
      if (!frame.current?.rect || document.querySelector('dialog[open]')) return
      const d = e.key === 'ArrowRight' ? 1 : e.key === 'ArrowLeft' ? -1 : 0
      if (!d) return
      e.preventDefault()
      goTo(progressForPhoto(Math.min(PHOTOS.length - 1, Math.max(0, frame.current.focus + d))))
    }
    addEventListener('pointerdown', down); addEventListener('pointermove', move); addEventListener('pointerup', up)
    addEventListener('click', click); addEventListener('keydown', key)
    return () => {
      removeEventListener('pointerdown', down); removeEventListener('pointermove', move); removeEventListener('pointerup', up)
      removeEventListener('click', click); removeEventListener('keydown', key)
    }
  }, [status, enlarge, goTo])

  if (status === 'failed') return <Fallback />

  return (
    <div className="page" data-phase={phase} data-season={season} data-snow={snowy} data-status={status}>
      <canvas ref={canvas} className="stage" aria-hidden="true" />

      <header className="bar">
        <button className="wordmark" onClick={() => goTo(0)} tabIndex={phase === 'clearing' ? -1 : 0}>Dorota Lis</button>
        <nav className="menu" aria-label="Main">
          <button onClick={() => travel(progressForPhoto(0))}>Gallery</button>
          <button onClick={() => goTo(1)}>Contact</button>
        </nav>
      </header>

      <main ref={track} style={{ height: `${(LENGTH * VH_PER_UNIT + 1) * 100}vh` }}>
        <section className="intro" inert={phase !== 'clearing'}>
          <h1>Dorota Lis</h1>
          <p key={season}>{VISITS[season]}</p>
          <button className="action" onClick={() => travel(progressForPhoto(0))}>Look through the viewfinder</button>
        </section>

        <Finder ref={finder} active={phase === 'finder'} focus={focus} onOpen={() => enlarge(focus)} onFocusPhoto={(i) => goTo(progressForPhoto(i))} />

        <section className="contact" inert={phase !== 'contact'}>
          <h2>Every commission runs a full year.</h2>
          <p>Four visits to one place, then a set of sixteen prints.</p>
          <a className="action" href={`mailto:${EMAIL}`}>{EMAIL}</a>
          <small>Dorota Lis is a fictional photographer. The photographs are cropped from Poly Haven panoramas, released under CC0.</small>
        </section>
      </main>

      {open && <Enlarged index={open.index} from={open.from} onClose={() => setOpen(null)} onChange={(i) => { setOpen({ index: i, from: null }); goTo(progressForPhoto(i), false) }} />}

      {status === 'loading' && <div className="loading" role="status">Loading the clearing <span ref={progressText}>0%</span></div>}
    </div>
  )
}
