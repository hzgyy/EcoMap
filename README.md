# Beyond Hiking

A small static website that introduces four hiking routes around Seattle. It uses plain HTML, CSS, and JavaScript; no package manager or build step is required.

## Project files

```text
index.html             Landing page and trail cards
route.html             Shared trail detail page
styles.css             Shared layout, card, and detail-page styles
hero.css               Homepage image and title styling
app.js                 Trail data and page rendering
assets/background-photo.png
assets/trails/         Generated trail photographs
dist/                  Static files prepared for the hosted Site
.openai/hosting.json   Site deployment configuration
```

## Preview locally

From this folder, serve the deployment directory:

```sh
python3 -m http.server 8000 --directory dist
```

Then open `http://localhost:8000`.

## Add a trail

Add a new object to the `trails` array in `app.js`, provide its slug, name, photo path, route line, endpoints, and detail placeholder, then copy the changed files and image into `dist/` before publishing.

Trail details open through `route.html?trail=<slug>`. The detail view is a placeholder that can be extended with the separate trail script later.
