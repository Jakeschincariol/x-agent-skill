#!/usr/bin/env python3
"""
account.py - which X account, which voice, and where their files live.

Every skill in the pack calls this first, so "post this as acme in my founder
voice" resolves the same way everywhere.

The workdir (home) is a git repo, flat, no subfolder: every file carries its
name as a prefix and its role as a suffix, so `ls` groups an account's files
and the git boundary is readable from the name:

    <home>/                            git repo
      .gitignore                       *.env *.cookie.header
      .env.example                     the shape, once, tracked
      shared.md                        TRACKED: the layer every account reads first
      <name>-voice.md                  TRACKED: the account, its tone, Boundaries, links
      <name>-aboutme.md                TRACKED: true anecdotes and facts, optional
      <name>.env                       UNTRACKED, chmod 600: the login and its handle
      <name>-plan.md -log.md -swipe.md  TRACKED working notes
      <name>-swipe.tsv                 TRACKED: the sheet /x-viral pulls and ranks
      <name>.cookie.header             written by `cookie`, chmod 600
      <tone>-tone.md                   TRACKED: a tone layered on top with --tone

Layers, read in this order, each refining the ones before it:

    shared   shared.md, then its context: links
    account  <name>-voice.md, <name>-aboutme.md, then its context: links
    tone     <tone>-tone.md, then its context: links (only with --tone)

Any voice file may list `context:` links: files elsewhere holding rules, a
strategy or a style guide, linked rather than copied, absolute or relative to
home. The Boundaries and rules of every layer add up; nothing later loosens them.
A tone changes the register only. The aboutme is per account on purpose: the
shared layer reaches every account, including anonymous ones.

Home:     --home > $X_AGENT_HOME > `home = ...` in the config file > ~/x-agents.
          `init --home PATH` writes PATH to the config file once.
Account:  --account, always. There is no default account, no env variable and
          no fallback to the only account: a request that names no account
          stops, so nothing is ever written or posted as the wrong one. An
          account is named by its file stem (<name>-voice.md) or its short name.
Tone:     --tone > $X_AGENT_TONE > none.

<name>.env holds one complete login, TWITTER_COOKIE (the raw Cookie header) or
TWITTER_AUTH_TOKEN + TWITTER_CT0; TWITTER_HANDLE, the @handle that login must
be; and optionally TWITTER_PROXY. Nothing else: anything less or more stops
with exit 2. A browser-profile login (TWITTER_BROWSER, TWITTER_CHROME_PROFILE)
is refused: twitter-cli falls back from it to other profiles and browsers.
There is no shared fallback file: an account without its own <name>.env has no
login. Every layer file is tracked, so a credential in one stops with exit 2.
The agent never reads <name>.env; `account.py env` shows its key names, masked.

`verify` and `exec` run the cli with only this account's TWITTER_* variables
(inherited ones are dropped) and with HOME set to the account's own empty state
folder (${XDG_STATE_HOME:-~/.local/state}/x-agent/<name>). When the login is
rejected, twitter-cli quietly falls back to the cookies of any browser it finds
under HOME, which would post as whoever is logged in there. Under that HOME
there is no browser, so it fails instead. Its caches land there too, per account.

The handle sits next to the login, untracked, and is pinned by the user: the
first `verify` prints who the login is and stops until the user writes
TWITTER_HANDLE. It is never copied from the login silently, or the check would
compare the login with itself.

Exit 2 means a human has to choose or fix something: the message says what.
Exit 3 (verify) means the logged-in X account is not the pinned TWITTER_HANDLE.

Config file: ${XDG_CONFIG_HOME:-~/.config}/x-agent/config

Usage
  python3 account.py init                   # the home only: shared.md, .gitignore, .env.example
  python3 account.py init acme --short ac --context ~/docs/acme-brand.md
  python3 account.py list
  python3 account.py paths --account ac [--tone founder] [--json]
  python3 account.py path context --account ac   # every linked file, all layers
  python3 account.py env --account ac            # .env key names, values masked
  python3 account.py path swipe --account ac
  python3 account.py where
  python3 account.py path home                   # the home, no account needed
  python3 account.py verify --account ac         # cli whoami == TWITTER_HANDLE
  python3 account.py exec --account ac -- twitter post "..."
  python3 account.py cookie --account ac         # browser publishing
"""

import argparse
import json
import os
import re
import shutil
import stat
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATES = os.path.join(HERE, "templates")
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9_-]*$")
NOTE_KINDS = ("log", "plan", "swipe")
ENV_SUFFIX = ".env"
COOKIE_SUFFIX = ".cookie.header"
VOICE_SUFFIX = "-voice.md"
ABOUT_SUFFIX = "-aboutme.md"
TONE_SUFFIX = "-tone.md"
SHARED_FILE = "shared.md"
DEFAULT_HOME = "~/x-agents"
SHEET_SUFFIX = "-swipe.tsv"
PATH_KEYS = ("home", "shared", "voice", "aboutme", "tone", "log", "plan", "swipe", "sheet", "env", "context")
# Each login shape twitter-cli accepts, and the keys it needs, all non-empty.
LOGIN_SHAPES = {"cookie": ("TWITTER_COOKIE",),
                "token pair": ("TWITTER_AUTH_TOKEN", "TWITTER_CT0")}
HANDLE_KEY = "TWITTER_HANDLE"
ENV_KEYS = {k for keys in LOGIN_SHAPES.values() for k in keys} | {HANDLE_KEY, "TWITTER_PROXY"}
BROWSER_KEYS = ("TWITTER_BROWSER", "TWITTER_CHROME_PROFILE")
LOGINS = ", or ".join(" + ".join(keys) for keys in LOGIN_SHAPES.values())
PLACEHOLDER = "..."
POSTERS = ("auto", "twitter-cli", "browser", "none")
NONE_YET = "none yet (run: account.py init <name> --short <s>)"


class Stop(Exception):
    """A choice only the user can make, or a setup step that is missing."""


# ---------------------------------------------------------------- config

def config_path():
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(base, "x-agent", "config")


def parse_kv(path):
    """KEY=value lines, for the config file and the .env files alike.

    Blank lines, `# comments` and a leading `export ` are skipped. A quoted value
    keeps everything between its quotes. An unquoted value ends at a `#` that
    starts it or follows a space: an inline comment is never part of a value (a
    profile name with a comment glued on would pass as a login, and `KEY= # todo`
    would pass as a set key).
    """
    out = {}
    with open(path, encoding="utf-8-sig") as fh:
        for line in fh:
            line = line.strip()
            if line.startswith("export "):
                line = line[7:].lstrip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            v = v.strip()
            if v[:1] in ("\"", "'") and v[0] in v[1:]:
                v = v[1:v.index(v[0], 1)]
            else:
                v = re.split(r"(?:^|\s)#", v, maxsplit=1)[0].strip()
            out[k.strip()] = v
    return out


def read_config():
    try:
        return parse_kv(config_path())
    except FileNotFoundError:
        return {}


def write_config(cfg):
    path = config_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("# x-agent skill pack, written by account.py\n")
        for k, v in cfg.items():
            fh.write(f"{k} = {v}\n")


def norm_path(p):
    return os.path.abspath(os.path.expanduser(p))


def link_path(p):
    """A path as typed, made absolute from the current directory, with ~ for the user's home."""
    path, home = norm_path(p), os.path.expanduser("~")
    return "~" + path[len(home):] if path == home or path.startswith(home + os.sep) else path


# ---------------------------------------------------------------- home

def resolve_home(flag):
    if flag:
        return norm_path(flag), "--home"
    if os.environ.get("X_AGENT_HOME"):
        return norm_path(os.environ["X_AGENT_HOME"]), "$X_AGENT_HOME"
    cfg = read_config()
    if cfg.get("home"):
        return norm_path(cfg["home"]), "config"
    return norm_path(DEFAULT_HOME), "default"


# ---------------------------------------------------------------- accounts

def frontmatter(path):
    meta = {}
    try:
        with open(path, encoding="utf-8-sig") as fh:
            lines = fh.read().splitlines()
    except FileNotFoundError:
        return meta
    if not lines or lines[0].strip() != "---":
        return meta
    key = None
    for line in lines[1:]:
        s = line.strip()
        if s == "---":
            break
        if s.startswith("- ") and key is not None:
            if not isinstance(meta[key], list):
                meta[key] = []
            meta[key].append(s[2:].strip().strip("\"'"))
        elif ":" in line:
            k, v = line.split(":", 1)
            k = k.strip()
            meta[k] = v.strip().strip("\"'")
            key = None if meta[k] else k
    return meta


def as_list(v):
    if isinstance(v, list):
        return v
    return [v] if v else []


SECRET_RE = re.compile(r"(?:^TWITTER_[A-Z0-9_]+=|auth_token=|ct0=)", re.IGNORECASE)


def check_no_secrets(path, account):
    """Every layer file is committed, so none may carry the login."""
    try:
        with open(path, encoding="utf-8-sig") as fh:
            for n, line in enumerate(fh, 1):
                if SECRET_RE.search(line):
                    raise Stop(f"{path} line {n} carries a credential. It is committed: "
                               f"put the login in {env_path(account)}")
    except FileNotFoundError:
        pass


# ---------------------------------------------------------------- files

def account_file(home, name, suffix):
    """Flat layout: every account file is <name><suffix> in home."""
    return os.path.join(home, name + suffix)


def note_path(account, kind):
    """A working note: <name>-log.md, <name>-plan.md, <name>-swipe.md."""
    return account_file(account["home"], account["name"], f"-{kind}.md")


def env_path(account):
    """The account's own <name>.env. Never a shared file: that would hand one login to every account."""
    return account_file(account["home"], account["name"], ENV_SUFFIX)


def account_cli(account):
    return account["meta"].get("cli") or "twitter"


def warn_if_readable(path):
    if os.stat(path).st_mode & (stat.S_IRWXG | stat.S_IRWXO):
        print(f"warning: {path} is readable by others, run: chmod 600 {path}", file=sys.stderr)


def resolve_link(home, link):
    link = os.path.expanduser(link)
    return link if os.path.isabs(link) else os.path.join(home, link)


def tone_path(home, tone):
    """`founder`, `founder-tone.md` or a path."""
    tone = tone.strip()
    if "/" in tone or tone.startswith("~"):
        return os.path.expanduser(tone)
    for suffix in (TONE_SUFFIX, ".md"):
        if tone.endswith(suffix):
            tone = tone[:-len(suffix)]
            break
    return os.path.join(home, tone + TONE_SUFFIX)


def load_accounts(home):
    accounts = []
    if not os.path.isdir(home):
        return accounts
    for entry in sorted(os.listdir(home)):
        if not entry.endswith(VOICE_SUFFIX):
            continue
        name = entry[:-len(VOICE_SUFFIX)]
        vf = os.path.join(home, entry)
        meta = frontmatter(vf)
        check_voice(vf, meta)
        accounts.append({"name": name, "home": home, "voice_file": vf,
                         "short": meta.get("short") or name, "meta": meta})
    return accounts


def check_voice(path, meta):
    """The frontmatter `init` writes, still valid: a raw copy of the template keeps its {{placeholders}}."""
    left = sorted(k for k, v in meta.items() if "{{" in str(v))
    if left:
        raise Stop(f"{path}: {', '.join(left)} still hold a {{{{placeholder}}}} of the template. Keep the "
                   "frontmatter `account.py init` wrote, or fill these in")
    if meta.get("short") and not NAME_RE.match(meta["short"]):
        raise Stop(f"{path}: short '{meta['short']}': use lowercase letters, digits, '-' or '_'")
    if meta.get("poster") and meta["poster"] not in POSTERS:
        raise Stop(f"{path}: poster '{meta['poster']}': use one of {', '.join(POSTERS)}")


def id_map(accounts):
    """Every way to name each account -> account names it points at."""
    ids = {}
    for a in accounts:
        for i in {a["name"], a["short"]}:
            ids.setdefault(i, set()).add(a["name"])
    return ids


def check_conflicts(accounts):
    clashes = sorted(f"'{i}' -> {', '.join(sorted(n))}" for i, n in id_map(accounts).items() if len(n) > 1)
    if clashes:
        raise Stop("short names clash, fix `short:` in the <name>-voice.md files: " + "; ".join(clashes))


def describe(accounts):
    if not accounts:
        return NONE_YET
    return ", ".join(f"{a['short']} ({a['name']})" for a in accounts)


def find(accounts, ident):
    ident = (ident or "").strip().lstrip("@")
    names = id_map(accounts).get(ident)
    if not names:
        raise Stop(f"no account '{ident}'. Known: {describe(accounts)}")
    return next(a for a in accounts if a["name"] in names)


def resolve_account(home, flag):
    """Only --account names the account: no default, so a request never lands on the wrong one."""
    accounts = load_accounts(home)
    check_conflicts(accounts)
    if not flag:
        raise Stop(f"which account? Ask the user, then pass --account. Accounts: {describe(accounts)}")
    return find(accounts, flag)


def current_account(args):
    """The account a command acts as, from --home and --account."""
    home, _ = resolve_home(args.home)
    return resolve_account(home, args.account)

# ---------------------------------------------------------------- tones

def list_tones(home):
    if not os.path.isdir(home):
        return []
    return sorted(f[:-len(TONE_SUFFIX)] for f in os.listdir(home) if f.endswith(TONE_SUFFIX))


def resolve_tone(home, flag):
    """A <tone>-tone.md layered on top for this run, or None."""
    for v, source in ((flag, "--tone"), (os.environ.get("X_AGENT_TONE"), "$X_AGENT_TONE")):
        if v:
            p = tone_path(home, v)
            if not os.path.exists(p):
                raise Stop(f"no tone '{v}' at {p}. Tones: {', '.join(list_tones(home)) or 'none'}")
            return p, source
    return None, "none"


def shared_path(home):
    return os.path.join(home, SHARED_FILE)


def shared_layer(home):
    """shared.md when it exists, else None: the shared layer is optional."""
    path = shared_path(home)
    return path if os.path.exists(path) else None


def sheet_path(account):
    return account_file(account["home"], account["name"], SHEET_SUFFIX)


def cookie_path(account):
    return account_file(account["home"], account["name"], COOKIE_SUFFIX)


def aboutme_path(account):
    return account_file(account["home"], account["name"], ABOUT_SUFFIX)


def build_layers(home, account, tone):
    """shared, account, tone: each a voice file (+ the aboutme for the account) and its context links.

    A file linked by two layers is read once, where it first appears.
    """
    plan = []
    if shared_layer(home):
        plan.append(("shared", [shared_layer(home)]))
    about = aboutme_path(account)
    plan.append(("account", [account["voice_file"]] + ([about] if os.path.exists(about) else [])))
    if tone:
        plan.append(("tone", [tone]))
    seen, layers = set(), []
    for role, files in plan:
        for f in files:
            check_no_secrets(f, account)
        links = [resolve_link(home, c) for c in as_list(frontmatter(files[0]).get("context"))]
        fresh = set(files + links) - seen
        seen |= fresh
        layers.append({"role": role,
                       "files": [f for f in files if f in fresh],
                       "context": [c for c in links if c in fresh]})
    return layers


# ---------------------------------------------------------------- resolve

def resolve(args):
    home, home_src = resolve_home(args.home)
    account = resolve_account(home, args.account)
    tone, tone_src = resolve_tone(home, args.tone)
    layers = build_layers(home, account, tone)
    env_file, creds = read_env(account)
    login, login_state = env_state(env_file, creds)
    poster, poster_src = effective_poster(account, login, login_state)
    context = [c for layer in layers for c in layer["context"]]
    paths = {
        "home": home,
        "shared": shared_layer(home),
        "voice": account["voice_file"],
        "aboutme": aboutme_path(account),
        "tone": tone,
        "sheet": sheet_path(account),
        "env": env_path(account),
        "context": context,
    }
    for kind in NOTE_KINDS:
        paths[kind] = note_path(account, kind)
    return {
        "home": home, "home_source": home_src,
        "account": account["name"], "short": account["short"],
        "handle": env_handle(creds),
        "timezone": account["meta"].get("timezone", ""),
        "cli": account_cli(account),
        "poster": poster, "poster_source": poster_src,
        "login": login, "login_state": login_state,
        "tone_source": tone_src,
        "layers": layers,
        "read": [x for layer in layers for x in layer["files"] + layer["context"]],
        "paths": paths,
        "exists": {k: bool(p) and os.path.exists(p) for k, p in paths.items() if not isinstance(p, list)},
    }


def mask(key, value):
    """Every value hidden but the handle: a short secret is still a secret."""
    return value if key == HANDLE_KEY else f"<{len(value)} chars, not printed>"


def cmd_env(args):
    """The env file's key names with values masked, so an agent can see the shape without the secret."""
    path, creds = read_env(current_account(args))
    if creds is None:
        raise Stop(f"no {path}. The agent never reads it; ask the user to create it, chmod 600")
    warn_if_readable(path)
    print(path + "  (untracked)")
    for k, v in sorted(creds.items()):
        print(f"  {k} = {mask(k, v)}")
    print(f"login: {login_shape(creds, path)}")


# ---------------------------------------------------------------- commands

def cmd_where(args):
    home, src = resolve_home(args.home)
    print(f"home    {home}  ({src})")
    print(f"config  {config_path()}")


def cmd_list(args):
    home, _ = resolve_home(args.home)
    accounts = load_accounts(home)
    check_conflicts(accounts)
    print(f"accounts in {home}  (name one with --account)")
    if not accounts:
        print("  " + NONE_YET)
    w = max([len(a["short"]) for a in accounts] + [5])
    n = max([len(a["name"]) for a in accounts] + [4])
    for a in accounts:
        handle = env_handle(read_env(a)[1])
        print(f"  {a['short']:<{w}}  {a['name']:<{n}}  {'@' + handle if handle else '-':<16}  "
              f"{os.path.basename(a['voice_file'])}")
    print("tones (layer one on top with --tone)")
    for v in list_tones(home) or ["(none)"]:
        print(f"  {v}")


def cmd_paths(args):
    r = resolve(args)
    if args.json:
        print(json.dumps(r, indent=2))
        return
    ok = lambda k: "ok" if r["exists"][k] else "missing"
    p = r["paths"]
    print(f"home        {r['home']}  ({r['home_source']})")
    handle = f"@{r['handle']}" if r["handle"] else "not pinned yet (verify tells how)"
    print(f"account     {r['short']} = {r['account']}  {handle}")
    print(f"timezone    {r['timezone'] or '-'}")
    print(f"poster      {r['poster']}  ({r['poster_source']})")
    print(f"cli         {r['cli']}")
    for kind in NOTE_KINDS:
        print(f"{kind:<11} {p[kind]}  [{ok(kind)}]  tracked")
    print(f"sheet       {p['sheet']}  [{ok('sheet')}]  tracked, /x-viral")
    print(f"aboutme     {p['aboutme']}  [{ok('aboutme')}]  tracked, optional")
    print(f"env         {p['env']}  [{r['login'] or r['login_state']}]  untracked, never open it")
    print()
    print("Read, in this order, before writing anything:")
    for layer in r["layers"]:
        tag = layer["role"] + (f" ({r['tone_source']})" if layer["role"] == "tone" else "")
        for i, f in enumerate(layer["files"]):
            print(f"  {tag if i == 0 else '':<16} {f}")
        for c in layer["context"]:
            print(f"  {'':<16}   {c}  [{'ok' if os.path.exists(c) else 'MISSING'}]")
    print("Each layer refines the ones above it. Boundaries and rules add up: nothing later")
    print("loosens them, and a tone changes the register only. Anecdotes come only from an")
    print("aboutme file; never invent one.")
    who = f"{r['short']} (@{r['handle']})" if r["handle"] else r["short"]
    print(f"Write as {who} only. Never open {os.path.basename(p['env'])}: `account.py env` shows its key names.")


def cmd_path(args):
    if args.key == "home":
        print(resolve_home(args.home)[0])
        return
    r = resolve(args)
    p = r["paths"][args.key]
    if isinstance(p, list):
        for x in p:
            print(x)
        return
    if not p:
        raise Stop({"tone": "no tone for this run: pass --tone <name> or set $X_AGENT_TONE",
                    "shared": f"no {SHARED_FILE} in {r['home']}: run init to create it"}[args.key])
    print(p)


def render_template(name, values):
    with open(os.path.join(TEMPLATES, name), encoding="utf-8") as fh:
        text = fh.read()
    for k, v in values.items():
        if isinstance(v, list):
            v = "\n".join("  - " + x for x in v)
        text = text.replace("{{" + k + "}}", v)
    return text


def write_template(target, name, values):
    if os.path.exists(target):
        print(f"kept        {target}")
        return
    with open(target, "w", encoding="utf-8") as fh:
        fh.write(render_template(name, values))
    print(f"created     {target}")


def ensure_ignored(home):
    """Create .gitignore, or append the patterns an older one lacks: a kept file must not stay stale."""
    target = os.path.join(home, ".gitignore")
    want = render_template("gitignore", {})
    if not os.path.exists(target):
        write_template(target, "gitignore", {})
        return
    with open(target, encoding="utf-8") as fh:
        have = {line.strip() for line in fh}
    missing = [l for l in want.splitlines() if l.strip() and not l.startswith("#") and l.strip() not in have]
    if not missing:
        print(f"kept        {target}")
        return
    with open(target, "a", encoding="utf-8") as fh:
        fh.write("\n# added by account.py init\n" + "\n".join(missing) + "\n")
    print(f"updated     {target}  (+ {', '.join(missing)})")


def cmd_init(args):
    """Set up the home (no name), or the home and one account. Idempotent: existing files are kept."""
    name = (args.name or "").strip()
    if name and not NAME_RE.match(name):
        raise Stop(f"account name '{args.name}': use lowercase letters, digits, '-' or '_'")
    short = (args.short or name).strip()
    if name and not NAME_RE.match(short):
        raise Stop(f"short name '{short}': use lowercase letters, digits, '-' or '_'")

    cfg = read_config()
    if args.home:
        home = norm_path(args.home)
        current, src = resolve_home(None)
        if current != home and load_accounts(current) and not args.force:
            raise Stop(f"the home in use ({current}, from {src}) already holds accounts. Moving to {home} "
                       f"hides them. To move anyway, run: account.py init --home {home} --force. Or move the files first")
        if norm_path(cfg.get("home") or DEFAULT_HOME) != home:
            cfg["home"] = home
            write_config(cfg)
            print(f"config      home = {home}  ({config_path()})")
    else:
        home, _ = resolve_home(None)

    accounts = load_accounts(home)
    check_conflicts(accounts)
    others = [a for a in accounts if a["name"] != name]
    taken = id_map(others)
    for i in ({name, short} if name else set()):
        if i in taken:
            raise Stop(f"'{i}' is already used by account {', '.join(sorted(taken[i]))}. Pick another --short")

    os.makedirs(home, exist_ok=True)
    ensure_ignored(home)
    write_template(os.path.join(home, ".env.example"), "env.example", {})
    write_template(shared_path(home), "shared.md", {})
    if not name:
        return
    write_template(account_file(home, name, VOICE_SUFFIX), "voice.md",
                   {"name": name, "short": short,
                    "timezone": args.timezone or "", "poster": args.poster, "cli": args.cli,
                    "context": [link_path(c) for c in args.context or []]})
    write_template(account_file(home, name, ABOUT_SUFFIX), "aboutme.md", {"name": name})
    env = account_file(home, name, ENV_SUFFIX)
    if not os.path.exists(env):
        print(f"missing     {env}  (untracked, chmod 600, the login and the handle: copy .env.example)")


def login_shape(creds, path):
    """Which complete login the env file holds. Stop if it holds none, or any key but ENV_KEYS."""
    browser = sorted(k for k in creds if k in BROWSER_KEYS)
    if browser:
        raise Stop(f"{path} holds {', '.join(browser)}. Browser-profile logins are not supported: when "
                   "the profile has no valid x.com cookies, twitter-cli moves on to other profiles and "
                   f"browsers and can post as another account. Use {LOGINS}")
    extra = sorted(k for k in creds if k not in ENV_KEYS)
    if extra:
        raise Stop(f"{path} holds {', '.join(extra)}. It takes {', '.join(sorted(ENV_KEYS))}, nothing else")
    unfilled = sorted(k for k, v in creds.items() if PLACEHOLDER in v)
    if unfilled:
        raise Stop(f"{path}: {', '.join(unfilled)} still hold the {PLACEHOLDER} of .env.example. "
                   "Fill them in or remove them")
    for shape, keys in LOGIN_SHAPES.items():
        if all(creds.get(k) for k in keys):
            if shape == "cookie":
                cookie_pair(creds, path)
            return shape
    raise Stop(f"{path} holds no complete login, so twitter-cli would scan every browser and act as "
               f"whichever account it finds first. It needs {LOGINS}")


def read_env(account):
    """(path, the parsed <name>.env), or (path, None) when the file does not exist."""
    path = env_path(account)
    return path, (parse_kv(path) if os.path.exists(path) else None)


def env_state(path, creds):
    """(login shape or None, state) of a parsed env file, without raising, for display."""
    if creds is None:
        return None, "missing"
    try:
        return login_shape(creds, path), "ok"
    except Stop:
        return None, "INVALID, run account.py env"


def env_handle(creds):
    """The handle pinned in a parsed env file, without the @, or "" when none is pinned yet."""
    return (creds or {}).get(HANDLE_KEY, "").strip().lstrip("@")


def cookie_pair(creds, path):
    """auth_token and ct0 out of TWITTER_COOKIE, as the TWITTER_* pair twitter-cli reads."""
    jar = dict(p.strip().split("=", 1) for p in creds["TWITTER_COOKIE"].split(";") if "=" in p)
    pair = {}
    for key, var in (("auth_token", "TWITTER_AUTH_TOKEN"), ("ct0", "TWITTER_CT0")):
        if not jar.get(key):
            raise Stop(f"TWITTER_COOKIE in {path} has no {key}")
        if creds.get(var) and creds[var] != jar[key]:
            raise Stop(f"{var} and TWITTER_COOKIE disagree in {path}, keep one")
        pair[var] = jar[key]
    return pair


def credentials(account):
    """The account's <name>.env, validated, with TWITTER_COOKIE split into the pair twitter-cli reads."""
    path, creds = read_env(account)
    if creds is None:
        raise Stop(f"no {path}. Ask the user to create it, chmod 600, from .env.example. It needs {LOGINS}")
    warn_if_readable(path)
    login_shape(creds, path)
    creds.pop(HANDLE_KEY, None)
    if creds.get("TWITTER_COOKIE"):
        creds.update(cookie_pair(creds, path))
        header = creds.pop("TWITTER_COOKIE")
    else:
        header = f"auth_token={creds['TWITTER_AUTH_TOKEN']}; ct0={creds['TWITTER_CT0']}"
    return creds, header


# A browser's cookie store, under any of the names browser_cookie3 looks for.
COOKIE_STORE_RE = re.compile(r"^(cookies|cookies\.sqlite|cookies\.binarycookies)$", re.IGNORECASE)


def cli_home(account):
    """The account's own HOME for the cli: no browser in it, so a rejected login cannot fall back to one.

    Checked on every run, not only when created: the folder must stay private and
    hold no browser cookie store and no symlink (which could lead to one), or the
    fallback is back.
    """
    base = os.environ.get("XDG_STATE_HOME") or os.path.join(os.path.expanduser("~"), ".local", "state")
    path = os.path.join(base, "x-agent", account["name"])
    os.makedirs(path, mode=0o700, exist_ok=True)
    os.chmod(path, 0o700)
    for root, dirs, files in os.walk(path):
        links = [n for n in dirs + files if os.path.islink(os.path.join(root, n))]
        if links:
            raise Stop(f"{os.path.join(root, links[0])} is a symlink inside {path}, the cli's own HOME. "
                       "It could lead twitter-cli to a browser's cookies. Remove it")
        stores = [f for f in files if COOKIE_STORE_RE.match(f)]
        if stores:
            raise Stop(f"{os.path.join(root, stores[0])} is a browser cookie store inside {path}, the "
                       "cli's own HOME. twitter-cli would fall back to it and could post as another "
                       "account. Remove it")
    return path


def account_env(account):
    """The env the cli runs with: this account's TWITTER_* only, and HOME pointing at its own state folder."""
    creds, _ = credentials(account)
    env = {k: v for k, v in os.environ.items() if not k.startswith("TWITTER_")}
    env.update(creds)
    home = cli_home(account)
    # Every place twitter-cli and browser_cookie3 look for browser cookies starts there.
    for var in ("HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA"):
        env[var] = home
    return env


def effective_poster(account, login, login_state):
    poster = account["meta"].get("poster") or "auto"
    name = os.path.basename(env_path(account))
    if not login:
        return "none", f"{name} {login_state}: nothing can be published"
    if poster != "auto":
        return poster, "the voice file"
    if shutil.which(account_cli(account)):
        return "twitter-cli", "auto: cli on PATH"
    return "browser", "auto: cli not on PATH"


def cmd_exec(args):
    cmd = args.cmd[1:] if args.cmd[:1] == ["--"] else args.cmd
    if not cmd:
        raise Stop("exec needs a command: account.py exec --account <name> -- twitter whoami")
    account = current_account(args)
    env = account_env(account)
    sys.stdout.flush()
    try:
        os.execvpe(cmd[0], cmd, env)
    except OSError as e:
        raise Stop(f"cannot run {cmd[0]}: {e.strerror}")


def cmd_verify(args):
    """The login's whoami must equal the handle pinned in <name>.env.

    The first time, nothing is pinned: print who the login is and stop, so the
    user confirms it and pins it themselves. The handle is never taken from the
    login silently: then the check would compare the login with itself.
    """
    account = current_account(args)
    cli = account_cli(account)
    want = env_handle(read_env(account)[1])
    try:
        out = subprocess.run([cli, "whoami", "--json"], env=account_env(account),
                             capture_output=True, text=True, timeout=90)
    except OSError as e:
        raise Stop(f"cannot run {cli}: {e.strerror}")
    except subprocess.TimeoutExpired:
        raise Stop(f"{cli} whoami gave no answer in 90 s. Do not post. Check the network, then verify again")
    try:
        data = json.loads(out.stdout)
    except ValueError:
        raise Stop(f"{cli} whoami did not return JSON: " + (out.stderr or out.stdout).strip()[-300:])
    if not data.get("ok"):
        raise Stop(f"{cli} whoami failed: " + json.dumps(data.get("error"))[:300])
    try:
        got = data["data"]["user"]["screenName"]
    except (KeyError, TypeError):
        raise Stop(f"{cli} whoami answered ok without data.user.screenName. Do not post: "
                   + json.dumps(data)[:300])
    if not want:
        raise Stop(f"{env_path(account)} pins no handle yet. This login is @{got}. Do not post. If @{got} "
                   f"is {account['short']}, the user adds {HANDLE_KEY}=@{got} to that file, then verify again")
    if got.lower() != want.lower():
        print(f"MISMATCH: logged in as @{got}, account {account['short']} expects @{want}. Do not post.",
              file=sys.stderr)
        sys.exit(3)
    print(f"ok  @{got} = {account['short']} ({account['name']})")


def cmd_cookie(args):
    account = current_account(args)
    _, header = credentials(account)
    path = cookie_path(account)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(header + "\n")
    os.chmod(path, 0o600)
    print(path)


# ---------------------------------------------------------------- main

def main():
    on_home = argparse.ArgumentParser(add_help=False)
    on_home.add_argument("--home", help=f"workdir holding shared.md, <name>-voice.md, <name>.env, <tone>-tone.md, "
                                        f"default {DEFAULT_HOME} (overrides env and config)")
    on_account = argparse.ArgumentParser(add_help=False, parents=[on_home])
    on_account.add_argument("--account", help="the account's name (its file stem) or short name. "
                                              "Always needed: there is no default account")
    on_layers = argparse.ArgumentParser(add_help=False, parents=[on_account])
    on_layers.add_argument("--tone", help="a <tone>-tone.md in home (name or path), layered on the "
                                           "account's own voice for this run")

    ap = argparse.ArgumentParser(description="Resolve the X account, voice and file paths for the x-agent skills.")
    sub = ap.add_subparsers(dest="command", required=True)

    sub.add_parser("where", parents=[on_home], help="show the workdir and where it came from")
    sub.add_parser("list", parents=[on_home], help="list accounts and tones")

    p = sub.add_parser("paths", parents=[on_layers], help="show every resolved path")
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("path", parents=[on_layers], help="print one resolved path (`home` needs no account)")
    p.add_argument("key", choices=PATH_KEYS)

    sub.add_parser("env", parents=[on_account], help="show the env file's key names, values masked")

    p = sub.add_parser("init", parents=[on_home],
                       help="set up the home, and an account if a name is given (idempotent)")
    p.add_argument("name", nargs="?")
    p.add_argument("--short", help="short name a request can use (default: the name)")
    p.add_argument("--timezone", help="IANA zone, e.g. America/New_York")
    p.add_argument("--poster", default="auto", choices=POSTERS)
    p.add_argument("--cli", default="twitter", help="the binary that acts as this account")
    p.add_argument("--context", action="append", help="a file this account reads before writing: a strategy, a style guide "
                                                     "(repeatable; saved as an absolute path)")
    p.add_argument("--force", action="store_true", help="allow --home to move away from a home that holds accounts")

    p = sub.add_parser("exec", parents=[on_account], help="run a command with the account's env file loaded")
    p.add_argument("cmd", nargs=argparse.REMAINDER)

    sub.add_parser("verify", parents=[on_account], help=f"check the cli's whoami matches {HANDLE_KEY} in <name>.env")
    sub.add_parser("cookie", parents=[on_account],
                   help="write the raw cookie header to <name>.cookie.header, print its path")

    args = ap.parse_args()
    try:
        {"where": cmd_where, "list": cmd_list, "paths": cmd_paths, "env": cmd_env,
         "path": cmd_path, "init": cmd_init, "exec": cmd_exec, "verify": cmd_verify,
         "cookie": cmd_cookie}[args.command](args)
    except Stop as e:
        print(f"x-agent: {e}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
