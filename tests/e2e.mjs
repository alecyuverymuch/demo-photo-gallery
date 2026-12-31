// Browser checks: node tests/e2e.mjs   (needs the dev or preview server; URL overrides the address)
import assert from 'node:assert/strict'
import { chromium } from 'playwright-core'
const URL = process.env.URL || 'http://localhost:5174'
const browser = await chromium.launch({ channel: 'chrome', args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] })
const errors = []
const open = async (opts, path = '') => {
  const page = await (await browser.newContext(opts)).newPage()
  page.on('pageerror', (e) => errors.push(e.message))
  page.on('console', (m) => m.type() === 'error' && errors.push(m.text()))
  await page.goto(URL + path)
  await page.waitForSelector('[data-status="ready"]', { timeout: 30000 })
  return page
}
const at = (page, p) => page.evaluate((v) => scrollTo({ top: v * (document.documentElement.scrollHeight - innerHeight), behavior: 'instant' }), p)
const title = (page) => page.locator('.caption strong').textContent()
const phase = (page, v, timeout = 8000) => page.waitForSelector(`[data-phase="${v}"]`, { timeout })

const desktop = async () => {
  const page = await open({ viewport: { width: 1440, height: 900 } })
  assert.equal(await page.getByRole('button', { name: 'Seasons' }).getAttribute('aria-pressed'), 'true', 'opens on the seasons')
  const gallery = page.locator('.menu').getByRole('button', { name: 'Gallery' })
  // scrolling during the trip hands control back
  await gallery.click()
  await page.waitForTimeout(700)
  await page.mouse.wheel(0, 10)
  await page.waitForTimeout(400)
  const paused = await page.evaluate(() => scrollY)
  await page.waitForTimeout(500)
  assert.ok(Math.abs((await page.evaluate(() => scrollY)) - paused) < 5, 'wheel stops the trip')
  await at(page, 0)
  await page.waitForSelector('[data-scene="Summer"]')
  // left alone, it plays every season on the way to the first print
  await page.evaluate(() => { window.seen = []; new MutationObserver(() => window.seen.push(document.querySelector('.page').dataset.scene)).observe(document.querySelector('.page'), { attributeFilter: ['data-scene'] }) })
  await gallery.click()
  await page.waitForSelector('[data-phase="finder"]', { timeout: 15000 })
  assert.deepEqual(await page.evaluate(() => window.seen), ['Fall', 'Winter', 'Spring'])
  await page.waitForFunction(() => document.querySelector('.brackets')?.dataset.locked === 'true')
  await page.waitForTimeout(1200)
  const first = await title(page)
  assert.equal(first, 'Pines, before the fog lifted', 'arrives at the first print')
  await page.keyboard.press('ArrowRight')
  await page.waitForFunction((t) => document.querySelector('.caption strong').textContent !== t, first)
  await page.waitForTimeout(1500)
  const second = await title(page)
  await page.mouse.click(720, 420)
  await page.waitForSelector('dialog[open]')
  assert.equal(await page.locator('.enlarged strong').textContent(), second, 'clicking the focused print enlarges it')
  await page.waitForTimeout(900)
  if (process.env.SHOT) await page.screenshot({ path: process.env.SHOT })
  await page.keyboard.press('ArrowRight')
  assert.notEqual(await page.locator('.enlarged strong').textContent(), second, 'arrow moves to the next print')
  await page.keyboard.press('Escape')
  await page.waitForSelector('dialog', { state: 'detached' })
  await page.waitForTimeout(1200)
  const before = await page.evaluate(() => scrollY)
  await page.mouse.move(900, 420); await page.mouse.down(); await page.mouse.move(600, 420, { steps: 8 }); await page.mouse.up()
  assert.ok((await page.evaluate(() => scrollY)) > before + 300, 'dragging spins the spiral')
  assert.equal(await page.locator('dialog').count(), 0, 'a drag is not a click')
  await page.getByRole('button', { name: 'Contact' }).click()
  await phase(page, 'contact')
  console.log('desktop ok')
}
const progress = (page) => page.evaluate(() => scrollY / (document.documentElement.scrollHeight - innerHeight))
const open_ = '.aperture[data-closed="false"]'
const cities = async () => {
  const page = await open({ viewport: { width: 1440, height: 900 } })
  const asked = []
  page.on('request', (r) => asked.push(r.url()))
  assert.ok(!(await page.evaluate(() => performance.getEntriesByType('resource').some((r) => r.name.includes('/plates/cities/')))), 'the cities load only when picked')
  // halfway to the back of the camera in one theme is halfway in the other
  await at(page, 0.18); await page.waitForTimeout(900)
  const start = await progress(page)
  await page.getByRole('button', { name: 'Cities' }).click()
  await page.waitForSelector('[data-theme="cities"]', { timeout: 30000 })
  await page.waitForSelector(open_, { state: 'attached' })
  assert.ok(asked.some((u) => u.includes('/plates/cities/')))
  assert.ok(page.url().endsWith('?theme=cities'), 'the address opens the same theme')
  await page.getByRole('button', { name: 'Seasons' }).click()
  await page.waitForSelector('[data-theme="seasons"]')
  await page.waitForSelector(open_, { state: 'attached' })
  assert.ok(Math.abs((await progress(page)) - start) < 0.005, 'switching there and back keeps your place')
  await page.context().close()
  // a direct link, then every city by day and night on the way to the prints
  const direct = await open({ viewport: { width: 1440, height: 900 } }, '/?theme=cities')
  await direct.evaluate(() => { const el = document.querySelector('.page'), note = () => { const s = `${el.dataset.scene} ${el.dataset.hour}`; if (window.seen.at(-1) !== s) window.seen.push(s) }; window.seen = []; note(); new MutationObserver(note).observe(el, { attributeFilter: ['data-scene', 'data-hour'] }) })
  await direct.locator('.menu').getByRole('button', { name: 'Gallery' }).click()
  await phase(direct, 'finder', 25000)
  await direct.waitForFunction(() => document.querySelector('.brackets')?.dataset.locked === 'true')
  assert.deepEqual((await direct.evaluate(() => window.seen)).slice(0, 9), ['Times Square', 'Jiufen', 'Las Ramblas'].flatMap((c) => ['day', 'sunset', 'night'].map((h) => `${c} ${h}`)))
  await direct.waitForTimeout(1200)
  await direct.getByRole('button', { name: 'Enlarge' }).click()
  await direct.waitForSelector('dialog[open]')
  assert.match(await direct.locator('.enlarged a').textContent(), /^Photo by .+, (CC|public)/, 'every borrowed photograph is credited')
  if (process.env.SHOT) { await direct.waitForTimeout(900); await direct.screenshot({ path: process.env.SHOT.replace('.', '-city.') }) }
  await direct.context().close()
  // a theme that cannot load leaves you where you were
  const broken = await browser.newContext(); const b = await broken.newPage()
  await b.route('**/plates/cities/**', (r) => r.abort())
  await b.goto(URL); await b.waitForSelector('[data-status="ready"]', { timeout: 30000 })
  await b.getByRole('button', { name: 'Cities' }).click()
  await b.waitForSelector('[role="alert"]')
  assert.equal(await b.locator('.page').getAttribute('data-theme'), 'seasons')
  console.log('cities ok')
}
const action = async () => {
  const page = await open({ viewport: { width: 1440, height: 900 } }, '/?theme=action')
  await page.evaluate(() => { const el = document.querySelector('.page'), note = () => { const s = `${el.dataset.scene}${el.dataset.frozen === 'true' ? ' frozen' : ''}`; if (window.seen.at(-1) !== s) window.seen.push(s) }; window.seen = []; note(); new MutationObserver(note).observe(el, { attributeFilter: ['data-scene', 'data-frozen'] }) })
  await page.locator('.menu').getByRole('button', { name: 'Gallery' }).click()
  await phase(page, 'finder', 25000)
  await page.waitForFunction(() => document.querySelector('.brackets')?.dataset.locked === 'true')
  assert.deepEqual((await page.evaluate(() => window.seen)).slice(0, 8), ['Dunk', 'Dunk frozen', 'Dunk', 'Wedding', 'Wedding frozen', 'Wedding', 'Race', 'Race frozen'])
  await page.mouse.wheel(0, 10) // takes over from the automatic trip
  await page.waitForTimeout(300)
  await at(page, 0)
  await page.waitForSelector('[data-scene="Dunk"][data-frozen="false"]')
  await page.context().close()
  console.log('action ok')
}
const phone = async (path) => {
  const page = await open({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, deviceScaleFactor: 2 }, path)
  for (const p of [0, 0.5, 1]) {
    await at(page, p); await page.waitForTimeout(900)
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), `no sideways scroll at ${p}`)
  }
  console.log('phone ok')
}
const calm = async () => {
  const page = await open({ viewport: { width: 1000, height: 700 }, reducedMotion: 'reduce' })
  await page.getByRole('button', { name: 'Look through the viewfinder' }).click()
  await phase(page, 'finder')
  await page.getByRole('button', { name: 'Cities' }).click()
  await page.waitForSelector('[data-theme="cities"]', { timeout: 30000 })
  await phase(page, 'finder')
  console.log('reduced motion ok')
}
try {
  await Promise.all([desktop(), cities(), phone(''), phone('/?theme=cities'), action(), phone('/?theme=action'), calm()])
  assert.deepEqual(errors, [])
  console.log('no console errors')
} finally { await browser.close() }
