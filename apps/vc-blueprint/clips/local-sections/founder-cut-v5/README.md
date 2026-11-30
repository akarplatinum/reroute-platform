# Founder cut V5 — rendered draft

Sean explicitly requested the rendered film based on the latest notes, delivered locally. This authorizes this authored remote render, not paid provider generation or model training. Remote host uses the existing reroute-gpu alias; output remains under /home/ubuntu/reroute-v3-render/clips/local-sections/founder-cut-v5/.

Content: logo/store/boardroom; early-channel delegation; reseller work and course; shared listing/portals/glare/price war; retail/theft/counterfeit; Sean founder history; Invidica >$1M raised, 1517 Fund and 500 Global, >$20M in sales routed; grandmother email anecdote; human brand operating its own seller account in Muse-like ReRoute desktop; future store fulfillment; two brand-control grants, next30/18months target, $5M raise. Sean black afro, Benjamin brown afro. Founder facts are user-reported. Margin transaction remains explicitly illustrative; no invented customer revenue or market-share percentages.

Existing native artwork is reused. Storyboard drawings are not art/style inputs. This is not a learned-style render or claimed Higgsfield-quality match. Text/investor names are authored type, not generated official logo artwork. Procedural sound effects only; no voiceover or music.

Sources: render.py, story.json, repair.py. The second pass fixes full-sentence captions, gives grandmother realization four seconds, and extends close to eight seconds while shortening the growth comparison by two, retaining 180 seconds. Verification covers streams/frame count/full decode/hash; it is not evidence of creative approval. Independent critique is in review/REVIEW-authored-draft.md.

Transfer: render-host IAM role cannot upload directly to the private archive prefix; do not broaden its policy. presign-transfer.py grants a ten-minute PUT only to a chosen MP4 object under the fixed film-v5 prefix, using the owner's local AWS SDK credentials internally. No secrets are printed or copied to remote credential files. Fetch the artifact using local AWS CLI, compare SHA-256 with the remote receipt, and preserve receipt/provenance. No local heavyweight rendering.
