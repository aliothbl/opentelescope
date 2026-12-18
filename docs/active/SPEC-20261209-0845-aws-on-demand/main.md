# SPEC-20261209-0845: Explore in the browser — on-demand search and preview on AWS

**Status:** active
**Size:** L
**Owner:** @aliothbl
**Created:** 2026-12-09 08:45
**Activated:** 2026-12-18 19:27
**Completed:** —
**Paused at:** —
**Final commit:** —
**Keywords:** aws, serverless, lambda, s3, cloudfront, sqs, dynamodb, api-gateway, cdk, terraform, budgets, on-demand, phase-2, stage-e
**Features:** docs
**Branch:** feat/web-explore
**Program:** roman-community
**Workspace:** inline
**PRD:** prd.md
**Origin:** user on 2026-12-09 07:30 — phase-2 doc "Spec fase 2: Roman para a comunidade" (2026-12-09, @Alioth), "Etapa E (condicional): AWS"; user chose a blocked draft, activated only when the adoption rule is met; area `docs` until then (a new area is created at activation). Adoption gate removed by the user on 2026-12-18 16:58 ("pode tirar a trava de adoção"), after "Depois quero publicar para que rode e o pessoal possa utiliza-lo via web" (16:53)
**Summary:** A public page at opentelescope.click where anyone searches JWST and Hubble images and previews them without installing anything, on a serverless AWS stack with a spending cap; the GitHub-only mode always still works.

## Goal

Let people use OpenTelescope from the browser: pick a telescope, type a target, see a preview. It follows the landing (SPEC-20261210-1725-site-landing) and does not wait for adoption signals, the gallery or the viewer. The first version covers search and preview for JWST and Hubble.

## Scope

**IN:**
- First version: search and preview for JWST and Hubble (`/<lang>/explore/`, "Proposed design" below).
- Serverless only, so cost drops to near zero when idle: CloudFront serving the site and ready images from S3; a request for a not-yet-processed target goes to SQS; a Lambda reads the ASDF from MAST and writes the PNG/tiles to S3; API Gateway for requests; DynamoDB for request state.
- Region `us-east-1`, the same as MAST public data, to read ASDF directly from S3 without transfer cost (confirm the Roman bucket's region first).
- Infrastructure as code (AWS CDK or Terraform) in this repository.
- AWS Budgets: alert at US$ 25/month; on-demand processing cut off at US$ 50/month.
- Cost estimate redone in the AWS Pricing Calculator before deploying (doc estimate: ~US$ 5–20/month at the threshold, ~US$ 100 at 10× usage; CloudFront flat-rate plans).
- Apply for AWS open-source/research credits before paying out of pocket.
- Optional donations link (GitHub Sponsors or Open Collective), discreet, in the README and the gallery, with no charge and no donor-only feature.

**OUT:**
- Roman in the first version: where MAST keeps its data on AWS is not confirmed (open question).
- User accounts, login or personal data.
- Hosting full FITS or ASDF files.
- Anything that makes the CLI, notebooks or gallery depend on AWS.

## Invariants

- NEVER make the CLI, notebooks or gallery depend on AWS: they keep working GitHub-only, so AWS can be turned off at any time.
- NEVER exceed US$ 50/month: the budget action stops on-demand processing.
- NEVER store AWS credentials in the repository; deploys use GitHub OIDC.

## Implementation

Detailed in techspec.md at activation (size L pipeline). Components: CloudFront, S3 (images, tiles, cache), Lambda (60 s, 3 GB per request), API Gateway, SQS, DynamoDB, Budgets. The doc's architecture diagram (7 components) was embedded content not available as text; to be redrawn at activation.

### Data model

| Entity | Fields / change |
|---|---|
| on-demand request (DynamoDB) | target, filter, status, requested_at, result key in S3 |

## Risks

- The Roman bucket region, name and anonymous access are not documented — mitigation: confirm before activation (open question).
- Costs above the estimate — mitigation: Budgets alert at US$ 25 and cut at US$ 50; recompute in the Pricing Calculator.
- Few people use it — mitigation: serverless, so idle cost is near zero, and the GitHub-only path keeps working if it is turned off.

## Success signals

- On-demand requests are served within budget, and turning AWS off leaves the CLI, notebooks and gallery working.

## Proposed design (from the site draft, 2026-12-10)

Folded in from the owner's site draft (milestone B, uploaded 2026-12-10 17:21; user's decision 17:22: "Fold into aws-on-demand"). It is design input for activation, not yet the contract.

**Product.** `/<lang>/explore/` on opentelescope.click (React island in the Astro site of SPEC-20261210-1725-site-landing): pick a mission → type a target (suggestions M16, M51, Carina, Tarantula) → results (date, instrument, filter, level) → preview with data credit, main metadata, "Download the FITS from MAST" and "Do this on your computer" (shows the equivalent `opentelescope` command). No server-side state: the URL holds the search (`?mission=jwst&target=M16`). Translated empty/error states ("MAST is slow right now, try again in a minute"). No login; no science files stored by the project.

**Do not mirror the data.** JWST (`s3://stpubdata/jwst/`), Hubble (`s3://stpubdata/hst/`) and TESS (`s3://stpubdata/tess/`) are public STScI buckets in us-east-1 (AWS Open Data, anonymous, not requester-pays); Roman: check if/when it enters `stpubdata` (MAST HTTPS meanwhile). The API runs in us-east-1, reads only the SCI extension or a section of it (`fits.open(uri, use_fsspec=True, fsspec_kwargs={"anon": True})`, `.section[...]`), and stores only generated previews (WebP ~1024 px, 100–400 KB) and search JSON. Cloud URIs: astroquery `Observations.enable_cloud_dataset()`/`get_cloud_uris`; our MAST provider uses `MastMissions`, so check its cloud support before promising a small "cloud mode".

**Architecture (serverless, synchronous).** CloudFront (the landing's distribution) → `/<lang>/*` S3 site · `/previews/*` S3 previews · `/api/*` API Gateway HTTP API (or Lambda Function URL) → Lambda (Python 3.12, arm64, container image in ECR: FastAPI + Mangum + opentelescope + astropy + s3fs) → reads `s3://stpubdata/...` and the MAST search API; writes previews to S3. In Lambda, `OPENTELESCOPE_CACHE` must point to `/tmp`.

| Route | Does | CloudFront cache |
|---|---|---|
| `GET /api/missions` | `providers.missions()` | 1 h |
| `GET /api/search?mission=jwst&target=M16&level=L3&limit=20` | MAST search, lean JSON | 24 h |
| `GET /api/preview?mission=jwst&id=<dataset>` | 302 to `/previews/<mission>/<dataset>/<stretch>-<size>.webp`, generating it first if missing (deterministic key: each preview is made once) | 302 not cached; preview 1 year |
| `GET /api/health` | status | none |

Lambda starting point (to measure): arm64, 3008 MB, 60 s timeout (API Gateway HTTP answers within 30 s: use a Function URL behind CloudFront, or 202 + polling), 2–4 GB ephemeral storage, **reserved concurrency 5** (cost and MAST load ceiling).

**Lambda vs a small EC2.** t4g.small ≈ US$ 12.26 instance + US$ 3.65 public IPv4 + ~US$ 1.60 disk ≈ US$ 17.50/month whether used or not, OS upkeep, one large preview at a time; Lambda ≈ US$ 0 idle, scales to the concurrency cap, 2–5 s cold start. Lambda until previews reach tens of thousands per month steadily.

**Monthly cost estimate (us-east-1, prices checked 2026-12-10).** Assumptions: one new preview = 3 GB × ~15 s = 45 GB-s; ~20 CloudFront requests and ~5 API calls per visit.

| | Low (launch) | Medium | High (viral) |
|---|---|---|---|
| Visits / new previews | 3 k / 500 | 30 k / 10 k | 300 k / 100 k |
| CloudFront + S3 site | US$ 0 (flat-rate Free) | US$ 0 pay-as-you-go (or US$ 15 Pro) | ~US$ 5–15 pay-as-you-go (or US$ 200 Business) |
| Lambda | US$ 0 (free tier) | ~US$ 0.70 | ~US$ 55 |
| API Gateway HTTP | ~US$ 0.02 | ~US$ 0.15 | ~US$ 1.50 |
| S3 previews, Route 53, CloudWatch (7 days), ECR | ~US$ 0.75 | ~US$ 1.75 | ~US$ 6.60 |
| **Total** | **~US$ 1** | **~US$ 3** (~US$ 18 with Pro) | **~US$ 70–80** (capped by concurrency) |

Prices used: Lambda US$ 0.20/M requests, US$ 0.0000166667/GB-s x86 (arm64 ~20 % less), 1 M requests + 400 k GB-s free monthly; API Gateway HTTP US$ 1.00/M; CloudFront pay-as-you-go 1 TB + 10 M requests free monthly, then US$ 0.085/GB and US$ 0.01/10 k HTTPS requests; CloudFront flat-rate Free US$ 0 (1 M requests, 100 GB), Pro US$ 15 (10 M, 50 TB), Business US$ 200, no overage; t4g.small US$ 0.0168/h; IPv4 US$ 0.005/h; S3 Standard ~US$ 0.023/GB-month. Redo in the AWS Pricing Calculator with a measured preview duration before deciding (a large `_i2d` read whole may take 30–60 s).

**Cost and abuse safeguards (before opening to the public).** AWS Budgets with e-mail alerts at 50/80/100 % and forecast; reserved concurrency 5; per-IP rate limit in WAF (included in flat-rate plans) or API Gateway throttling (e.g. 20 req/s, burst 40); previews only for L2/L3 at a fixed maximum size, files above a configurable limit (e.g. 2 GB) refused with a friendly message; S3 lifecycle deleting previews not read for 180 days (or Intelligent-Tiering); 7-day log retention; a `User-Agent` naming the service on MAST calls.

**Data model (from the draft).**

| Entity | Fields |
|---|---|
| SearchResult (API JSON) | mission, dataset_id, target, instrument, filter, level, obs_date, size_bytes, mast_url |
| Preview (S3 object) | key `previews/<mission>/<dataset>/<stretch>-<size>.webp` + metadata: data credit, generation date, opentelescope version |

`obs_date` and `size_bytes` come from the `since` filter and the on-request product size of SPEC-20261209-0845-release-pypi (`search(..., with_size=True)`), so the API adds no search logic of its own.

**Alternatives rejected in the draft.** (1) Next.js with server-side rendering: needs a server or Lambda@Edge for pages that are static. (2) Mirroring FITS/ASDF files in a project bucket: expensive and redundant with `stpubdata`. (3) An EC2/Lightsail server always on: fixed cost above the expected use plus OS upkeep; re-evaluate if new previews stay above ~50 k/month. (4) Fargate: fixed cost close to EC2 without Lambda's simplicity.

**Candidate criteria (from the draft).** `/api/search` returns the same JWST/Hubble results as `opentelescope search`; `/api/preview` generates once and the second call shows `x-cache: Hit from cloudfront`; no `.fits`/`.asdf` object in any project bucket; reserved concurrency, throttling and log retention set; first month under US$ 5 at low traffic.

Sources: [AWS Open Data: JWST](https://registry.opendata.aws/mast-jwst/), [Hubble](https://registry.opendata.aws/mast-hst/), [TESS](https://registry.opendata.aws/mast-tess/), [STScI](https://registry.opendata.aws/collab/stsci/); [Lambda pricing](https://aws.amazon.com/lambda/pricing/); [API Gateway pricing](https://aws.amazon.com/api-gateway/pricing/); [CloudFront pay-as-you-go](https://aws.amazon.com/cloudfront/pricing/pay-as-you-go), [flat-rate plans](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/flat-rate-pricing-plan.html); [t4g.small us-east-1](https://calculator.holori.com/aws/ec2/t4g.small/us-east-1); [public IPv4 charge](https://aws.amazon.com/vpc/pricing/).

## Open questions

- In which region and bucket does MAST keep Roman data, and is access anonymous? (cloud-access docs say S3 but give no details)
- AWS CDK or Terraform?
- The site draft's design (above) is synchronous (no SQS/DynamoDB), reuses the landing's CloudFront distribution and budgets US$ 10/month; this SPEC lists SQS + DynamoDB and budgets US$ 25/50. Reconcile at activation.

## Acceptance criteria

- [ ] A person with nothing installed searches a JWST and a Hubble target at opentelescope.click and sees a preview of each | evidence: manual @aliothbl
- [ ] Infrastructure as code deploys the serverless stack in `us-east-1` from GitHub Actions via OIDC | evidence: manual @aliothbl
- [ ] An unprocessed target requested on demand produces its preview in S3 and appears on the explore page | evidence: manual @aliothbl
- [ ] AWS Budgets alerts at US$ 25 and stops on-demand processing at US$ 50 | evidence: manual @aliothbl
- [ ] With AWS disabled, the CLI, notebooks and gallery still pass their CI | verify: `uv run pytest`
