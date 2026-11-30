# ReRoute VC demo — approved structural design

This is a local, annotation-ready sketch workspace implementing the nine-page blueprint supplied by Sean and approved with “yes” on 2026-11-13. It is a planning deliverable for Hermes, Astra and Higgsfield, not an investor release. Build in a new standalone directory; do not change or deploy existing demos.

## Experience
Chapter navigation, a responsive drawn page sketch, and a component inspector. Stable Pxx.xx IDs connect component notes, purpose, interaction, visual direction and asset requirements. Text and component notes save locally. Export Markdown and JSON; import JSON as a portable backup. Print all nine sketches with notes. Investor/firm name is editable locally.

## Content
Nine pages: cover, cast, listing, economics, reveal, ReRoute, dashboard, retail vision, traction/raise. Reuse one fictional SKU. Interactive examples show seller selection, payout models, the software reveal, task approvals and eligible routing. These are explicitly illustrative. No real marketplace actions, invented traction, unverified 8% or 20:1 claims, or unsupported 20% outcome promises. The $3M raise is founder-provided.

## Architecture
Dependency-free HTML/CSS/ES modules, data-driven page/component definitions, inline SVG sketches, localStorage state. A tiny Node HTTP server listens only on localhost. SVG is intentional drawing material; finished character art and videos are future production deliverables.

## Verification
Exercise all chapters, note persistence and import/export round trips, demo state transitions, keyboard focus, mobile width and print output. Browser plugin absent; use installed Playwright/Chromium if available. Report unavailable verification explicitly.
