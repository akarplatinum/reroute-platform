# ReRoute Gauntlet pilot

Status: planning/review tooling prepared; first independent still comparison completed; no new animation generated. Remote access from this session is restricted. This is not a deployed internal studio or an autonomous rendering loop.

- [Pilot direction and exact action timing](PILOT.md)
- [Agent handoff](AGENT-PROMPT.md)
- [First independent critic result](baseline-review.md)
- [Implementation plan](PLAN.md)
- [Upstream skill](upstream/SKILL.md), inspected and preserved as a reference only, not globally installed.

## Attribution

Adapted from [Gauntlet Loop](https://github.com/robonuggets/gauntlet-loop), skill by Jay E / RoboNuggets; technique credited upstream to Matt Shumer. Pinned upstream revision: `9b1975a1b8f01981f3f1e6b667ad3aaf907178ea`. Upstream is CC BY 4.0; [license](upstream/LICENSE) retained. Our adaptation separates artwork/motion/story gates, explicitly records unavailable evidence, and preserves project permissions and resource constraints. It does not promise that an automated critic can certify equivalence or that iterations must converge.

## Prepare a comparison

Use matching formats, comparable framing, and matched durations where possible. Start a separate agent with only the generated `critic/` folder and its instructions. Keep `private-map.json` outside its context. Input filenames are hidden; media content/metadata can still reveal origin. This is an anonymized comparison, not a controlled blind study.

```bash
python3 prepare_review.py \
  --reference /path/to/reference.jpg \
  --candidate /path/to/candidate.jpg \
  --scope still \
  --output /path/to/a-new-review-directory
```

Use `--scope video` for actual clip review. Packaging does not decode media or run a model. It records hashes, preserves bytes, rejects identical/empty inputs, and refuses to overwrite a previous review. It never automatically accepts or renders footage.

```bash
python3 test_prepare_review.py
bash remote-preflight.sh
```

The second command is read-only and targets the existing SSH alias. It does not start/stop EC2, install packages, download weights or invoke inference. Its output establishes only what that check can observe at that time.

Next production action after access and scoped production readiness: finish one static cast/stage candidate and compare against the original before animating it. Our rejected source remains usable for timing logic, not final artwork approval.
