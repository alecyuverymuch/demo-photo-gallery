// node scripts/shots.mjs <out_dir> [WxH] [progress,progress,...]   needs `npm run dev`
import { chromium } from 'playwright-core'
const [out, size = '1440x900', list = '0,0.115,0.175,0.23,0.345,0.41,0.45,0.52,0.6,1'] = process.argv.slice(2)
const [width, height] = size.split('x').map(Number)
const browser = await chromium.launch({ channel: 'chrome', args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] })
const page = await browser.newPage({ viewport: { width, height }, isMobile: width < 700, hasTouch: width < 700 })
page.on('console', (m) => ['error', 'warning'].includes(m.type()) && console.log(m.type(), m.text().slice(0, 600)))
page.on('pageerror', (e) => console.log('pageerror', e.message))
await page.goto(process.env.URL || 'http://localhost:5174')
await page.waitForSelector('[data-status="ready"]', { timeout: 40000 }).catch(() => console.log('not ready'))
await page.waitForTimeout(1500)
for (const p of list.split(',')) {
  await page.evaluate((v) => scrollTo({ top: v * (document.documentElement.scrollHeight - innerHeight), behavior: 'instant' }), +p)
  await page.waitForTimeout(1700)
  await page.screenshot({ path: `${out}/${width}_${p}.jpg`, type: 'jpeg', quality: 82 })
}
await browser.close()
