# SPEC-20261209-0845: AWS on-demand processing (conditional on adoption signals)

**Status:** draft
**Size:** L
**Owner:** @aliothbl
**Created:** 2026-12-09 08:45
**Activated:** —
**Completed:** —
**Paused at:** —
**Final commit:** —
**Keywords:** aws, serverless, lambda, s3, cloudfront, sqs, dynamodb, api-gateway, cdk, terraform, budgets, on-demand, phase-2, stage-e
**Features:** docs
**Branch:** —
**Program:** roman-community
**Workspace:** —
**Origin:** user on 2026-12-09 07:30 — phase-2 doc "Spec fase 2: Roman para a comunidade" (2026-12-09, @Alioth), "Etapa E (condicional): AWS"; user chose a blocked draft, activated only when the adoption rule is met; area `docs` until then (a new area is created at activation)
**Summary:** Serverless AWS stack that processes any target on demand and gives the viewer more bandwidth — built only if the adoption rule is met, with the GitHub-only mode always still working.

## Goal

Offer what GitHub cannot: search and process any target on demand, and more bandwidth for the viewer. It is built only when SPEC-20261209-0845-adoption-signals shows the rule met (≥3 of 6 signals above threshold for 3 consecutive months, including signal 5 or 6).

## Scope

**IN:**
- Activation gate: the adoption rule is met (recorded with the dashboard's evidence).
- Serverless only, so cost drops to near zero when idle: CloudFront serving the site and ready images from S3; a request for a not-yet-processed target goes to SQS; a Lambda reads the ASDF from MAST and writes the PNG/tiles to S3; API Gateway for requests; DynamoDB for request state.
- Region `us-east-1`, the same as MAST public data, to read ASDF directly from S3 without transfer cost (confirm the Roman bucket's region first).
- Infrastructure as code (AWS CDK or Terraform) in this repository.
- AWS Budgets: alert at US$ 25/month; on-demand processing cut off at US$ 50/month.
- Cost estimate redone in the AWS Pricing Calculator before deciding (doc estimate: ~US$ 5–20/month at the threshold, ~US$ 100 at 10× usage; CloudFront flat-rate plans).
- Apply for AWS open-source/research credits before paying out of pocket.
- Optional donations link (GitHub Sponsors or Open Collective), discreet, in the README and the gallery, with no charge and no donor-only feature.

**OUT:**
- User accounts, login or personal data.
- Hosting full FITS or ASDF files.
- Anything that makes the CLI, notebooks or gallery depend on AWS.

## Invariants

- NEVER make the CLI, notebooks or gallery depend on AWS: they keep working GitHub-only (rollback after 6 months below threshold must be possible).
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
- Adoption falls after migrating — mitigation: rollback rule (6 months below threshold) and the GitHub-only path kept working.

## Success signals

- On-demand requests are served within budget, and turning AWS off leaves the CLI, notebooks and gallery working.

## Open questions

- In which region and bucket does MAST keep Roman data, and is access anonymous? (cloud-access docs say S3 but give no details)
- AWS CDK or Terraform?

## Acceptance criteria

- [ ] The adoption rule is met and recorded before any AWS resource is created | evidence: manual @aliothbl
- [ ] Infrastructure as code deploys the serverless stack in `us-east-1` from GitHub Actions via OIDC | evidence: manual @aliothbl
- [ ] An unprocessed target requested on demand produces its PNG in S3 and appears in the viewer | evidence: manual @aliothbl
- [ ] AWS Budgets alerts at US$ 25 and stops on-demand processing at US$ 50 | evidence: manual @aliothbl
- [ ] With AWS disabled, the CLI, notebooks and gallery still pass their CI | verify: `uv run pytest`
