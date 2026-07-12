# HyperFrames Composition Project

## Skills — USE THESE FIRST

**Always invoke the relevant skill before writing or modifying compositions.** Skills encode framework-specific patterns (e.g., `window.__timelines` registration, `data-*` attribute semantics, shader-compatible CSS rules) that are NOT in generic web docs. Skipping them produces broken compositions.

| Skill                      | Command                   | When to use                                                                                       |
| -------------------------- | ------------------------- | ------------------------------------------------------------------------------------------------- |
| **hyperframes**            | `/hyperframes`            | Creating or editing HTML compositions, captions, TTS, audio-reactive animation, marker highlights |
| **hyperframes-cli**        | `/hyperframes-cli`        | Dev-loop CLI: init, lint, inspect, preview, render, doctor                                        |
| **hyperframes-media**      | `/hyperframes-media`      | Asset preprocessing: tts (Kokoro), transcribe (**ElevenLabs Scribe only** — not Whisper), remove-background (u2net) |
| **hyperframes-registry**   | `/hyperframes-registry`   | Installing blocks and components via `hyperframes add`                                            |
| **website-to-hyperframes** | `/website-to-hyperframes` | Capturing a URL and turning it into a video — full website-to-video pipeline                      |
| **tailwind**               | `/tailwind`               | Tailwind v4 browser-runtime styles for projects created with `hyperframes init --tailwind`        |
| **gsap**                   | `/gsap`                   | GSAP animations for HyperFrames — tweens, timelines, easing, performance                          |
| **animejs**                | `/animejs`                | Anime.js animations registered on `window.__hfAnime`                                              |
| **css-animations**         | `/css-animations`         | CSS keyframes that HyperFrames can pause and seek                                                 |
| **lottie**                 | `/lottie`                 | `lottie-web` and dotLottie players registered on `window.__hfLottie`                              |
| **three**                  | `/three`                  | Three.js scenes rendered from HyperFrames `hf-seek` events                                        |
| **waapi**                  | `/waapi`                  | Web Animations API motion driven through `document.getAnimations()`                               |

> **Skills not available?** Ask the user to run `npx hyperframes skills` and restart their
> agent session, or install manually: `npx skills add heygen-com/hyperframes`.

### Keep skills self-updating (do this on EVERY skill-related request)

When the user asks for anything that touches how a skill behaves — a new convention, a corrected
default, a fixed gotcha, a workflow change — **also update the skill itself in the same turn**,
so the project stays current. Specifically:

1. **Edit the source of truth.** Skills live in `.agents/skills/<name>/`; `.claude/skills` is a
   **symlink** to it (one place — no copy to sync). Update `SKILL.md`, the relevant
   `references/*.md`, helper `scripts/`, and any config template the change implies.
   > **Not a violation:** the "one place" rule is about the `.claude/skills` → `.agents/skills`
   > symlink only. The `edit/*` scripts are a **deliberate, kept-in-sync copy** of
   > `.agents/skills/tiktok-studio/scripts/*` — the skill package must stay self-contained so its
   > pipeline runs when installed into a fresh project that has no `edit/` yet. Don't flag this as
   > drift; just keep the two copies byte-identical when you change either (edit both in the same turn).
2. **Stay scoped & concise.** Change only what the request implies; don't rewrite unrelated
   guidance. Prefer correcting an existing line over appending a new one.
3. **Flag contradictions BEFORE applying.** If the request conflicts with another skill or an
   existing rule (e.g. `hyperframes-media` says use Whisper but you're switching to ElevenLabs;
   two skills disagree on a default), STOP and tell the user the conflict and your proposed
   resolution — don't silently diverge.
4. **Verify** edited scripts still parse/run (`bash -n`, `python3 -c "import ast..."`) and note
   what you changed.

## Commands

```bash
npm run dev          # start the preview server (long-running — keep it alive in background)
npm run check        # lint + validate + inspect
npm run render       # render to MP4
npm run publish      # publish and get a shareable link
npx hyperframes lint --verbose  # include info-level findings
npx hyperframes lint --json     # machine-readable output for CI
npx hyperframes docs <topic> # reference docs in terminal
```

> **`npm run dev` is a long-running server, not a one-shot command.** It blocks until stopped.
> In Claude Code, always run it with `run_in_background: true`. Never run it as a foreground
> command — it will time out and the server will die, breaking the browser preview.

## Documentation

**For quick reference**, use the local CLI docs command (no network required):

```bash
npx hyperframes docs <topic>
```

Topics: `data-attributes`, `gsap`, `compositions`, `rendering`, `examples`, `troubleshooting`

**For full documentation**, discover pages via the machine-readable index — do NOT guess URLs:

```
https://hyperframes.heygen.com/llms.txt
```

## Project Structure

- `index.html` — main composition (root timeline)
- `compositions/` — sub-compositions referenced via `data-composition-src`
- `meta.json` — project metadata (id, name)
- `transcript.json` — whisper word-level transcript (if generated)

## Linting — ALWAYS RUN AFTER CHANGES

After creating or editing any `.html` composition, **always** run the full check before considering the task complete:

```bash
npm run check
```

Fix all errors before presenting the result. Inspect warnings should be reviewed before rendering.

## PR Sizing

**Soft target: ≤20 files per PR.** Smaller PRs get a sharper automated review — the reviewer's
quality degrades on large diffs. This is a default, not a wall.

**Genuinely atomic and fine at any size:** a rename across many files, a regenerated asset, a
pinned-version bump applied to every `package.json` script, a mechanical import-path migration.

**Not atomic — split it:** a new feature plus an unrelated script change plus directory
scaffolding. Those are three PRs. Split by concern, not by file count.

**How Claude must behave:** before writing code for a task that will touch many files, enumerate
the files first. If the count exceeds ~20 and the work spans unrelated concerns, surface that to
the user _before implementing_ and propose 2–3 PR-sized chunks. If the user says "this is
atomic, do it as one PR," proceed and note why in the PR description. If a task starts small but
keeps growing, stop and re-plan rather than silently expanding scope. When asked "is this ready
for a PR?", include the file count in the answer.

## Branch naming — suggest one with EVERY tracked change

Any change to **git-tracked, shared** files (`edit/*` pipeline scripts, the skills under
`.agents/skills/*`, `CLAUDE.md`, root `index.html`/`meta.json`) will become a commit/PR.
**Whenever you make such a change, proactively suggest a branch name for it — every time, without
being asked.** State the suggested name plainly (and a scoped alternative if the work could be
split differently); you don't need to create the branch or commit unless the user asks.

- **Convention (match existing history):** kebab-case, concern-scoped, no date or username — e.g.
  `sticker-pipeline-improvements`, `checkup-ready-pipeline`, `fix-claude-review-turns`,
  `title-position-enhanced`. Verb-first (`add-…`, `fix-…`) or noun-first are both fine.
- **One branch per concern** (ties to PR Sizing above): if a change spans unrelated concerns,
  suggest splitting into separate branches rather than one catch-all name.
- **Not needed for video work:** editing a video under `videos/<name>/` is gitignored and produces
  no tracked change — no branch. This rule is for pipeline/skill/doc changes only.

## Concurrent sessions (several Claude Code sessions at once)

Multiple sessions can edit **different** videos in parallel. Every per-video folder and both drop
zones are gitignored (`videos/*`, `raw-inbox/*`, `screen-inbox/*`) and every pipeline script is
`<name>`-scoped, so parallel work on different `<name>`s does not collide — **provided each session
obeys these four rules:**

1. **One session = one `videos/<name>/`.** Only build/export/checkup/`finish` **your own** `<name>`.
   `edit/finish.sh <name>` deletes a whole video folder — never run it (or any other write) against
   another session's video. Pick a unique `<name>`; `edit/new.sh` refuses an existing
   `videos/<name>/`, which doubles as the lock.
2. **Ingest by explicit path.** `raw-inbox/` and `screen-inbox/` are shared drop zones. When other
   sessions may be active, pass the source explicitly (`edit/new.sh <name> path/to/clip.MOV`)
   instead of relying on the "single file in `raw-inbox/`" auto-pick — so you never grab another
   session's drop.
3. **Don't touch shared pipeline code mid-job.** `edit/*`, `.agents/skills/*`, and the root
   `CLAUDE.md`/`index.html`/`meta.json` are shared and git-tracked. A video-editing job must not
   modify them; pipeline/skill changes are a separate, single-session task.
4. **The preview server is a shared singleton — don't kill it.** Delivery here is the exported
   `videos/<name>/<name>_REC709.mp4`, watched from the folder — not the live server. If you do run
   `npm run dev`, reuse the one already running; never `--kill-all`, `--force-new`, or Ctrl-C it out
   from under other sessions.

## Key Rules

1. Every timed element needs `data-start`, `data-duration`, and `data-track-index`
2. Elements with timing **MUST** have `class="clip"` — the framework uses this for visibility control
3. Timelines must be paused and registered on `window.__timelines`:
   ```js
   window.__timelines = window.__timelines || {};
   window.__timelines["composition-id"] = gsap.timeline({ paused: true });
   ```
4. Videos use `muted` with a separate `<audio>` element for the audio track
5. Sub-compositions use `data-composition-src="compositions/file.html"` to reference other HTML files
6. Only deterministic logic — no `Date.now()`, no `Math.random()`, no network fetches
