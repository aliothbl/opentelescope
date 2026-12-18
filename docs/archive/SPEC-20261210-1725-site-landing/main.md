# SPEC-20261210-1725: site landing

**Status:** done
**Size:** M
**Owner:** @aliothbl
**Created:** 2026-12-10 17:25
**Activated:** 2026-12-18 17:49
**Completed:** 2026-12-18 19:16
**Paused at:** —
**Final commit:** `fd6b226`
**Keywords:** site, landing, i18n, pt-br, es, en, astro, react, s3, cloudfront, flat-rate, oidc, phase-2
**Features:** docs
**Branch:** feat/site-landing
**Program:** roman-community
**Workspace:** —
**Origin:** user's draft SPEC (uploaded 2026-12-10 17:21) — "já comprei o domínio [...] uma página já dentro do OpenTelescope.click explicando [...] o intuito [...] aponto pro repositório e falo que está em construção [...] em 3 idiomas: espanhol, português e inglês"; scope cut to milestone A, size M, S3 + CloudFront and milestone B → aws-on-demand by the user at 17:22.
**Summary:** A static landing at https://opentelescope.click in pt-BR, es and en that explains what OpenTelescope is for, who it serves and where it is going, and sends people to the repository — on S3 + CloudFront's flat-rate Free plan.

## Goal

North star: *real space-telescope data, no Python required* (title/subtitle per language: "Site content" below). Public archives are open but need three things beginners lack: knowing each mission's columns/levels/suffixes, setting up Python + astropy + astroquery, and opening FITS/ASDF with the right extension and stretch. OpenTelescope gives the same few commands for every telescope (`--mission` is the only switch), with cache, retries and a ready PNG preview, in Portuguese and Spanish too. Audience in priority order: (1) undergraduate/research students, (2) high-school and university teachers, (3) amateur astronomers and communicators, (4) developers and researchers — each with what the page must show them (owner's draft §1.3). Central argument: before (astroquery `Observations` query → product list → filter → download → open FITS by hand) vs after (`opentelescope search --mission jwst --target "M16" --level L3 -o found.ecsv` · `opentelescope download --from found.ecsv` · `opentelescope preview <file>_i2d.fits -o pillars.png`).

## Scope

**IN:**
- Static site `site/` in this repository (Astro; plain scripts, React enters with the explore page), pages `/pt-br/`, `/es/`, `/en/` (+ optional `/<lang>/about/`: maintainer, BSD-3-Clause, how to credit data).
- Sections, in order: fixed "work in progress" banner (texts in "Site content" below) · header (anchors, text language switcher `PT · ES · EN`, GitHub button) · hero (title/subtitle, "View on GitHub" + "How it works", real preview made with the tool beside the title, WebP ≤250 KB desktop / ≤120 KB mobile, data credit) · who it's for (4 cards) · problem/solution (before/after, code not translated, copy buttons) · what works today (search, download, open, PNG preview, FITS conversion for Roman, cache and retries; install block from PyPI: `uv tool install opentelescope==0.1.0rc3` / `pip install …`) · telescopes grid from `src/data/missions.json` (Roman, JWST, Hubble available; TESS, Gaia, Euclid, SDSS planned; Rubin later; per-mission credit field) · roadmap (phases 1 ✅, 1.5 🚧, 2 📋, 2+ 📋, link to `docs/PROGRAMS.md`) · contribute + footer (issue CTA, three ways to help, BSD-3-Clause, non-affiliation notice, no agency logos).
- Texts: `src/i18n/{pt-br,es,en}.json` from "Site content" below (verbatim), `t(lang, key)` falling back to `en`; `npm run check:i18n` script comparing the three key sets (exit 1 on any difference). Tone: short sentences, second person, no jargon above the fold, neutral Spanish ("tú") (native review: GitHub issue, user 2026-12-18 19:11).
- Root `/`: CloudFront Function reading `Accept-Language` → 302 to `/pt-br/` (`pt*`), `/es/` (`es*`), `/en/` (rest); language switcher keeps the `#hash` and stores `localStorage.lang` (honoured by the switcher only).
- SEO/a11y: `<html lang>`, `hreflang` pt-BR/es/en/x-default (`/en/`), `sitemap.xml` (`@astrojs/sitemap`), `robots.txt`, per-language `<title>`/description/OG image (`/og/<lang>.png` 1200×630), AA contrast on the dark theme, keyboard focus, descriptive `alt`, no blocking external fonts, home ≤ 500 KB transferred.
- Hosting: private S3 bucket + CloudFront with OAC, pay-as-you-go (the Free plan can be chosen later in the console), ACM certificate in us-east-1 for apex + `www` (`www` → apex 301), Route 53 zone (or registrar CNAME/ALIAS), GitHub Actions on pushes to `main` touching `site/`: `npm ci && npm run build` → `aws s3 sync --delete` → invalidation, credentials by GitHub OIDC role scoped to that bucket/distribution; `Cache-Control` immutable 1 year for `/_astro/*`, 300 s for HTML; AWS Budgets US$ 10/month with alerts at 50/80/100 % and forecast.
- Metrics without tracking: CloudFront reports only (optional cookie-less GoatCounter/Plausible later).

**OUT:**
- the public web app and API (SPEC-20261209-0845-aws-on-demand, which received the design).
- login/accounts.
- hosting science files.
- cookies/third-party tracking.
- blog/CMS/newsletter.
- renaming the command (done in SPEC-20261218-1652-rename-opentelescope).

## Invariants

- NEVER require sign-up.
- ALWAYS the same sections in the three languages (missing text falls back to `en`, never empty).
- ALWAYS the work-in-progress banner until a PyPI release.
- ALWAYS credit the data (NASA/ESA/CSA, STScI/MAST, per mission) on every image.
- NEVER tracking cookies.
- NEVER AWS keys or tokens in the repo or the front-end (OIDC only).
- NEVER look official: non-affiliation notice, no agency logos.

## Implementation

Order of work: final texts + hero image (`opentelescope preview`) → Astro skeleton with i18n, layout, banner, switcher (publish `/en/` first) → sections + `missions.json` + `check:i18n` → infra (bucket, CloudFront Free, ACM, DNS, OIDC workflow, Budgets) → Spanish review, Lighthouse, launch.

Site content to use verbatim is in the last section (owner's draft, 2026-12-10). The public web app and API design (owner's milestone B) moved to SPEC-20261209-0845-aws-on-demand.

### Data model

| Entity | Fields / change |
|---|---|
| Mission (site, `src/data/missions.json`) | id, status, archive, name{lang}, blurb{lang}, credit{lang}, image |
| i18n text (`src/i18n/<lang>.json`) | key → string per language, fallback `en` |

<!-- Alternatives: GitHub Pages — rejected 2026-12-10 17:22 (user): the later web app reuses the same CloudFront distribution, and the flat-rate Free plan has no overage. JS redirect at `/` — rejected for a CloudFront Function on Accept-Language (works without JS, testable with curl). Next.js SSR — rejected: needs a server for a static page. Vite + React SPA — rejected: empty initial HTML for search engines without an extra prerender step. -->

## Risks

- looking like NASA/ESA (disclaimer, no logos)
- promising what does not exist (status from one data file, banner, honest roadmap)
- weak Spanish (native review, "help wanted" issue)
- flat-rate plan limits (1 M requests, 100 GB/month, no overage: the site degrades, the bill does not grow) — confirm the plan terms at setup
- static-viewer still assumes GitHub Pages for gallery tiles (decide at its activation: subpath on this distribution or separate Pages site).

## Success signals

- someone new understands in 10 s what it does and for whom, in any of the three languages, and clicks "View on GitHub"; first issues opened by people coming from the site.

## Acceptance criteria

- [x] `/` answers 302 to `/pt-br/`, `/es/` or `/en/` by `Accept-Language` (2026-12-18 19:13, commit `fd6b226`, verify: exit 0) | verify: `npm --prefix site run check:live`
- [x] The three language files have the same keys and every section renders in the three pages (2026-12-18 19:13, commit `fd6b226`, verify: exit 0) | verify: `cd site && npm run check:i18n && npm run build`
- [x] The language switcher keeps the section: from `/pt-br/#roadmap` it lands on `/es/#roadmap`, and the choice is remembered | evidence: manual @aliothbl (2026-12-18 19:13, commit `fd6b226`, evidence: live site, Chrome: /pt-br/#roadmap -> /es/#roadmap, localStorage.lang = es)
- [x] Banner and repository link on every page (2026-12-18 19:14, commit `fd6b226`, verify: exit 0) | verify: `npm --prefix site run check:live`
- [x] `hreflang` (4 links), `sitemap.xml` and per-language OG image present (2026-12-18 19:16, commit `fd6b226`, verify: exit 0) | verify: `npm --prefix site run check:live`
- [x] Lighthouse mobile ≥ 90 in Performance, Accessibility, Best practices and SEO for the three languages | evidence: manual @aliothbl (2026-12-18 19:13, commit `fd6b226`, evidence: Lighthouse mobile on https://opentelescope.click: 100/100/100/100 for pt-br, es and en (2026-12-18 18:58))
- [x] Valid HTTPS; `www` redirects to the apex (2026-12-18 19:14, commit `fd6b226`, verify: exit 0) | verify: `npm --prefix site run check:live`
- [x] Deploy by GitHub Actions with OIDC and no AWS key in secrets (2026-12-18 19:14, commit `fd6b226`, verify: exit 0) | verify: `! gh secret list --repo aliothbl/opentelescope | grep -q AWS_ && gh run list --repo aliothbl/opentelescope --workflow site.yml --branch main --limit 1 --json conclusion --jq '.[0].conclusion' | grep -qx success`
- [x] AWS Budgets with alerts configured (2026-12-18 19:14, commit `fd6b226`, verify: exit 0) | verify: `aws budgets describe-notifications-for-budget --account-id $(aws sts get-caller-identity --profile docekretcheu --query Account --output text) --budget-name opentelescope --profile docekretcheu --query 'length(Notifications)' | grep -qx 4`

## Site content (verbatim from the owner's draft, 2026-12-10)

Texts in pt-BR, es and en are site content and stay in their languages. The array form `[pt-br, es, en]` is for side-by-side review; in code each language gets its own JSON file.

### Title and subtitle

| Idioma | Título | Subtítulo |
|---|---|---|
| pt-BR | Dados reais de telescópios espaciais, sem precisar saber Python. | Busque, baixe e visualize imagens do James Webb, do Hubble e do Roman com poucos comandos simples. Código aberto, gratuito e em português. |
| es | Datos reales de telescopios espaciales, sin necesidad de saber Python. | Busca, descarga y visualiza imágenes del James Webb, del Hubble y del Roman con unos pocos comandos sencillos. Código abierto, gratuito y en español. |
| en | Real space-telescope data, no Python required. | Search, download and view James Webb, Hubble and Roman images with a few simple commands. Open source, free, and available in Portuguese and Spanish too. |

### Work-in-progress banner

| pt-BR | es | en |
|---|---|---|
| 🚧 Projeto em construção. Os comandos já funcionam para Roman, JWST e Hubble, mas ainda podem mudar antes da primeira versão. [Acompanhe no GitHub →] | 🚧 Proyecto en construcción. Los comandos ya funcionan para Roman, JWST y Hubble, pero aún pueden cambiar antes de la primera versión. [Síguelo en GitHub →] | 🚧 Work in progress. The commands already work for Roman, JWST and Hubble, but may still change before the first release. [Follow on GitHub →] |

### `missions.json` record format (add a `credit` field per language)

```json
{
  "id": "jwst",
  "status": "available",
  "archive": "MAST",
  "name": { "pt-br": "Telescópio Espacial James Webb", "es": "Telescopio Espacial James Webb", "en": "James Webb Space Telescope" },
  "blurb": { "pt-br": "Imagens infravermelhas do NIRCam e do MIRI.", "es": "Imágenes infrarrojas de NIRCam y MIRI.", "en": "Infrared images from NIRCam and MIRI." },
  "image": "/img/missions/jwst.webp"
}
```

### i18n texts (`src/i18n/<lang>.json`)

```json
{
  "nav.audience": ["Para quem", "Para quién", "Who it's for"],
  "nav.how": ["Como funciona", "Cómo funciona", "How it works"],
  "nav.missions": ["Telescópios", "Telescopios", "Telescopes"],
  "nav.roadmap": ["Roadmap", "Hoja de ruta", "Roadmap"],
  "nav.contribute": ["Contribuir", "Contribuir", "Contribute"],

  "hero.cta.github": ["Ver no GitHub", "Ver en GitHub", "View on GitHub"],
  "hero.cta.how": ["Como funciona", "Cómo funciona", "How it works"],

  "audience.students.title": ["Estudantes", "Estudiantes", "Students"],
  "audience.students.text": [
    "Use dados reais do JWST e do Hubble na sua IC, TCC ou disciplina sem perder semanas configurando o ambiente.",
    "Usa datos reales del JWST y del Hubble en tu tesis, proyecto o materia sin perder semanas configurando el entorno.",
    "Use real JWST and Hubble data in your thesis, project or course without losing weeks setting up an environment."
  ],
  "audience.teachers.title": ["Professores", "Docentes", "Teachers"],
  "audience.teachers.text": [
    "Leve imagens científicas de verdade para a sala de aula, com atividades que os alunos conseguem repetir.",
    "Lleva imágenes científicas reales al aula, con actividades que tus estudiantes pueden repetir.",
    "Bring real science images into the classroom, with activities your students can reproduce."
  ],
  "audience.amateurs.title": ["Astronomia amadora", "Astronomía amateur", "Amateur astronomers"],
  "audience.amateurs.text": [
    "Veja os dados originais dos objetos que você já conhece, como M51 e os Pilares da Criação.",
    "Mira los datos originales de los objetos que ya conoces, como M51 y los Pilares de la Creación.",
    "See the original data of objects you already know, like M51 and the Pillars of Creation."
  ],
  "audience.devs.title": ["Desenvolvedores", "Desarrolladores", "Developers"],
  "audience.devs.text": [
    "Uma API Python pequena e um provider por arquivo: adicionar um telescópio é descrevê-lo uma vez.",
    "Una API de Python pequeña y un provider por archivo: añadir un telescopio es describirlo una vez.",
    "A small Python API and one provider per archive: adding a telescope means describing it once."
  ],

  "problem.title": ["Hoje é difícil. Não precisa ser.", "Hoy es difícil. No tiene por qué serlo.", "It's hard today. It doesn't have to be."],
  "problem.pain1": [
    "Cada missão tem colunas, níveis e nomes de arquivo diferentes.",
    "Cada misión tiene columnas, niveles y nombres de archivo diferentes.",
    "Every mission has different columns, levels and file names."
  ],
  "problem.pain2": [
    "Montar o ambiente Python com astropy e astroquery trava quem está começando.",
    "Montar el entorno de Python con astropy y astroquery frena a quien está empezando.",
    "Setting up Python with astropy and astroquery stops beginners in their tracks."
  ],
  "problem.pain3": [
    "Um arquivo FITS não abre como uma foto: é preciso escolher extensão, escala e contraste.",
    "Un archivo FITS no se abre como una foto: hay que elegir extensión, escala y contraste.",
    "A FITS file doesn't open like a photo: you must pick the extension, scale and contrast."
  ],
  "solution.title": ["Com o OpenTelescope", "Con OpenTelescope", "With OpenTelescope"],
  "solution.text": [
    "Os mesmos três comandos para todos os telescópios. Você só troca a missão.",
    "Los mismos tres comandos para todos los telescopios. Solo cambias la misión.",
    "The same three commands for every telescope. You only change the mission."
  ],

  "roadmap.p1": ["Núcleo Roman: buscar, baixar, abrir, prévia e conversão.", "Núcleo Roman: buscar, descargar, abrir, vista previa y conversión.", "Roman core: search, download, open, preview and convert."],
  "roadmap.p15": ["Mais telescópios com os mesmos comandos: JWST, Hubble, TESS, Gaia, Euclid, SDSS.", "Más telescopios con los mismos comandos: JWST, Hubble, TESS, Gaia, Euclid, SDSS.", "More telescopes with the same commands: JWST, Hubble, TESS, Gaia, Euclid, SDSS."],
  "roadmap.p2": ["Comunidade: PyPI, tutoriais em PT/ES/EN, galeria automática.", "Comunidad: PyPI, tutoriales en PT/ES/EN, galería automática.", "Community: PyPI, tutorials in PT/ES/EN, automatic gallery."],
  "roadmap.p2plus": ["Um site onde qualquer pessoa vê as imagens sem instalar nada.", "Un sitio donde cualquiera ve las imágenes sin instalar nada.", "A website where anyone can see the images without installing anything."],

  "contribute.title": ["Usa dados de telescópio? Conte para a gente.", "¿Usas datos de telescopios? Cuéntanos.", "Do you use telescope data? Tell us."],
  "contribute.text": [
    "Abra uma issue dizendo o que você queria fazer e com qual missão. Traduções e revisões também são muito bem-vindas.",
    "Abre un issue contando qué querías hacer y con qué misión. Traducciones y revisiones también son muy bienvenidas.",
    "Open an issue telling us what you wanted to do and with which mission. Translations and reviews are very welcome too."
  ],
  "footer.disclaimer": [
    "Os dados são da NASA, ESA, CSA e dos seus arquivos públicos (MAST). O OpenTelescope é um projeto independente e não é afiliado a nenhuma agência.",
    "Los datos son de la NASA, la ESA, la CSA y de sus archivos públicos (MAST). OpenTelescope es un proyecto independiente y no está afiliado a ninguna agencia.",
    "Data belong to NASA, ESA, CSA and their public archives (MAST). OpenTelescope is an independent project, not affiliated with any agency."
  ]
}
```

## Sources (2026-12-10)

- Registro de dados abertos da AWS: [JWST](https://registry.opendata.aws/mast-jwst/), [Hubble](https://registry.opendata.aws/mast-hst/), [TESS](https://registry.opendata.aws/mast-tess/), [STScI](https://registry.opendata.aws/collab/stsci/)
- [AWS Lambda pricing](https://aws.amazon.com/lambda/pricing/)
- [Amazon API Gateway pricing](https://aws.amazon.com/api-gateway/pricing/)
- [CloudFront pay-as-you-go](https://aws.amazon.com/cloudfront/pricing/pay-as-you-go) e [planos de preço fixo](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/flat-rate-pricing-plan.html), [anúncio dos planos](https://aws.amazon.com/blogs/networking-and-content-delivery/introducing-flat-rate-pricing-plans-with-no-overages)
- [Preço da t4g.small em us-east-1](https://calculator.holori.com/aws/ec2/t4g.small/us-east-1); [cobrança de IPv4 público](https://aws.amazon.com/vpc/pricing/)
