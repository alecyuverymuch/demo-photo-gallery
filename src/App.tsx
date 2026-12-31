import { useCallback, useEffect, useRef, useState } from 'react'
import gsap from 'gsap'
import { ScrollTrigger } from 'gsap/ScrollTrigger'
import { flushSync } from 'react-dom'
import { ACTS, CALLS } from './action'
import { OPENINGS } from './cities'
import { EMAIL, VISITS } from './data'
import type { Engine, Frame } from './scene/Engine'
import { momentAt, PLANS, playhead, sameMoment, seasonAt, stopped, type Theme, VH_PER_UNIT } from './timeline'
import { Aperture, CLOSE } from './ui/Aperture'
import { Enlarged } from './ui/Enlarged'
import { Fallback } from './ui/Fallback'
import { Finder, type FinderHandle } from './ui/Finder'

gsap.registerPlugin(ScrollTrigger)

type Phase = 'clearing' | 'approach' | 'finder' | 'contact'
type Status = 'loading' | 'ready' | 'failed'

interface Copy { id: Theme; name: string; loading: string; title: string; text: string; note: string; /** scenes in one round of the scroll */ round: number; /** seconds to watch the whole page, and the longest single trip */ pace: [number, number] }
const BORROWED = 'Dorota Lis is a fictional photographer. Each photograph is by the person credited when you enlarge it, and is used under an open licence.'
const THEMES: Copy[] = [
  { id: 'seasons', name: 'Seasons', loading: 'Loading the clearing', title: 'Every commission runs a full year.', text: 'Four visits to one place, then a set of sixteen prints.', note: 'Dorota Lis is a fictional photographer. The photographs are cropped from Poly Haven panoramas, released under CC0.', round: 4, pace: [18, 8] },
  { id: 'cities', name: 'Cities', loading: 'Loading Times Square', title: 'Every city gets a day and a night.', text: 'Three streets, from the first light to the last sign, then a set of eighteen prints.', note: BORROWED, round: 9, pace: [27, 13] },
  { id: 'action', name: 'Action', loading: 'Loading the arena', title: 'One frame, at the right moment.', text: 'A dunk, a wedding and a race, each stopped at its peak, then a set of eighteen prints.', note: BORROWED, round: 3, pace: [30, 15] },
]
const copyOf = (t: Theme) => THEMES.find((c) => c.id === t)!
const fromAddress = (): Theme => THEMES.find((t) => t.id === new URLSearchParams(location.search).get('theme'))?.id ?? 'seasons'
const progress = () => scrollY / Math.max(1, document.documentElement.scrollHeight - innerHeight)
const wait = (ms: number) => new Promise((r) => setTimeout(r, ms))

export function App() {
  const canvas = useRef<HTMLCanvasElement>(null)
  const track = useRef<HTMLDivElement>(null)
  const engine = useRef<Engine | null>(null)
  const finder = useRef<FinderHandle>(null)
  const trip = useRef<gsap.core.Tween | null>(null)
  const progressText = useRef<HTMLSpanElement>(null)
  const frame = useRef<Frame | null>(null)
  const [status, setStatus] = useState<Status>('loading')
  const [theme, setTheme] = useState<Theme>(fromAddress)
  /** the theme being loaded behind the closed aperture */
  const [next, setNext] = useState<Theme | null>(null)
  const [missed, setMissed] = useState<Theme | null>(null)
  const [hour, setHour] = useState(0)
  const [held, setHeld] = useState(false)
  const [snowy, setSnowy] = useState(false)
  const [phase, setPhase] = useState<Phase>('clearing')
  const [focus, setFocus] = useState(0)
  const [open, setOpen] = useState<{ index: number; from: DOMRect | null } | null>(null)

  const live = useRef(theme)
  const busy = useRef(false)
  const { photos, photoAt, length } = PLANS[theme]

  const goTo = useCallback((p: number, smooth = true) => {
    trip.current?.kill()
    const max = document.documentElement.scrollHeight - innerHeight
    const calm = matchMedia('(prefers-reduced-motion: reduce)').matches
    scrollTo({ top: p * max, behavior: smooth && !calm ? 'smooth' : 'instant' })
  }, [])

  /** Scrolls slowly enough to watch the scene change. Any input hands control back. */
  const travel = useCallback((p: number) => {
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) return goTo(p)
    trip.current?.kill()
    const max = document.documentElement.scrollHeight - innerHeight
    const at = { y: scrollY }
    const [whole, longest] = copyOf(live.current).pace
    const seconds = gsap.utils.clamp(1.2, longest, (Math.abs(p * max - scrollY) / max) * whole)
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
      const action = f.theme === 'action' ? playhead(f.hour, stopped(f.shot)) : null
      setHour(action ? action.scene : Math.round(f.hour) % copyOf(f.theme).round)
      setHeld(!!action && action.held > 0.5)
      setSnowy(f.snowy)
      setFocus(f.focus)
      setPhase(f.shot.outro > 0.35 ? 'contact' : f.shot.zoom > 0.995 ? 'finder' : f.shot.zoom > 0.04 ? 'approach' : 'clearing')
      document.documentElement.style.cursor = f.hovered !== null ? 'pointer' : ''
      finder.current?.track(f)
    }
    const first = live.current
    Promise.all([import('./scene/Engine'), import('./scene/load')])
      .then(async ([{ Engine }, { loadShared, loadWorld, Progress }]) => {
        const files = new Progress((p) => { if (progressText.current) progressText.current.textContent = `${Math.round(p * 100)}%` })
        const [shared, world] = await Promise.all([loadShared(files), loadWorld(first, files)])
        await document.fonts.ready
        if (gone || !canvas.current) return
        engine.current = new Engine(canvas.current, shared, world, onFrame)
        setStatus('ready')
      })
      .catch((e) => { console.error(e); if (!gone) setStatus('failed') })
    return () => { gone = true; engine.current?.dispose(); engine.current = null }
  }, [])

  /** Closes the aperture, changes the world behind it and opens again at the same point in the scroll. */
  const swap = useCallback(async (to: Theme) => {
    const e = engine.current, from = live.current
    if (!e || busy.current || to === from) return
    busy.current = true
    trip.current?.kill()
    const calm = matchMedia('(prefers-reduced-motion: reduce)').matches
    setMissed(null)
    setNext(to)
    try {
      await Promise.all([wait(calm ? 0 : CLOSE * 1000 + 40), e.has(to) ? null : import('./scene/load').then(async ({ loadWorld, Progress }) => {
        const files = new Progress((p) => { if (progressText.current) progressText.current.textContent = `${Math.round(p * 100)}%` })
        const world = await loadWorld(to, files)
        await wait(calm ? 0 : CLOSE * 1000 + 40) // never upload textures while the blades are moving
        e.add(world)
      })])
      const p = sameMoment(progress(), from, to)
      live.current = to
      flushSync(() => { setTheme(to); setFocus(0) })
      e.show(to, p)
      ScrollTrigger.refresh()
      scrollTo({ top: p * (document.documentElement.scrollHeight - innerHeight), behavior: 'instant' })
      const url = new URL(location.href)
      if (to === 'seasons') url.searchParams.delete('theme')
      else url.searchParams.set('theme', to)
      history.replaceState(null, '', url)
      await wait(60)
    } catch (err) {
      console.error(err)
      setMissed(to)
    }
    setNext(null)
    busy.current = false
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
      else goTo(photoAt(i))
    }
    const key = (e: KeyboardEvent) => {
      if (!frame.current?.rect || document.querySelector('dialog[open]')) return
      const d = e.key === 'ArrowRight' ? 1 : e.key === 'ArrowLeft' ? -1 : 0
      if (!d) return
      e.preventDefault()
      goTo(photoAt(Math.min(photos.length - 1, Math.max(0, frame.current.focus + d))))
    }
    addEventListener('pointerdown', down); addEventListener('pointermove', move); addEventListener('pointerup', up)
    addEventListener('click', click); addEventListener('keydown', key)
    return () => {
      removeEventListener('pointerdown', down); removeEventListener('pointermove', move); removeEventListener('pointerup', up)
      removeEventListener('click', click); removeEventListener('keydown', key)
    }
  }, [status, enlarge, goTo, photoAt, photos.length])

  if (status === 'failed') return <Fallback theme={theme} />

  const copy = copyOf(theme)
  const line = theme === 'cities' ? OPENINGS[hour] : theme === 'action' ? CALLS[hour] : VISITS[seasonAt(hour)]
  const scene = theme === 'cities' ? momentAt(hour).city : theme === 'action' ? ACTS[hour]?.name : seasonAt(hour)

  return (
    <div className="page" data-phase={phase} data-theme={theme} data-scene={scene} data-hour={theme === 'cities' ? momentAt(hour).time : undefined} data-frozen={theme === 'action' ? held : undefined} data-snow={snowy} data-status={status}>
      <canvas ref={canvas} className="stage" aria-hidden="true" />

      <header className="bar">
        <button className="wordmark" onClick={() => goTo(0)} tabIndex={phase === 'clearing' ? -1 : 0}>Dorota Lis</button>
        <div className="themes" role="group" aria-label="Theme">
          {THEMES.map((t) => <button key={t.id} aria-pressed={theme === t.id} disabled={status !== 'ready'} onClick={() => swap(t.id)}>{t.name}</button>)}
        </div>
        <nav className="menu" aria-label="Main">
          <button onClick={() => travel(photoAt(0))}>Gallery</button>
          <button onClick={() => goTo(1)}>Contact</button>
        </nav>
      </header>

      <main ref={track} style={{ height: `${(length * VH_PER_UNIT + 1) * 100}vh` }}>
        <section className="intro" inert={phase !== 'clearing'}>
          <h1>Dorota Lis</h1>
          <p key={line}>{line}</p>
          <button className="action" onClick={() => travel(photoAt(0))}>Look through the viewfinder</button>
        </section>

        <Finder ref={finder} photos={photos} active={phase === 'finder'} focus={focus} onOpen={() => enlarge(focus)} onFocusPhoto={(i) => goTo(photoAt(i))} />

        <section className="contact" inert={phase !== 'contact'}>
          <h2>{copy.title}</h2>
          <p>{copy.text}</p>
          <a className="action" href={`mailto:${EMAIL}`}>{EMAIL}</a>
          <small>{copy.note}</small>
        </section>
      </main>

      {open && <Enlarged photos={photos} index={open.index} from={open.from} onClose={() => setOpen(null)} onChange={(i) => { setOpen({ index: i, from: null }); goTo(photoAt(i), false) }} />}

      <Aperture closed={next !== null} />
      {status === 'loading' && <div className="loading" role="status">{copy.loading} <span ref={progressText}>0%</span></div>}
      {next && <div className="loading late" role="status">Loading {next} <span ref={progressText} /></div>}
      {missed && <div className="loading" role="alert">{copyOf(missed).name} did not load. Check your connection and pick it again.</div>}
    </div>
  )
}
