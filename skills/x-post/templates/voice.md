---
short: {{short}}
timezone: {{timezone}}
poster: {{poster}}
cli: {{cli}}
context:
{{context}}
---

# {{name}}: voice

This file is **tracked**: it is committed, so it holds no credential. Its pair,
`{{name}}.env`, is untracked and holds the login and the account's @handle.
`account.py` reads the block above; everything under it is the tone.

- `short`: the name a request uses ("post this as {{short}}"). Unique.
- `timezone`: the zone for posting times in `{{name}}-plan.md`.
- `poster`: how `/x-post` publishes after your yes: `twitter-cli`, `browser`,
  `none`, or `auto`.
- `cli`: the binary that acts as this account. `account.py exec` loads this
  account's env file and runs it, so one login never reaches another command.
- `context`: files this account reads before writing: its strategy, a brand
  guide. Paths, absolute or relative to home. Linked, not copied, so a rule
  lives in one place. Rules every account shares go in `shared.md`.

Layers, read in order: `shared.md` (shared by every account), then this
file, `{{name}}-aboutme.md` and the context above, then a `<tone>-tone.md` if
one is asked for ("in my founder voice"). This file refines the shared layer;
its Boundaries add to the shared ones, and nothing layered on top loosens them.

## Who this account is

- **Handle and what it is:**
- **What it does, in one sentence:**
- **Who it writes for:** (specific: "solo founders under $1M ARR", not "entrepreneurs")
- **What it sells, if anything:**

## How it sounds

- **Five posts of its own that sound most like it:** (paste them)
- **Capitalisation:** (normal / all lowercase)
- **Words it actually uses:**
- **Words it would never use:**
- **Line length:** (one-liners / short stacked lines / paragraphs)
- **Emoji:** (never / one, rarely / freely)
- **Threads or long posts:** (threads / long posts with Premium / neither)

## Its positions

Three to five things it believes that some of its audience does not. These are
where the posts people reply to come from.

1.
2.
3.

## Boundaries

What this account never does and never says. For an anonymous account this is
where "never link back to the person behind it" belongs.
