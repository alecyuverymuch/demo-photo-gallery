import { EMAIL } from '../data'
import { PLANS, type Theme } from '../timeline'

/** Plain portfolio for browsers that cannot run WebGL. */
export function Fallback({ theme }: { theme: Theme }) {
  const { photos } = PLANS[theme]
  return (
    <main className="plain">
      <h1>Dorota Lis</h1>
      <p>{theme === 'action' ? 'Photographs the moment everything stops.' : 'Photographs the same places until they change.'}</p>
      <p className="plain-note">The 3D scene could not start in this browser. Reload to try again, or browse the photographs here.</p>
      {[...new Set(photos.map((p) => p.set))].map((s) => (
        <section key={s}>
          <h2>{s}</h2>
          <div className="plain-grid">
            {photos.filter((p) => p.set === s).map((p) => (
              <figure key={p.file}>
                <img src={`/photos/${p.file}.webp`} alt={p.alt} loading="lazy" />
                <figcaption>{p.title}{p.credit && <>. <a href={p.credit.page}>Photo by {p.credit.by}, {p.credit.licence}, cropped</a></>}</figcaption>
              </figure>
            ))}
          </div>
        </section>
      ))}
      <a className="action" href={`mailto:${EMAIL}`}>{EMAIL}</a>
    </main>
  )
}
