import { EMAIL, PHOTOS, SEASONS } from '../data'

/** Plain portfolio for browsers that cannot run WebGL. */
export function Fallback() {
  return (
    <main className="plain">
      <h1>Dorota Lis</h1>
      <p>Photographs the same places until they change.</p>
      <p className="plain-note">The 3D clearing could not start in this browser. Reload to try again, or browse the photographs here.</p>
      {SEASONS.map((s) => (
        <section key={s}>
          <h2>{s}</h2>
          <div className="plain-grid">
            {PHOTOS.filter((p) => p.season === s).map((p) => (
              <figure key={p.file}><img src={`/photos/${p.file}.webp`} alt={p.alt} loading="lazy" /><figcaption>{p.title}</figcaption></figure>
            ))}
          </div>
        </section>
      ))}
      <a className="action" href={`mailto:${EMAIL}`}>{EMAIL}</a>
    </main>
  )
}
