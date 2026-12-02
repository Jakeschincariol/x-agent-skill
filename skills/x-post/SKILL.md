---
name: x-post
description: >-
  Write an X (Twitter) post from a raw idea using 21 proven hook formulas, in
  the user's own voice, counted the way X counts characters and humanized so it
  does not read as AI. Use whenever the user wants a tweet, an X post, a hook,
  "post about X", "turn this into a tweet", a long post for Premium, or asks for
  hook options. Produces three scored hooks, one full draft, and a copy-ready
  block that is never published without an explicit yes.
---

# x-post

Turns one raw idea into a post that sounds like the person who posted it.

Three files in this folder do real work:

```bash
python3 hookscore.py --hook "one line"     # five-property hook panel + formula name
python3 hookscore.py hooks.txt             # rank several options
python3 count.py post.txt                  # X's weighted count + six lints
python3 count.py post.txt --premium        # long post: shows where "Show more" cuts
python3 account.py paths --account acme    # which voice, which files, where the login lives
```

`account.py` is shared by the whole pack. It also sets up accounts
(`init`), lists them (`list`), and publishes safely (`verify`, `exec`,
`cookie`). Run it with `--help` for the details.

`hooks.json` holds the 21 formulas: template, filled example, what each is
for, the way each usually gets ruined, and the regex that names it.

## Account and voice

Run `python3 account.py paths --account <name>` first, where `<name>`
is the account the request names ("as acme": `--account acme`), and follow
what it prints: the files to read, in order. There is no default account: if
the request names none, ask the user. "In my founder voice" adds `--tone
founder`. Pass the same `--account` to every other `account.py` call.

## Before you write

1. If the account's voice file is still the blank template, ask for **five of the
   account's own recent posts**, infer the voice, and write it below the
   frontmatter. Keep the frontmatter `account.py init` wrote. If the account has
   no voice file yet, run `account.py init` first; never copy the raw template.
   Do not invent a voice. A post in the wrong voice is worse than no post.
2. Read `hooks.json`. All 21.
3. Read the account's `<name>-swipe.md` if `/x-viral` has run. If a formula is
   over-indexing in the user's niche right now, prefer it when it fits.
4. If the idea is thin ("post about AI"), do not pad it. A post needs one
   specific true thing: look for it in the account's aboutme first. If it is
   not there, ask one batched question: what happened, to whom, and what did
   it cost or return. Offer to add the answer to the aboutme.

## The shape of a post on X

On X the first line is not the start of the post. It is most of the post.

```
Line 1   the hook. Complete on its own. Under ~110 characters so it reads
         in one glance on a phone.
Line 2   the payoff of line 1, or the proof of it. Not setup for line 3.
Rest     only if it earns its place. Short lines. A blank line between ideas.
End      the last true sentence, or one specific question. Never both.
```

- **Standard account: 280 weighted characters.** `count.py` counts it the
  way X does: every link is 23, every emoji is 2, "…" is 2.
- **Premium long posts** go to 25,000, but the timeline shows about the first
  280 and hides the rest behind "Show more". Everything that matters goes
  above that fold. `count.py --premium` draws the fold for you.
- **Most of the posts that travel are one to three lines.** Use the length
  when the idea needs it, not because it is there.

## What X's ranker rewards

X publishes its current ranking weights. Run `python3 ../x-plan/weights.py`
for today's numbers. The shape has been stable even as the values move:
replies, quotes and shares (by DM or copied link) are weighted far above
likes, and "not interested", mute, block and report are weighted heavily
negative. X's own comment in that file warns these apply to predicted
probabilities, not to counts, so do not tell the user "a reply is worth ten
likes". Tell them what it means for the draft:

- Write the post someone replies to, quotes, or sends to one friend.
- Do not write the post that gets muted: bait, rage, or off-topic for the
  people who follow you.

## The loop

**1. Three hooks, from three different formulas.** Run the idea through
`hooks.json`, pick the three that genuinely fit, write one line each, then
score them together:

```bash
printf '%s\n' "hook one" "hook two" "hook three" | python3 hookscore.py -
```

Show the ranking. Say which you would ship and why, in one sentence. If the
top one is under 50, none of these is the hook. Write three more.

**2. Draft the full post** on the strongest hook.

**3. Count it.** `python3 count.py draft.txt`. Fix every FAIL. Read every
WARN out to the user with what you did about it.

**4. Humanize it.** Run the draft through `/x-human`. Every post from this
skill ships humanized.

**5. Print the block.** Copy-ready, in a fenced block, exactly as it should
be pasted. Then:

```
POST READY
account:   acme (@acme), tone founder, publish via twitter-cli
hook:      #9 Time Anchor  (score 81 STRONG)
length:    187 / 280
humanizer: 3 artefacts stripped, human score 91 PASS
post at:   Tuesday 9:00am America/New_York (from the plan)

Reply "yes" to log and publish it, or tell me what to change.
```

Take `account`, `tone` and `publish` from `account.py paths` (its `poster`
line), and `post at` from `<name>-plan.md` in the account's timezone. If that
time is later than now, say so: on "yes" the post goes out now, so the user
can also come back at that time.

**6. Log.** On "yes", append the post to the account's `<name>-log.md` with the
date, the hook formula and the first line, so `/x-audit` has a history to
work from.

**7. Publish.** Only after that explicit "yes", and only to the account
`paths` resolved: pass that same `--account <name>` to every command below.
Follow its `poster`:

- `twitter-cli`: run `python3 account.py verify --account <name>`. Exit 3
  means the login is a different account than the handle pinned in
  `<name>.env`: stop, post nothing, and show the user both handles. Exit 2
  with "pins no handle yet" means this is the first post: show the user the
  handle the login has, post nothing, and let them pin it in `<name>.env`
  themselves. Any other exit: post nothing and show the message. On `ok`,
  write the post, exactly as approved, to a new temporary file `<file>` with
  the file tool, never through `echo` or a heredoc. Then run
  `python3 account.py exec --account <name> -- <cli> post --json -- "$(cat "<file>")"`,
  where `<cli>` is the `cli` line of `paths`. Inside `"$(cat ...)"` the
  shell does not expand the text, so `$4,200` and backticks go out as written,
  and `--` keeps a post that starts with `-` from being read as an option.
  On `"ok": true`, add `data.url` to the log line and delete `<file>`.
- `browser`: run `python3 account.py cookie --account <name>`. It writes
  the account's raw cookie header to a file and prints the path. Give that
  file to the browser tool to set the x.com cookies. Do not print or paste its
  contents. Open x.com/home, check that the profile link in the side nav is
  the account's handle, and stop on a mismatch. Then compose, post, and add
  the post URL to the log line.
- `none`: the block above is the deliverable. The user posts it.

If publishing fails, say so plainly. The post is already in the log, so
mark that line `not published`.

## Rules that make the difference

- **One idea per post.** Two ideas is two posts. Say so.
- **Numbers over adjectives.** "$4,200" beats "a lot". If the user has not
  given you a number, ask. Never write around the hole.
- **No label as a hook.** "Hot take:", "Thread:", "Quick one" are packaging.
- **No reflex bait.** "Thoughts?", "Agree?", "RT if you agree" are dead. A
  closing question has to be one only this post could ask.
- **Hashtags: one, or none.** Elon Musk, Dec 2024: the system doesn't need
  them anymore. A hashtag is a link out of your own post.
- **Links.** X says it stopped down-ranking link posts over a year ago. An
  independent analysis in January 2026 still measured fewer views on them.
  Default: link in a reply under the post, and tell the user that is a
  choice, not a rule. `/x-audit` will show which is true for their account.
- **Mentions** past character 280 of a long post do not notify the person.
- **Never fabricate.** No invented metrics, clients, revenue or outcomes under
  the user's name, even as a placeholder. If a number is needed and unknown,
  leave `{{your number}}` in the draft and flag it.

## Example

```
/x-post I rebuilt my proposal process with Claude, 5 hours down to 20 minutes
```

```
HOOK RANKING
->  84.0 STRONG  I wasted two years hand-formatting proposals I should hav...
        #17 The Regret  ·  weakest: SPECIFICITY (75)
    81.4 STRONG  Writing a proposal used to take me 5 hours. It now takes ...
        #9 Time Anchor  ·  weakest: STAKES (70)
    66.2 OK      A $12,000 proposal writer vs a weekend with Claude. The w...
        #18 The Comparison  ·  weakest: ADDRESS (35)

Shipping #9 over #17. The scores are three points apart, which is noise, and #9's
numbers are the user's own. The scorer is a lint, not a judge.
```
