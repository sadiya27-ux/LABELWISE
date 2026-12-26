# UI reference review
The references were checked out separately from the Flask application. The classless CSS variants were tested as global overlays on the mobile barcode screen. The starter templates were reviewed as design references, not installed as application dependencies.
 
| Reference | Source | Use |
|---|---|---|
| Pico | https://github.com/picocss/pico | Semantic controls; maintenance ended; not a runtime dependency |
| new.css | https://github.com/xz/new.css | Minimal typography and native form layout |
| Bamboo | https://github.com/rilwis/bamboo | Compact normalization and system-font choices |
| Classless.css | https://github.com/emareg/classlesscss | Simple layouts; default maximum body width conflicts with desktop portal |
| Classless CSS list | https://github.com/dbohdan/classless-css | Reference index, not a library |
| AstroWind | https://github.com/onwidget/astrowind | Landing page sections and responsive hierarchy; Astro/Tailwind stack |
| Cruip Open | https://github.com/cruip/open-react-template | Distinct landing page hero and feature sections; Next.js stack |
| HugoBlox Kit | https://github.com/HugoBlox/kit | Modular content layouts; Hugo stack |
| Tailwind Toolbox Landing Page | https://github.com/tailwindtoolbox/Landing-Page | Lightweight landing-page structure |
| Cleanfolio Minimal | https://github.com/rjshkhr/cleanfolio-minimal | Plain HTML/CSS/JS, clean typography; alternative for the unspecified vanilla portfolio template |

Isolated CSS payload sizes (bytes): Pico 70,624 / 10,350 gzip, new.css 4,848 / 1,665, Bamboo 5,280 / 1,986, Classless.css 12,374 / 3,819. These are file sizes, not field load-time measurements. Global additions changed existing form widths and default body constraints. Avoid integrating multiple overlapping resets or rebuilding the Flask app in unrelated frameworks.

The public guest landing uses one self-contained HTML/CSS document and the existing logo. The previous guest response referenced 152,889 raw bytes of shared CSS plus its HTML. The replacement has no external stylesheet or JavaScript. Product comparison forms and scanner controls use existing application styles, progressively enhanced with local scripts; backend validation remains authoritative. Browser camera torch support depends on the device and browser, and the test uses a mocked camera.
