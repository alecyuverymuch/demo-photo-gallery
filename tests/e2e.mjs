// Browser checks: node tests/e2e.mjs   (needs the dev or preview server; URL overrides the address)
import assert from 'node:assert/strict'
import { chromium } from 'playwright-core'
const URL = process.env.URL || 'http://localhost:5174'
const browser = await chromium.launch({ channel: 'chrome', args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] })
const errors = []
const open = async (opts) => {
  const page = await (await browser.newContext(opts)).newPage()
  page.on('pageerror', (e) => errors.push(e.message))
  page.on('console', (m) => m.type() === 'error' && errors.push(m.text()))
  await page.goto(URL)
  await page.waitForSelector('[data-status="ready"]', { timeout: 30000 })
  return page
}
const at = (page, p) => page.evaluate((v) => scrollTo({ top: v * (document.documentElement.scrollHeight - innerHeight), behavior: 'instant' }), p)
const title = (page) => page.locator('.caption strong').textContent()
const phase = (page, v) => page.waitForSelector(`[data-phase="${v}"]`, { timeout: 8000 })

const desktop = async () => {
  const page = await open({ viewport: { width: 1440, height: 900 } })
  assert.equal(await page.locator('.bar').getByText('Winter').count(), 0, 'no season menu')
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
  await page.waitForSelector('[data-season="Summer"]')
  // left alone, it plays every season on the way to the first print
  await page.evaluate(() => { window.seen = []; new MutationObserver(() => window.seen.push(document.querySelector('.page').dataset.season)).observe(document.querySelector('.page'), { attributeFilter: ['data-season'] }) })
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
const phone = async () => {
  const page = await open({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, deviceScaleFactor: 2 })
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
  console.log('reduced motion ok')
}
try {
  await Promise.all([desktop(), phone(), calm()])
  assert.deepEqual(errors, [])
  console.log('no console errors')
} finally { await browser.close() }
