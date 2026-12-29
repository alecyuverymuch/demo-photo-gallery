# Demo photo gallery

[![A camera floating in a summer meadow](public/preview.jpg)](https://alecyuverymuch-gallery.vercel.app)

**[Open the live site](https://alecyuverymuch-gallery.vercel.app)**

A scroll-driven 3D portfolio for a fictional photographer. A forest clearing passes through four seasons while a DSLR turns around, then the page zooms through its viewfinder into a spiral gallery of 16 photos.

## How it works

- The clearing is modelled in Blender and path-traced once per season from the same viewpoint, with a depth map. A shader blends between the renders and adds wind, mist and parallax.
- The oak branches, foreground grass and flowers, rain, snow and falling leaves are drawn live with Three.js.
- One GSAP timeline maps scroll position to everything on screen, so the page plays the same forwards and backwards.
- The camera's rear screen and viewfinder show the live scene, which hides the cut into the gallery.
- Resolution drops automatically on slower machines, and reduced-motion settings are respected.

Built with React, TypeScript, Vite, Three.js and GSAP.

## Run it

Needs Node 26.

```bash
npm install
npm run dev
```

`npm test` checks the scroll timeline. `npm run test:e2e` runs the browser tests in Chrome; set `URL` to the address the dev server prints.

The scripts that generate the artwork are in `scripts/`. Gallery content is in `src/data.ts`.

## Credits

Photos, lighting and textures come from [Poly Haven](https://polyhaven.com) (CC0). Fonts are Archivo and DSEG, both under the SIL Open Font License.
