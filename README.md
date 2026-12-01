# The X agent skill

Eleven agent skills that run your X accounts, one or several, in Claude Code,
Codex or maki. Free, MIT, no signup, no API key, nothing to connect unless you
want them to publish.

They write your posts, comment on other people's threads, handle your replies,
fix your profile and plan your week. And one of them is the virality skill: it
finds the posts that are actually outperforming in your niche, breaks each one
down into hook, structure and format, and recreates the winners in your voice,
for your audience.

Under the skills are ten tools that actually run. One keeps each account's
voice, files and login apart. One counts a post the way X
counts it (links are 23, emoji are 2). One scores your first line before you
post it. One cuts a draft into a thread that fits. One reads X's own published
ranking code and tells you what it rewards this week. One reads your analytics
export and tells you what worked, with the sample size on every claim.

**Nothing is posted until you approve it.** These skills write. You post, or,
once an account has a login, they post it after your explicit yes.

## Install

Paste this into Claude:

```
https://github.com/Jakeschincariol/x-agent-skill

Install this skill, then confirm /x-post works.
```

Or do it yourself, for Claude Code, Codex and maki at once:

```bash
git clone https://github.com/Jakeschincariol/x-agent-skill.git
cd x-agent-skill && ./install.sh
```

`install.sh` links every skill into each agent it finds (`~/.claude/skills`,
`~/.codex/skills`, `~/.config/maki/skills`), so a `git pull` updates them all.
Then it sets up the accounts folder: `shared.md`, `.gitignore`, `.env.example`,
and a git repo. It is safe to re-run, and it never overwrites a skill folder it
did not create (`--force` moves one aside). `--agents claude,codex` picks the
agents, `--skills-dir DIR` adds any other, `--dry-run` shows what it would do,
and `--uninstall` removes its links and keeps your accounts.

Or as a Claude Code plugin:

```
/plugin marketplace add Jakeschincariol/x-agent-skill
/plugin install x-agent
```

Project-local instead of global: `./install.sh --skills-dir <repo>/.claude/skills --no-home`.
No agent at all? Paste any single `SKILL.md` at the top of a chat and it runs as
a mode. You lose the Python tools, which is most of the point of `/x-post`,
`/x-viral` and `/x-human`, but the rest works.

Then create one account per X handle, each with a short name to name it by:

```bash
python3 skills/x-post/account.py init acme --short ac --context ~/docs/acme-brand-guide.md
python3 skills/x-post/account.py init jane --short jd
python3 skills/x-post/account.py list
python3 skills/x-post/account.py paths --account ac   # what to read, in order, and where the login lives
```

The accounts folder is `~/x-agents` unless you choose another. To choose, pass
`--home` once, to `install.sh` or to `account.py init`
(`./install.sh --home ~/x-agents-env`); it is saved to
`${XDG_CONFIG_HOME:-~/.config}/x-agent/config`. `$X_AGENT_HOME` overrides it
for a session. Moving
away from a folder that already holds accounts needs `account.py init --home DIR
--force`, so they are never hidden by accident.

There is no default account. Every request names one ("post this as jd"),
and every `account.py` command that acts as an account takes it as
`--account`: a request that names none stops and asks, so nothing is written
or posted as the wrong account. `--tone` or `$X_AGENT_TONE` ("in my founder
voice") puts a tone on top for one run.

```
~/x-agents/                  git repo, flat
  .gitignore                 *.env, *.cookie.header
  .env.example               the shape of a login file, tracked
  shared.md                  TRACKED: the layer every account reads first
  acme-voice.md              TRACKED: tone, Boundaries, context links
  acme-aboutme.md            TRACKED: true anecdotes and numbers
  acme.env                   UNTRACKED, chmod 600: the X login and its @handle
  acme-plan.md -log.md -swipe.md
  acme-swipe.tsv             the sheet /x-viral pulls and ranks
  jane-voice.md  jane-aboutme.md  jane.env  jane-plan.md ...
  founder-tone.md            a tone any account can put on with --tone
```

No subfolder: every file carries its name as a prefix and its role as a suffix,
so `ls` groups an account's files, `*.env` is every credential, `*-voice.md`
every account and `*-tone.md` every tone. `shared.md` is the one file every
account reads.

### Layers

Every skill reads the same stack, in this order, through `account.py paths`:

| layer | files | holds |
| --- | --- | --- |
| shared | `shared.md` + its `context:` links | what is true for every account: house style, rule files you link once |
| account | `<name>-voice.md`, `<name>-aboutme.md` + its `context:` links | who it is, how it sounds, its Boundaries, its true stories |
| tone | `<tone>-tone.md` + its `context:` links | a register for one run: "in my founder voice" |

Each layer refines the ones above it. Boundaries and rules add up: nothing
later loosens them, and a tone changes the register only. `context:` takes
any number of paths, absolute or relative to the workdir, so a style guide or a
strategy that lives elsewhere is linked rather than copied. A file linked by
two layers is read once.

The aboutme is per account on purpose. The shared layer reaches every account,
anonymous ones included, so nothing about a person goes there. Never link one
account's aboutme from another account's `context:`. The skills take anecdotes
and numbers only from an aboutme and never invent one.

### Two files per account, one git boundary

The `-voice.md` and `-aboutme.md` files are committed. The `.env` file, which
holds the login and the account's @handle, never is. `account.py` stops with
exit 2 on a credential in any committed layer file, and never prints the values
of the `.env` (`account.py env` shows key names only). It also stops when an
account's `.env` holds an unknown key, or no complete login. There is no shared fallback file: an account
without its own `<name>.env` has no login, so it can never borrow another's.

Then spend ten minutes on `shared.md` and each `<name>-voice.md` (the
templates are in [`skills/x-post/templates/`](skills/x-post/templates/)). Fill
them in, or paste five of the account's own posts and say "write the acme voice
from these". Skip it and everything comes out sounding like everyone else on the
timeline.

### Publishing (optional)

Without a login, `/x-post` stops at a copy-ready block. To let it publish
after your explicit "yes", copy `.env.example` to `<name>.env` in the accounts
folder, `chmod 600` it, and fill it in. Never commit it. Comments go on their
own lines:

```
# the @handle this login must be
TWITTER_HANDLE=@acme
# the raw Cookie header of a logged-in x.com request
TWITTER_COOKIE="auth_token=...; ct0=...; twid=..."
```

The handle sits next to the login and is pinned by you. Leave `TWITTER_HANDLE`
out the first time: `account.py verify` prints who the login is and stops.
Check it is this account, then add the line. It is never copied from the login
silently, or the check would compare the login with itself.

The voice file's `poster:` and `cli:` decide how the post goes out:

- `twitter-cli` uses [twitter-cli](https://github.com/jackwener/twitter-cli).
  `account.py verify` checks that the login is the pinned `TWITTER_HANDLE`
  before anything is posted.
- `browser` gives the same cookie header, through `account.py cookie`, to
  the agent's browser tool.
- `auto` (the default) picks whichever is available.

Whatever `poster:` says, nothing is published unless `<name>.env` holds a
complete login: `account.py paths` reports `poster none` until it does.

Account names here are not twitter-cli account names. twitter-cli (0.8.5)
has no named accounts: each run uses the `TWITTER_AUTH_TOKEN` + `TWITTER_CT0`
it finds in its environment, so each account's `<name>.env` is what ties a
skill account to an X login. It takes `TWITTER_COOKIE` or that pair,
`TWITTER_HANDLE`, and optionally `TWITTER_PROXY`. Nothing else:

```
# the raw Cookie header of a logged-in x.com request
TWITTER_COOKIE="auth_token=...; ct0=..."
# or, instead, the pair
TWITTER_AUTH_TOKEN=...
TWITTER_CT0=...
# optional: a proxy for this account only
TWITTER_PROXY=socks5://127.0.0.1:1080
```

Browser-profile logins (`TWITTER_BROWSER`, `TWITTER_CHROME_PROFILE`) are
refused. When a profile holds no valid x.com cookies, twitter-cli moves on to
other profiles and browsers, and it can post as whichever account it finds.

When stored cookies are rejected (expired, logged out), twitter-cli quietly
falls back to the cookies of any browser it finds in your home folder, which
would post as whoever is logged in there. So `account.py verify` and `exec`
run it with only this account's `TWITTER_*` variables (any set in your shell
are dropped, `TWITTER_PROXY` included: put it in `<name>.env`) and with `HOME`
set to the account's own empty folder,
`${XDG_STATE_HOME:-~/.local/state}/x-agent/<name>/`. There is no browser
there, so a rejected login fails instead of switching accounts. `account.py`
stops if a cookie store or a symlink ever appears in it. twitter-cli's caches
land there too, one set per account.

### Coming from 1.x

Your files used to live in `~/.claude/x/`. Move them:

```bash
python3 skills/x-post/account.py init <name> --short <s>
H=$(python3 skills/x-post/account.py path home)
for f in log plan swipe; do mv -n ~/.claude/x/$f.md "$H/<name>-$f.md" 2>/dev/null; done
```

Then paste the body of `~/.claude/x/voice.md` into `$H/<name>-voice.md`,
below its frontmatter. That file is the account's voice; a `<tone>-tone.md` only
holds a tone layered on top.

## The eleven

| command | | what it does |
| --- | --- | --- |
| `/x-post` | Post Writer | One idea into a post. Three hooks from [21 formulas](skills/x-post/hooks.json), scored, one draft, counted the way X counts, humanized. |
| `/x-comment` | Comment Drafter | Replies on other people's posts and threads. Nine types, picked by what the post is. Reply or quote, decided first. |
| `/x-profile` | Profile Optimizer | Scores your profile against a [12-part rubric](skills/x-profile/rubric.json) out of 100, then rewrites bio, pinned post and header in fix-first order. |
| `/x-reply` | Reply Handler | The replies under your own posts, sorted into lead / substance / peer / question / support / noise, then answered in that order. |
| `/x-plan` | Content Planner | The week: what to post, which format, when, and the 10 accounts to engage with. |
| `/x-viral` | Virality Engine | Finds what is outperforming in your niche, ranks it by multiple over each account's own median, breaks down hook, structure and format, recreates the top three for you. |
| `/x-thread` | Thread Builder | Thread, long post or single post, decided first. Then post 1, one idea per post, cut to fit, and a last post people act on. |
| `/x-human` | Humanizer | Strips em dashes, slop and invisible characters, then scores the draft on a five-check panel. |
| `/x-repurpose` | Repurposer | One video, podcast, newsletter or LinkedIn post into a week of X posts and a thread. |
| `/x-dm` | DM Handler | The first message, two follow-ups, and triage for your inbox and message requests. |
| `/x-audit` | Account Audit | Reads your analytics export. Ranks by engagement, replies and shares per impression, not by impressions. |

## The ten tools

Every one runs on a clean Python 3 with no dependencies. Seven never touch the
network. `pull.py` calls X's documented oEmbed API and `weights.py` reads a
public GitHub file; neither needs an account or a key. `account.py` sends
nothing itself: its `verify` and `exec` run twitter-cli, which reaches x.com
as the account, and only when you publish.

```bash
python3 skills/x-post/account.py paths --account ac      # which voice, which files, where the login lives
python3 skills/x-post/count.py post.txt                   # X's weighted count + six lints
python3 skills/x-post/hookscore.py hooks.txt              # score and rank first lines, name the formula
python3 skills/x-thread/thread.py draft.txt --number      # cut a draft into a thread that fits
python3 skills/x-human/humanize.py draft.txt --report     # strip the fingerprint
python3 skills/x-human/detect.py before.txt after.txt     # five-check panel, before and after
sheet=$(python3 skills/x-post/account.py path sheet --account ac)
python3 skills/x-viral/pull.py urls.txt > "$sheet"        # post URLs you picked -> text, format, date
python3 skills/x-viral/swipe.py "$sheet"                  # outliers, broken down, as a swipe file
python3 skills/x-audit/audit.py analytics.csv             # what worked, with n on every claim
python3 skills/x-plan/weights.py                          # what X's ranker rewards, live from X's code
```

### Counting the way X counts

X does not count characters. It counts weighted characters: every link is 23
however long it is, every emoji is 2 (a family emoji built from seven code
points is still 2), Chinese, Japanese and Korean are 2, and "…" is 2, which is
more than the three dots it replaces. `count.py` implements those rules, then
draws the post the way the timeline shows it:

```
  WHAT FITS
  +------------------------------------------------------+
  | Most people use AI to post more. I used it to post   |
  | less.                                                |
  |                                                      |
  | In March I cut from 3 posts a day to 1. Followers    |
  | went from 2,100 to 6,800 by August.                  |
  |                                                      |
  | The system: one idea a day, drafted with Claude, cut |
  | in half by me, and I'm there for the first hour of   |
  | replies.                                             |
  |                                                      |
  | Showing up beats post                                |
  +------------------------------------ cut here, 4 over +

  FAIL  LENGTH      284 / 280, 4 over. X will not let you post it.
  PASS  FIRST LINE  56 characters, reads in one glance
  PASS  LINKS       none
  PASS  HASHTAGS    0
  PASS  MENTIONS    0
  PASS  ENDING      no reflex bait
```

With `--premium` the limit is 25,000 and the box shows where the timeline cuts
a long post to "Show more", at about 280. It also flags an @mention past that
point, because X does not notify it.

### The hook

On X the first line is not the start of the post. It is most of the post.
`hookscore.py` scores it on five properties (length, specificity, stakes,
whether the payoff is up front, who it is aimed at), flags the dealbreakers,
and names which of the 21 formulas it uses:

```
HOOK RANKING
==============================================================================
-> 100.0 STRONG  Nobody tells you your first 1,000 followers come from rep...
        #6 Nobody Tells You  ·  weakest: LENGTH (100)
    78.4 STRONG  I posted every day for 90 days. Here's what actually move...
        #2 Number Reveal  ·  weakest: FRONTLOAD (70)
    52.2 OK      The hottest new marketing hire is a skill file.
        #7 The Hottest New  ·  weakest: SPECIFICITY (15)
    36.2 WEAK    Hey guys, here are some thoughts on growing on X
        #21 The One-Liner  ·  weakest: STAKES (20)
        dealbreaker: Greeting. Nobody opened X to be greeted.
     4.8 WEAK    A thread 🧵
        #16 Thread Promise  ·  weakest: FRONTLOAD (0)
        dealbreaker: Opens on the word "thread". That is packaging. Put the
                     payoff in line 1 and let X's own UI say it is a thread.
```

Every formula in [`hooks.json`](skills/x-post/hooks.json) carries a template,
a filled example, what it is for, how it usually gets ruined, and a regex, so
the same 21 names describe a hook you are writing and a hook you found in
someone else's feed. That is what lets `/x-viral` say "the top third of your
niche is The Hottest New and Field Report" instead of "posts that did well".

### The virality engine

```bash
sheet=$(python3 skills/x-post/account.py path sheet --account ac)
python3 skills/x-viral/pull.py urls.txt > "$sheet"
# fill in the views column from the posts, they are public on every post
out=$(python3 skills/x-post/account.py path swipe --account ac) && python3 skills/x-viral/swipe.py "$sheet" --out "$out"
```

Raw numbers are not evidence. An account with 900,000 followers doing 400,000
views had an ordinary Tuesday; an account with 6,000 doing the same found
something copyable. So `swipe.py` ranks on the **outlier multiple**, each
post's views over its own account's median, computed from the 10 to 15 posts
you collected per account. Accounts with too few posts are skipped instead of
ranked on noise. Then each post gets broken down:

- **hook**: which of the 21 formulas, and its score
- **structure**: one line, one paragraph, short lines, a list, a long post, a thread
- **format**: text, media, link, long

It compares the top third with the bottom third on all three, lists the hooks
it could not classify (read those, they are where a new formula is hiding) and
writes a swipe file with the reusable shape of each winner. `/x-viral` then
recreates the top three in your voice: the found post's structure, none of its
words.

### What X rewards, from X

X open-sourced its current recommendation system in January 2026 and has
published the production ranking weights in it since August. They move: two
of them changed in the week this pack was written. So `weights.py` reads the
file live and prints it with the date of its last change:

```
X FOR YOU RANKER  ·  action weights  ·  live from GitHub, last changed 2026-09-29 (commit a707cc2)
==============================================================================
REWARDED                                  weight   vs a like
  share by copying the link                     20     40.0x
  + added to a reply between mutuals            15     30.0x
  reply                                          5     10.0x
  share by DM                                    5     10.0x
  quote                                          5     10.0x
  follow the author                              4      8.0x
  share (any)                                    2      4.0x
  repost                                         1      2.0x
  like                                         0.5      1.0x
  ...
PUNISHED
  report                                      -234
  mute the author                            -58.8
  "not interested"                          -47.52
  block the author                           -31.2
```

Read it the way X's own comment in that file says to: each weight multiplies
the *predicted probability* of an action for a given viewer, not a count of
actions, so "a reply is worth ten likes" is the wrong conclusion. The right
one is the direction. Write things people reply to, quote and send to one
friend. Do not write the things people mute.

### The humanizer

`humanize.py` strips invisible characters, fixes typography (em dash to comma,
curly to straight) and replaces 176 stock words and phrases from
[`slop.json`](skills/x-human/slop.json), including an X block: "if you found
this thread helpful", "RT if you agree", "let's dive in". It keeps the
invisible characters that emoji need, so 👨‍💻 stays one emoji. Structural tells
("A thread 🧵" as the hook, "it's not just X, it's Y", a pile of hashtags) are
flagged, not rewritten, because changing the shape of a sentence needs
judgement.

`detect.py` scores five checks: burstiness, specificity, slop density,
fingerprint, voice. A post of one or two sentences cannot show burstiness or a
specificity density, so those sit out as n/a and the output says it scored on
3 of 5 rather than pretending.

A deliberately bad post, the automatic passes, then a rewrite by hand:

```
  HUMAN SCORE   #####...................  19.6   FLAGGED     the original
  HUMAN SCORE   ##########..............  42.9   FLAGGED     after humanize.py alone
  HUMAN SCORE   #####################...  85.7   PASS        after rewriting the flagged lines
```

The script gets you the first 23 points. The last 43 are the part it
deliberately leaves to you.

## The fine print, which is the honest part

**These skills do not post, reply, like, follow or DM.** X's API does allow
posting with your own developer app and OAuth, unlike LinkedIn's. As of
September 2026 it is pay-per-use: $0.015 a post, $0.20 for a post with a link,
credits bought upfront ([pricing](https://docs.x.com/x-api/getting-started/pricing)).
It is still not built here, on purpose. X's
[automation rules](https://help.x.com/en/rules-and-policies/x-automation)
prohibit automated likes, bulk follows and unsolicited automated replies, and
AI reply bots need X's written approval, and replies and comments are most of
what this pack writes. So every skill ends the same way: a copy-ready block,
and you paste it.

**`/x-viral` reads, it does not scrape.** X's Terms prohibit crawling or
scraping "in any form, for any purpose" without written consent. You pick the
posts; `pull.py` only fetches URLs you give it, through the documented oEmbed
API, one per second, capped at 100 a run. It never logs in, never uses your
session and never fetches counts. You read those off the screen.

**`hookscore.py` is a lint, not a predictor.** The same five-property panel,
tested on 74 real short-form hooks in the Instagram version of this pack,
separated real hooks from deliberately bad ones well (AUC 0.83) and a
creator's own hits from their own misses barely at all (AUC 0.56, a coin flip
is 0.50). It has not been re-calibrated on X. It catches labels, greetings and
hooks with nothing concrete in them. It will not tell you which of two decent
hooks will travel. `/x-audit` on your own posts will.

**The link question is left to your data.** X says it stopped down-ranking
posts with links more than a year ago (Musk and Nikita Bier, July 2026). An
independent analysis in January 2026 still measured fewer views on them. The
pack does not pick a side. `/x-audit` splits your posts by format and tells
you which is true for your account.

**The five detection checks are local heuristics**, not GPTZero, Originality,
Copyleaks, Winston or Turnitin. They do not call those services and cannot
promise their verdicts. Nobody can honestly sell you "undetectable".

**Nothing here fabricates.** No invented metrics, clients or outcomes go under
your name. If a draft needs a number you have not given, it comes back with
`{{your number}}` in it and a flag, every time.

## Files

```
install.sh                       links the skills into each agent, sets up the accounts folder
skills/x-post/hooks.json         21 hook formulas: template, example, use, trap, match regex
skills/x-post/hookscore.py       five-property hook panel + formula classifier
skills/x-post/count.py           X's weighted character count + six lints
skills/x-post/account.py         accounts, layers, paths, safe publishing
skills/x-post/templates/         shared, voice, aboutme, gitignore, env.example: used by init
skills/x-thread/thread.py        draft -> thread that fits, five thread lints
skills/x-viral/pull.py           post URLs -> swipe sheet, via X's oEmbed API
skills/x-viral/swipe.py          outlier ranking + hook / structure / format breakdown
skills/x-audit/audit.py          analytics export -> what worked, with n
skills/x-plan/weights.py         X's published ranking weights, live
skills/x-human/slop.json         176 terms, 18 invisible classes, 18 structural tells
skills/x-human/humanize.py       the three cleaning passes
skills/x-human/detect.py         the five-check panel
skills/x-profile/rubric.json     the 100-point profile score
```

Your own files live in your workdir, flat: `shared.md` for every
account; per account `<name>-voice.md`, `<name>-aboutme.md`, the untracked
`<name>.env`, and `<name>-plan.md`, `<name>-log.md`, `<name>-swipe.md`; and
`<tone>-tone.md` files for tones. The skills read each other's, always for the active
account.

## Credit

Made by Jake Schincariol, [opusjake.ai](https://opusjake.ai). Siblings:
[LinkedIn](https://github.com/Jakeschincariol/linkedin-agent-skill),
[Instagram](https://github.com/Jakeschincariol/instagram-agent-skill),
[YouTube](https://github.com/Jakeschincariol/youtube-agent-skill).

## License

MIT. Take it, change it, ship it.
