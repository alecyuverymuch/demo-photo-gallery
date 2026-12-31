# Demo photo gallery

[![A camera floating in a summer meadow](public/preview.jpg)](https://alecyuverymuch-gallery.vercel.app)

**[Open the live site](https://alecyuverymuch-gallery.vercel.app)**

A scroll-driven 3D portfolio for a fictional photographer. The scene behind a DSLR changes while the camera turns around, then the page zooms through its viewfinder into a spiral gallery. The menu switches between three themes:

- **Seasons**: a forest clearing through summer, fall, winter and spring, with 16 prints.
- **Cities**: [Times Square, Jiufen and Las Ramblas](https://alecyuverymuch-gallery.vercel.app/?theme=cities), each from day to sunset to night, with 18 prints.
- **Action**: [a dunk, a wedding jump and a race](https://alecyuverymuch-gallery.vercel.app/?theme=action), each freezing at its peak as the shutter fires, with 18 prints.

## How it works

- Seasons and Cities: every scene is modelled in Blender and path-traced from one viewpoint, once per season or time of day, with a depth map. Shaders blend between the renders and add parallax, wind and mist, changing billboards, swaying lanterns, and lights that come on one after another.
- Action: each scene is 48 path-traced frames tied to the scroll, so scrolling back rewinds it. Only the frames near the current position are held in memory. Phones get smaller, upright crops.
- Switching theme closes a lens aperture, loads the other scene and reopens at the same point in the scroll. A theme's files load only when you pick it.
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

The scripts that generate the artwork are in `scripts/`. Gallery content is in `src/data.ts`, `src/cities.ts` and `src/action.ts`.

## Credits

The Seasons photos, and the lighting, textures and props in all three themes, come from [Poly Haven](https://polyhaven.com) (CC0). The Cities and Action photos come from Wikimedia Commons under CC BY, CC0 or public domain; the photographer is credited on each enlarged print and listed in `src/cities.ts` and `src/action.ts`. The people in the Action scenes are built from [MakeHuman](https://static.makehumancommunity.org) assets (CC0). The dunk motion is adapted from the [CMU Graphics Lab Motion Capture Database](http://mocap.cs.cmu.edu). The billboards, shop signs, teams and racing sponsors are invented. Fonts are Archivo and DSEG, both under the SIL Open Font License.
