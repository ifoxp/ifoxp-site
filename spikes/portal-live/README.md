# Living Midgard

The whole world live in WebGL2 (three.js r170, plain ES modules, no build step). On the web: https://ifoxp.top/test2/

- `world.html` - the one world, seen from the summit; `index.html` - the gate; `falls.html` - the falls with the games
- `js/world/` - land, wood, ruins, the high fall; `js/falls/` - water, mist, figures in the water; `js/*.js` - shared
- `studio.html?m=world/file.js&e=0,1.7,12` - one module's `demo(scene)` on a bare snowfield in the world's own light
- `tools/giants.py` - sculpts the ruins into `geo/*.bin`; `../../tools/test2-on.sh` - switches /test2 on
