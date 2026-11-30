# Direct Cloudflare story room

Uses Cloudflare Workers + a separate D1 database. No Higgsfield website, image, video, training or inference calls.

Reuses the current ten-section, 176-second draft and existing composition sketches. Edit welcome header/subheader, draft narration, review dropdowns, section notes and transitions. Save online persists the review in D1; export compiles current form values into a JSON handoff. Browser drafts can be restored after a failed save. Revision checks reject silent overwrites between tabs. Review selections never authorize media production.

Deploy from Sean's normal terminal:

```bash
python3 /home/sean/reroute-vc-blueprint/story-room/deploy.py
```

The script checks Cloudflare access, reuses or creates only `reroute-story-room-notes`, applies an additive schema, deploys `reroute-story-room`, and sets an invitation hash using a Worker secret. It never touches the existing `reroute-revenue-review` database. The private invitation is saved in `.private/review-link.txt`; treat that link as access to shared notes. Rotate the key and redeploy to revoke previous invitations. Cookies expire after seven days; the invitation itself remains valid until rotated.

Only notes APIs require the invitation. The base storyboard, copy and supporting planning documents are public to anyone with the Worker URL; do not include confidential materials in the bundled source. Online edits are invitation-protected. No reviewer identities, per-edit audit history or merge interface in this first version.

Local checks:

```bash
python3 build.py
node --check worker.mjs
node --check review.js
node --test test.mjs
```

Current deployment status: not deployed. Cloudflare authentication inspection failed with a network fetch error in the agent execution environment on 2026-11-16. Credentials being configured does not prove they are valid. Browser visual and real D1 integration checks remain outstanding.

## V2 founder-story release

Prepared 13 scenes / 180 seconds with editable scene headers, descriptions, narration, transitions, animation and sound notes, video placeholders and 39 composition panels. Sean black afro / Benjamin brown afro. Invidica >$1M raised and >$20M routed; ReRoute raise $5M. V2 is at /v2/ after deployment. V1 remains at / and its D1 row is untouched; V2 uses review_versions. Browser drafts and exports are versioned.

Re-run deploy.py from a network-enabled terminal. It applies additive schema changes preserving notes. The private review-link.txt now points to /v2/ after successful deployment. Latest agent deployment attempt failed during credential refresh because the Cloudflare server was unreachable; V2 is not yet confirmed live. Dry run passed. Chromium visual testing was blocked by sandbox socket permissions; do not claim visual QA passed.
