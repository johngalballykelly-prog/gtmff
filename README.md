# GTM for Founders: website

The public site for **gtmforfounders.com**. Plain HTML and CSS, no build step. This folder is exactly what gets published.

```
index.html          the home page
about.html          the About page (bio tile, your GTM team)
gtm-engineering.html  GTM Engineering services, with Pickaxe as the example build
styles.css          all styles
assets/site.js      Diagnostic booking link + request form (BOOKING_URL = Cal.com GTM Diagnostic; FORMSPREE_ID = mvkrgdez)
assets/favicon.svg  gear mark, also used as the header logo
f/…flaws….html      the blog post, at its original URL
services-1.html, ola/services/*.html, f/launch-…html
                    redirects so the old GoDaddy Airo URLs keep working
build/gears.py      regenerates the clockwork diagram inside index.html (python3 build/gears.py)
build/logo.py       regenerates brand/ logos, favicon, touch icon and the heading web font (command in the file)
brand/              logo files: SVG, email PNG (2x), print PNG, stacked, mark, app icon
CHANGES.md          what changed from the Airo site, and the new Diagnostic offer
CNAME, .nojekyll    for GitHub Pages
```

## Preview locally

```
python3 -m http.server 4700
```
Then open http://localhost:4700.

## Publish

Same steps as the PRPD Sales marketing site (GitHub Pages plus GoDaddy DNS). Not done yet: see "Before it goes live" in CHANGES.md.

## Logo files (brand/)

| File | Use |
|---|---|
| `gtmff-logo-light-bg-email.png` | Email signatures on white. Display at 60 px tall or less. Hosted at https://gtmforfounders.com/brand/gtmff-logo-light-bg-email.png |
| `gtmff-logo-light-bg.svg` / `-print.png` | Proposals, documents and slides on light backgrounds |
| `gtmff-logo-dark-bg.svg` / `-print.png` | Dark or deep-green backgrounds (the site header uses the SVG) |
| `gtmff-logo-stacked-*` | Covers and square spaces |
| `gtmff-mark*`, `gtmff-app-icon.png` | The gears alone; the icon for profile pictures and avatars |

The logo type is Inter Tight (SIL Open Font License), outlined so no font is needed to display it. The site headings use the same typeface from assets/fonts/inter-tight.woff2.
