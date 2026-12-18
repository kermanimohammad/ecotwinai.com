# EcoTwin AI — Design & Development Rules

These rules apply to design and development of the EcoTwin AI marketing website at `https://ecotwinai.com`.

The product lives at `https://app.ecotwinai.com` (Eco Digital Twin Sandbox). This repository is the company site only.

---

## Discoverability & SEO

| Rule | Requirement |
|------|-------------|
| **Unique page titles** | Every public route must have a distinct `<title>`. |
| **Meta description** | Every page needs a unique, useful meta description for search results. |
| **Canonical tags** | Set a preferred canonical URL per indexable page (`https://ecotwinai.com/…`). |
| **Structured data** | Provide JSON-LD where useful: Organization and WebSite on the home page; BreadcrumbList on inner pages; SoftwareApplication only with facts already stated on the site. |
| **Organization schema** | Use verified company data only: name, URL, `support@ecotwinai.com`, YouTube. Do not invent a street address, phone number, or other NAP details. |
| **Sitemap.xml** | Keep `sitemap.xml` at the site root up to date with public routes. Do not list `404.html`. |
| **Robots.txt** | Keep `robots.txt` at the site root allowing public pages and critical assets. Point to the sitemap. |
| **llms.txt** | Maintain `llms.txt` at the site root with accurate site guidance for LLM crawlers. Link only to sections and pages that exist. |
| **Alt text on images** | Meaningful `alt` on content images; empty `alt` for decorative media. |
| **Internal links** | Connect related surfaces: home sections (`#tools`, `#videos`, `#pricing`, `#partners`, `#contact`), Privacy, Terms, the sandbox, and tutorials. |
| **Breadcrumbs** | Show breadcrumb navigation on inner pages (Privacy, Terms, not-found) and expose BreadcrumbList schema. |

---

## UX & branding basics

| Rule | Requirement |
|------|-------------|
| **Favicon** | Keep `favicon.svg` linked on every page. |
| **Custom 404 page** | Provide a branded `404.html` with helpful internal links. Mark it `noindex`. |
| **Custom domain** | Production target is `ecotwinai.com` (see `CNAME`). |
| **Unique headings per page** | One clear `h1` per page; logical `h2`–`h6` hierarchy; no meaningless heading skips. |
| **Inner-page chrome** | Privacy, Terms, and 404 use the same primary nav anchors as the home page. |

---

## Performance

| Rule | Requirement |
|------|-------------|
| **Reduce huge JS** | Load Three.js and the hero GLB only on the home page, and only after first paint (idle or `load`). Do not ship the 3D bundle on Privacy, Terms, or 404. |

---

## Project constraints

- Static site / GitHub Pages friendly — **no dedicated backend server**
- SEO files (`robots.txt`, `sitemap.xml`, `llms.txt`), `favicon.svg`, `CNAME`, and `404.html` live at the repository root so they deploy with the site
- Do not invent customers, awards, metrics, partners, logos, or local NAP data in schema or copy
- Do not claim that PALM, EnergyPlus, or other in-app simulation runs are fully available to every user; say they are rolling out
- This marketing site is not the 3D editor and does not take payment
- Contact stays client-side: the on-page form (currently Web3Forms) and `mailto:support@ecotwinai.com`
- Billing, accounts, Save, and Export stay in the app at `app.ecotwinai.com`

---

## Implementation checklist (current site)

- [x] Unique titles, descriptions, and canonicals on indexable pages
- [x] Organization + WebSite JSON-LD on the home page
- [x] Breadcrumb UI + BreadcrumbList JSON-LD on inner pages
- [x] `robots.txt`, `sitemap.xml`, `llms.txt` at the site root
- [x] Custom 404 page
- [x] Favicon + custom domain CNAME
- [x] Three.js / hero scene loaded only on the home page, after first paint
- [x] Open Graph image on the home page (`images/massing-studio.jpg`)
- [ ] Verified physical address in Organization schema (only if/when confirmed)
- [ ] Final Privacy and Terms legal text (current pages are short notices)
