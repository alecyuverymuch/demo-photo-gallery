import { useLayoutEffect, useRef } from 'react'
import gsap from 'gsap'

const BLADES = 9
const STEP = (Math.PI * 2) / BLADES
/** far enough out that the open iris clears the corners of any screen */
const OPEN = 160
const REACH = 420
const BOW = 330
/** how long the blades take to meet, in seconds */
export const CLOSE = 0.44

const at = (r: number, a: number) => [Math.cos(a) * r, Math.sin(a) * r] as const

/** One blade: a side of the opening, and everything between that side and the next one, extended outwards. */
function blade(k: number, r: number, twist: number) {
  const a = k * STEP + twist
  const [x0, y0] = at(r, a), [x1, y1] = at(r, a + STEP)
  const [dx0, dy0] = at(REACH, a - STEP / 2 + Math.PI / 2), [dx1, dy1] = at(REACH, a + STEP / 2 + Math.PI / 2)
  // both long edges bow the same way, so neighbouring blades fit without a gap
  return `M${x0} ${y0}L${x1} ${y1}A${BOW} ${BOW} 0 0 1 ${x1 + dx1} ${y1 + dy1}L${x0 + dx0} ${y0 + dy0}A${BOW} ${BOW} 0 0 0 ${x0} ${y0}Z`
}

/** Lens blades that close over the page while the scene behind them changes. */
export function Aperture({ closed }: { closed: boolean }) {
  const svg = useRef<SVGSVGElement>(null)
  const iris = useRef({ r: OPEN })

  useLayoutEffect(() => {
    const el = svg.current!, s = iris.current
    const paths = el.querySelectorAll('path')
    const draw = () => {
      el.style.visibility = s.r > OPEN - 0.01 ? 'hidden' : 'visible'
      const twist = (1 - s.r / OPEN) * 1.5
      paths.forEach((p, k) => p.setAttribute('d', blade(k, s.r, twist)))
    }
    const calm = matchMedia('(prefers-reduced-motion: reduce)').matches
    const tween = gsap.to(s, { r: closed ? 0 : OPEN, duration: calm ? 0 : closed ? CLOSE : 0.8, ease: closed ? 'power2.in' : 'power2.inOut', onUpdate: draw, onComplete: draw })
    draw()
    return () => { tween.kill() }
  }, [closed])

  return (
    <svg ref={svg} className="aperture" data-closed={closed} viewBox="-100 -100 200 200" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
      {Array.from({ length: BLADES }, (_, k) => <path key={k} style={{ fill: `hsl(150 6% ${9 + 5 * Math.cos(k * STEP + 0.9)}%)` }} />)}
    </svg>
  )
}
