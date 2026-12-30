"""Dastour, the part for what stands around a project: another way of working that is already there, a second repository with notes, a push
that updates a running server, and the private copy of the notebook on GitHub. Only `upload` reaches the network, through git and gh."""
from __future__ import annotations

import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import tarfile
import time
from pathlib import Path

D = None                                    # the module dastour, set by the caller
DEPLOY = re.compile(r"deploy|\bssh\b|rsync|\bscp\b|docker (compose|push)|wrangler|flyctl|kubectl|vercel|netlify|firebase|systemctl|pm2", re.I)
PULLS = re.compile(r"git (-C \S+ )?(pull|fetch|reset --hard origin|clone)\b", re.I)
SAYS = re.compile(r"(push|merg\w+|رفع|دمج|بوش).{0,90}(deploy|live|production|server|updates? itself|السيرفر|يتحد[ّ]?ث|بيتحدث)|"
                  r"(deploy\w*|السيرفر).{0,60}(push|merg\w+|\bmain\b|رفع|دمج)", re.I)
HOSTS = {"vercel.json", "netlify.toml", "render.yaml", "fly.toml", "railway.json", "railway.toml", "procfile", "app.yaml", "amplify.yml",
         "wrangler.toml", "wrangler.jsonc", "wrangler.json"}
RUNS = {".sh", ".ps1", ".bat", ".cmd", ".service", ".timer", ".yml", ".yaml", ".py", ".js", ".mjs", ".ts"}


def small_text(f: Path) -> str:
    try:
        return D.text_of(f) if f.stat().st_size < 1_000_000 else ""
    except OSError:
        return ""


def live(root: Path) -> tuple[list[str], list[str]]:
    """(why a push seems to update something that runs, the versions it happens on). Signs only: a machine elsewhere can pull without
    leaving a trace here."""
    why, names = [], set()
    for f in D.walk(root):
        rel = f.relative_to(root).as_posix()
        if f.name.lower() in HOSTS:
            why.append(f"{rel}: such a service usually publishes a push by itself")
        if f.suffix.lower() in RUNS and "dastour" not in f.name:
            text = small_text(f)
            flow = rel.startswith(".github/workflows/") or f.name == ".gitlab-ci.yml"
            hit = next((i for i, x in enumerate(text.splitlines(), 1) if (DEPLOY if flow else PULLS).search(x)), None)
            if flow and hit and re.search(r"\bpush\b|only:|CI_COMMIT_BRANCH", text):
                why.append(f"{rel}:{hit}: runs at a push and puts something out")
                inside = re.search(r"push:(.*?)(?=^\S|^  \w+:|\Z)", text, re.S | re.M)
                found = re.search(r"branches:\s*(\[[^\]]*\]|(?:\s*-\s*\S+)+)", inside[1]) if inside else None
                names.update(re.findall(r"[\w./*-]*\w[\w./*-]*", found[1]) if found else ["*"])
            elif hit and not flow and not re.search(r"(^|/)tests?/", rel):
                why.append(f"{rel}:{hit}: a machine fetches the project from git")
                names.update(x for x in re.findall(r"origin[ /]([\w./-]+)", text) if x not in {"HEAD", "--"})
        elif f.suffix.lower() in D.NOTE_EXT and f.suffix.lower() not in {".docx", ".odt", ".rtf"} and not D.SECRET_NAME.search(f.name):
            n = next((i for i, x in enumerate(small_text(f).splitlines(), 1) if SAYS.search(x)), None)
            if n:
                why.append(f"{rel}:{n}: speaks of it")
    return why, sorted(names)


def guards(root: Path) -> list[str]:
    """What else gives orders to agents here or refuses things, besides Dastour."""
    out = []

    def commands(x) -> list[str]:
        if isinstance(x, dict):
            return ([str(x["command"])] if isinstance(x.get("command"), str) else []) + [c for v in x.values() for c in commands(v)]
        return [c for v in x for c in commands(v)] if isinstance(x, list) else []
    places = [(root / x, x) for x in (".claude/settings.json", ".claude/settings.local.json", ".codex/hooks.json", ".agents/hooks.json",
                                      ".gemini/settings.json", ".cursor/hooks.json")]
    places += [(D.hook_file(k), f"{D.hook_file(k)} (holds in every project)") for k in D.PROGRAMS if D.hook_file(k).suffix == ".json"]
    for f, name in places:
        try:
            data = json.loads(small_text(f) or "{}") if f.exists() else {}
        except ValueError:
            out.append(f"{name}: cannot be read as JSON")
            continue
        hooks = data.get("hooks", data if f.name == "hooks.json" else {}) if isinstance(data, dict) else {}
        for event, body in hooks.items() if isinstance(hooks, dict) else []:
            for c in dict.fromkeys(x for x in commands(body) if "dastour.py" not in x):
                out.append(f"{name}, {event}: {c[:160]}")
    path = D.git(root, "config", "core.hooksPath")
    if not path[0] and path[1]:
        out.append(f"git runs the checks in {path[1]}")
    at = D.git(root, "rev-parse", "--git-common-dir")
    if not at[0]:
        folder = (root / at[1]).resolve() / "hooks"
        out += [f".git/hooks/{x.name}: runs at a commit or a push" for x in sorted(folder.glob("*")) if x.is_file() and x.suffix != ".sample"]
    out += [f"{x}: checks before a commit or a push" for x in (".husky", ".githooks", ".pre-commit-config.yaml", "lefthook.yml") if (root / x).exists()]
    out += [f"{x.relative_to(root).as_posix()}: a command or a helper of its own" for k in (".claude", ".agents", ".agent", ".codex") for y in
            ("skills", "commands", "agents", "rules", "workflows") for x in sorted((root / k / y).rglob("*.md"))[:20]]
    return out


def walls(root: Path) -> list[tuple[Path, str, Path]]:
    """(settings file, deny line, the folder it shuts): places outside the project that no chat opened in the project may read. They were put there
    to keep builders out of the reviewer's files, and they stop a reviewer who opens the chat here just the same."""
    out = []
    for f in (root / ".claude/settings.json", root / ".claude/settings.local.json"):
        try:
            data = json.loads(small_text(f) or "{}") if f.exists() else {}
            lines = data.get("permissions", {}).get("deny", [])
        except (ValueError, AttributeError):
            continue
        for line in lines if isinstance(lines, list) else []:
            said = re.sub(r"\(([A-Za-z]):/", r"(//\1/", str(line).replace("\\", "/"))        # also D:\folder
            m = re.fullmatch(r"(?:Read|Edit|Write)\((~/|//|\.\./)(.+?)(/\*{1,2}|/)?\)", said)
            if m and not re.search(r"[*?]", m[2]):
                drive = re.match(r"([A-Za-z])/(.*)", m[2]) if os.name == "nt" and m[1] == "//" else None
                base = {"~/": Path.home(), "../": root.parent, "//": Path(f"{drive[1]}:/") if drive else Path("/")}[m[1]]
                out.append((f, line, base / (drive[2] if drive else m[2])))
    return out


def wall_for(folder: Path) -> str:
    """The same folder in the way Claude writes it in a deny line."""
    try:
        return f"~/{folder.relative_to(Path.home()).as_posix()}/**"
    except ValueError:
        return "//" + re.sub(r"^/?([A-Za-z]):/", lambda m: m[1].lower() + "/", folder.as_posix()).lstrip("/") + "/**"


def open_wall(p) -> list[Path]:
    """After the owner's yes: the deny lines for folders outside the project leave its settings, and the guard takes over, which knows who the reviewer is."""
    found = walls(p.root)
    for f in dict.fromkeys(x[0] for x in found):
        kept = p.notebook / "archive" / "first-copy" / D.quiet(f.relative_to(p.root).as_posix())
        kept.parent.mkdir(parents=True, exist_ok=True)
        if not kept.exists():
            shutil.copy2(f, kept)
        data = json.loads(small_text(f))
        data["permissions"]["deny"] = [x for x in data["permissions"]["deny"] if x not in {y[1] for y in found if y[0] == f}]
        D.save(f, data)
    return sorted({x[2].resolve() for x in found})


def keep_out(p) -> list[str]:
    """The wall stayed. The project had a wall around the old reviewer's files: the new notebook gets the same one beside it, and the reviewer a door of its own."""
    done = []
    for f in dict.fromkeys(x[0] for x in walls(p.root)):
        data = json.loads(small_text(f))
        deny = data["permissions"]["deny"]
        verbs = [v for v in ("Read", "Edit", "Write") if any(str(x).startswith(v + "(") for _, x, _ in walls(p.root))]
        new = [x for x in (f"{v}({wall_for(p.zone)})" for v in verbs) if x not in deny]
        if new:
            data["permissions"]["deny"] = deny + new
            D.save(f, data)
            done.append(f.relative_to(p.root).as_posix())
    door = p.notebook / ".claude" / "settings.json"
    if done and not door.exists():
        D.save(door, {"permissions": {"additionalDirectories": [p.root.as_posix()]}})
    return done


def shut_out(p) -> bool:
    return any(folder.resolve() in (p.notebook.resolve(), *p.notebook.resolve().parents) for _, _, folder in walls(p.root))


# ---------------------------------------------------------------- one folder for all notebooks
def old_places() -> list[str]:
    """Projects whose notebook still stands among the owner's projects, as <project>-dastour."""
    reg = D.registry()
    return [k for k, x in reg.items() if x.get("lead", k) == k and Path(x["notebook"]).name.endswith("-dastour") and
            Path(x["notebook"]).parent == Path(x["path"]).parent and Path(x["notebook"]).parent.name != ".dastour"]


def listing(root: Path) -> dict[str, str]:
    out = {}
    for d, dirs, files in os.walk(D.far(root)):
        for f in files:
            x = Path(d) / f
            out[os.path.relpath(x, D.far(root))] = hashlib.sha256(D.far(x).read_bytes()).hexdigest()
        for f in dirs:
            out[os.path.relpath(Path(d) / f, D.far(root)) + os.sep] = "folder"
    return out


def journal(p) -> Path:
    return D.HOME / "moves" / f"{D.slug(p.lead)}.json"


def mend(p) -> None:
    """A move broke off in the short moment between two names: the old place holds again, as if nothing had been."""
    d = D.load(journal(p), {})
    if d and time.time() - journal(p).stat().st_mtime > 5 and p.notebook == Path(d["old"]) and Path(d["old"] + ".going").exists():
        os.rename(d["old"] + ".going", d["old"])


def finish(p, d: dict) -> list[str]:
    """The registry names the new place. What still speaks of the old one, and the old folder itself. May run again and again."""
    old, new, reg, out = Path(d["old"]), Path(d["new"]), D.registry(), []
    zone = D.Project(p.lead, reg[p.lead]).zone
    for name, entry in reg.items():
        if entry["notebook"] != str(new):
            continue
        root = Path(entry["path"])
        for f in (root / ".claude/settings.json", root / ".claude/settings.local.json"):
            same = {line for g, line, folder in walls(root) if g == f and os.path.normcase(os.path.normpath(folder)) == os.path.normcase(os.path.normpath(old))}
            if same:                        # in whatever spelling: with ~, over .., or with a drive
                data = json.loads(small_text(f))
                deny = [f"{x.split('(')[0]}({wall_for(zone)})" if x in same else x for x in data["permissions"]["deny"]]
                data["permissions"]["deny"] = list(dict.fromkeys(deny))
                D.save(f, data)
                out.append(f"In {name}, {f.relative_to(root).as_posix()}: the line that keeps chats out of the notebook names the new place now. Commit it by name.")
        still = [x for x in D.mentions(root, old.name) if not x.startswith(("history/", "docsAi/reports"))]
        if still:
            out.append(f"In {name} these files still name {old.name}; correct them: {', '.join(still[:12])}")
    notes = [x.relative_to(new).as_posix() for x in D.walk(new) if x.suffix == ".md" and "archive" not in x.relative_to(new).parts and old.name in D.text_of(x)]
    if notes:
        out.append(f"In the notebook these files still name the old place {old.name}; correct them: {', '.join(notes[:12])}")
    pen, pen_now = D.pen_file(p, "reviewer", old), D.pen_file(p, "reviewer", new)
    if pen.exists() and not pen_now.exists():
        os.replace(pen, pen_now)
    going = Path(d["old"] + ".going")
    if going.exists() and not D.remove_tree(going):
        return out + [f"The old folder could not be removed whole, a program still has a file of it open: {going}. It is not used any more; the next `start` tries again."]
    journal(p).unlink(missing_ok=True)
    return out


def move(p) -> list[str]:
    """The notebook goes from <project>-dastour into the one folder .dastour. Copied, compared file by file, and only then the old one goes."""
    d, reg = D.load(journal(p), {}), D.registry()
    if d and reg[p.lead]["notebook"] == d["new"]:
        return finish(p, d)
    if p.lead not in old_places():
        return []
    old, new = p.notebook, D.place_for(Path(reg[p.lead]["path"]))
    stays = f"NOT MOVED: the notebook stays at {old} for now and holds as before. "
    here, pen = Path.cwd().resolve(), D.load(D.pen_file(p, "reviewer"), {})
    if old.resolve() in (here, *here.parents):
        return [stays + "This chat stands in that very folder, so it cannot move now. The next reviewer chat that is opened in the project itself moves it. " +
                (D.go_to(p) if D.guard_today(None) else "")]
    before = pen.get("before") or {}
    if not pen.get("session") and before and time.time() - before["at"] < 900:
        return [stays + "Another reviewer chat was at work a few minutes ago, and no guard runs here that would stop it. The next `start` tries again."]
    if D.git(old, "status", "--porcelain")[1] or not D.head_of(old):
        return [stays + "Something in it is not committed."]
    coming = new.with_name(new.name + ".coming")
    if new.exists() and (not new.is_dir() or any(new.iterdir())):
        if d.get("new") != str(new):
            return [stays + f"{new} is there already and is not empty. Look what it is; do not delete it without the owner."]
        D.remove_tree(new)                  # our own copy from a try that broke off; the old place is still the one that holds
    D.save(journal(p), {"old": str(old), "new": str(new)})
    try:
        D.remove_tree(coming)
        first = listing(old)
        coming.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(D.far(old), D.far(coming), symlinks=True)
        if listing(coming) != first:
            raise OSError("the copy is not equal to the original")
        if new.exists():
            new.rmdir()
        os.rename(coming, new)
        if D.head_of(new) != D.head_of(old) or D.git(new, "status", "--porcelain")[1] or D.git(new, "fsck", "--no-dangling")[0]:
            raise OSError("git does not find the copy whole")
        if listing(old) != first:
            raise OSError("something was written into the old place meanwhile")
        os.utime(journal(p))
        os.rename(old, str(old) + ".going")             # Windows refuses this while any program has a file of it open
    except (OSError, shutil.Error) as x:
        D.remove_tree(coming)
        D.remove_tree(new)
        journal(p).unlink(missing_ok=True)
        return [stays + f"Reason: {getattr(x, 'strerror', None) or x}. Nothing is lost. If a program still has a file of it open, the owner closes it, and the next `start` tries again."]
    zone = D.Project(p.lead, {**reg[p.lead], "notebook": str(new)}).zone
    for entry in reg.values():
        if entry["notebook"] == str(old):
            entry["notebook"] = str(new)
            entry["former"] = sorted({*entry.get("former", []), str(old)})
            if entry.get("shut"):
                entry["shut"] = sorted({str(zone) if x == str(old) else x for x in entry["shut"]})
    D.save(D.HOME / "projects.json", reg)
    D.hide_from_git(new.parent)
    return [f"MOVED: the notebook lies in {new} now, {sum(v != 'folder' for v in first.values())} files compared one by one, history and the address on GitHub included. "
            "Say it to the owner in one line: their folder with the projects is clean, the reviewer's notes of all projects lie in the one folder .dastour there. Both words are written in the folder of the project."] + finish(
                p, {"old": str(old), "new": str(new)})


def present(root: Path) -> list[str]:
    """Is the open branch the present state, or does another one hold all of it and more?"""
    here, out = D.branch_of(root) or "HEAD", []
    for b in D.git(root, "for-each-ref", "--sort=-committerdate", "--format=%(refname:short)", "refs/heads", "refs/remotes")[1].splitlines():
        if b in (here, "origin") or b.endswith("/HEAD") or D.git(root, "rev-parse", b)[1] in [x[1] for x in out]:
            continue
        code, n = D.git(root, "rev-list", "--left-right", "--count", f"HEAD...{b}")
        mine, more = map(int, n.split()) if not code else (0, 0)
        if more:
            day = D.git(root, "log", "-1", "--format=%cd", "--date=short", b)[1]
            out.append((f"- {b}: {more} commits more than '{here}'" + (f", {mine} less" if mine else ", and all of it") + f", last on {day}", D.git(root, "rev-parse", b)[1], mine))
    rows = [x[0] for x in out[:12]]
    if any(not x[2] for x in out):
        rows.append(f"A branch that holds all of '{here}' and more is probably the present state, and what lies open here is old: its rules, plans and tasks too. Find out (the "
                    "newest notes, the owner) before you call anything here a rule. Changing the branch waits until nothing is uncommitted.")
    return rows


def safe_point(p) -> str:
    """The owner's uncommitted work may be newer than every copy elsewhere. It is copied aside, in the home folder of Dastour, before anything happens;
    the project is not touched and nothing of it is ever uploaded."""
    rows = D.git(p.root, "status", "--porcelain", "-uall", "-z")[1].split("\0") if (p.root / ".git").exists() else []
    names = [x[3:] for x in rows if len(x) > 3 and x[2] == " " and (p.root / x[3:]).is_file()]
    if not names:
        return ""
    to, left = D.HOME / "old" / f"{p.name}-uncommitted-{time.strftime('%Y-%m-%d_%H%M%S')}", []
    for x in names:
        if (p.root / x).stat().st_size > 50_000_000:
            left.append(x)
            continue
        D.far((to / x).parent).mkdir(parents=True, exist_ok=True)
        shutil.copy2(p.root / x, D.far(to / x))
    return (f"Uncommitted files of the owner: {len(names)}. Copied aside untouched to {to}" + (f"; too large, not copied: {', '.join(left)}" if left else "") +
            ". They may be newer than what is on GitHub: until they are committed as they are, alone, nothing is moved, pulled or switched. The one yes to the plan covers that commit.")


def elsewhere(root: Path, read: list[str] = ()) -> list[tuple[str, int]]:
    """(branch, how many notes stand there in a wording that neither the open version nor a branch in `read` has). A branch that the open one has
    grown out of is only an older state of it, and `git log` has that."""
    def blobs(at: str) -> dict[str, str]:
        out = {}
        for x in D.git(root, "ls-tree", "-r", "-z", at)[1].split("\0"):
            m = re.match(r"\d+ blob (\w+)\t(.+)", x, re.S)
            if m and (Path(m[2]).suffix.lower() in D.NOTE_EXT or Path(m[2]).name.lower() in D.AGENT_FILES) and not m[2].startswith("docsAi/"):
                out[m[1]] = m[2]
        return out
    if D.git(root, "rev-parse", "HEAD")[0]:
        return []
    have, out = set(blobs("HEAD")).union(*(blobs(b) for b in read)), []
    for b in D.git(root, "for-each-ref", "--sort=-committerdate", "--format=%(refname:short)", "refs/heads", "refs/remotes")[1].splitlines():
        if b.endswith("/HEAD") or b == "origin" or not D.git(root, "merge-base", "--is-ancestor", b, "HEAD")[0]:
            continue
        new = set(blobs(b)) - have
        if new:
            out.append((b, len(new)))
            have |= new
    return out


def branch_folder(root: Path, branch: str) -> Path | None:
    """The notes of a branch that is not open, laid out in a folder of Dastour. The project itself is not touched."""
    to = D.HOME / "branches" / hashlib.sha256(f"{root}@{branch}".encode()).hexdigest()[:12]
    D.remove_tree(to)
    r = subprocess.run(["git", "-C", str(root), "archive", "--format=tar", branch], capture_output=True)
    if r.returncode:
        return None
    with tarfile.open(fileobj=io.BytesIO(r.stdout)) as tar:
        for m in tar:
            f = to / m.name
            if m.isfile() and (f.suffix.lower() in D.NOTE_EXT or f.name.lower() in D.AGENT_FILES) and to in f.resolve().parents:
                D.far(f.parent).mkdir(parents=True, exist_ok=True)
                D.far(f).write_bytes(tar.extractfile(m).read())
                os.utime(D.far(f), (m.mtime, m.mtime))
    to.mkdir(parents=True, exist_ok=True)
    return to


def about(root: Path) -> list[str]:
    """For `survey`."""
    out, (why, names) = [], live(root)
    rows = present(root)
    if rows:
        out += [f"\n## Other branches with newer work. Open here: {D.branch_of(root) or 'none'}", *rows]
    if why:
        out += ["\n## LIVE: a push or a merge seems to update something that runs. " +
                ("Versions: " + ", ".join("every branch" if x == "*" else x for x in names) if names else "Find out on which branch"),
                *("- " + x for x in why[:20]), "Never push or merge there before the owner's yes to exactly that. Work on a branch of its own."]
    near = [x for x in sorted(root.parent.iterdir()) if x != root and re.search(r"review|مراجع|hand[ _-]?(over|off)|تسليم", x.name, re.I) and not x.name.endswith(("-dastour", ".going"))
            and (x.is_dir() or x.suffix.lower() in D.NOTE_EXT)] if root.parent != root else []
    if near:
        out += ["\n## Beside this folder, by the name perhaps notes of an earlier reviewer. Look whether they speak of this project; what does is a source", *("- " + x.as_posix() for x in near[:12])]
    found = guards(root)
    if found:
        out += [f"\n## Another way of working is here already: {len(found)}", *("- " + x for x in found[:40]),
                f"How two ways become one: {D.APP / 'rules' / 'takeover_other.md'}, read it whole."]
    for f, line, folder in walls(root):
        out += [f"\n## WALL: {f.name} says {line}. A chat opened in this folder may not read {folder}. It is right for builders. Do not go round it with another "
                "program. After `adopt` the owner opens it themselves with one command, which `adopt` prints; see takeover_other.md, part 4"]
    away = elsewhere(root)
    if away:
        out += ["\n## Notes that stand only on another branch", *(f"- {b}: {n} notes. Read them too: collect plan --also \"{root.as_posix()}@{b}\""
                                                                 for b, n in away[:20])]
    dirty = [x for x in D.git(root, "status", "--porcelain", "-uall")[1].splitlines() if x] if (root / ".git").exists() else []
    if dirty:
        out += [f"\n## Not committed: {len(dirty)}. The owner's own work, or a builder's: name it in the plan; the one yes to the plan covers committing it as it is",
                *("- " + x for x in dirty[:40]), *([f"- and {len(dirty) - 40} more"] if len(dirty) > 40 else [])]
    if D.git(root, "config", "user.email")[0]:
        out += ["\nGit does not know a name for commits here. Take the name of the last commits here, or that of their GitHub account with its noreply address, for this project only: "
                "git config user.name / user.email."]
    return out


# ---------------------------------------------------------------- an old repository of notes is given up
def only_here(root: Path) -> list[str]:
    """What would be lost if this folder went from the computer."""
    if not (root / ".git").exists():
        return ["it has no git, so this folder is the only copy"]
    out = []
    aside = [x for x in D.git(root, "status", "--porcelain", "--ignored")[1].splitlines() if not re.search(r"(^|/)(__pycache__|node_modules|\.\w+_cache|\.DS_Store|Thumbs\.db)/?$", x[3:].strip('"'))]
    if aside:
        out.append(f"{len(aside)} files are in no commit, also such that git was told to leave out: {', '.join(x[3:] for x in aside[:8])}")
    if D.git(root, "stash", "list")[1]:
        out.append("something is put aside in git (stash)")
    if D.git(root, "fetch", "-q", "--prune", "origin")[0]:        # what this folder believes about the internet may be old
        out.append("the copy on the internet does not answer")
    elif D.git(root, "log", "--branches", "--tags", "HEAD", "--not", "--remotes=origin", "--oneline")[1]:
        out.append("it has commits that are not on the internet")
    return out


BAN = re.compile(r"\b(never|not|don't|no one|nobody|only the reviewer|belongs to the reviewer|deny|denied|forbidden|off limits|keep out)\b|ممنوع|محظور|(?<!\w)(لا|ما)\s?ت(فتح|قر[أا]|لمس)|ملك المراجع|للمراجع (فقط|بس)", re.I)


def uses(root: Path, name: str) -> list[str]:
    """Where the project needs this folder. A line that only forbids opening it is no use of it: it may stand when the folder is gone."""
    out = []
    for x in D.mentions(root, name):
        rows = (root / x.rsplit(":", 1)[0]).read_text(encoding="utf-8", errors="replace").splitlines()
        hit = [i for i, line in enumerate(rows, 1) if re.search(rf"(?<!\w){re.escape(name)}(?!\w)", line) and not BAN.search(line)]
        if hit:
            out.append(f"{x.rsplit(':', 1)[0]}:{hit[0]}")
    return out


def keep_history(root: Path) -> Path | None:
    to = D.HOME / "old" / f"{root.name}-{time.strftime('%Y-%m-%d')}-{hashlib.sha256(str(root).encode()).hexdigest()[:4]}.bundle"
    to.parent.mkdir(parents=True, exist_ok=True)
    return None if D.git(root, "bundle", "create", str(to), "--all")[0] or D.git(root, "bundle", "verify", str(to))[0] else to


def go(s, root: Path) -> None:
    """Only the copy on this computer goes. What stands on the internet stays, so nobody has to show where each line went: that is asked when the
    repository itself is given up. It loses nothing, so the owner is not asked; whatever could be lost stops it here."""
    if not (root / ".git").is_dir():
        D.die(f"{root} is no repository of its own, so nothing shows that it stands elsewhere. It stays.")
    origin = D.git(root, "config", "remote.origin.url")[1]
    known = {Path(x.rsplit("@", 1)[0] if not Path(x).exists() else x).resolve() for x in s.plan.get("names", {})} - {s.p.root.resolve(), s.p.main.resolve()}
    places = {D.git(x, "config", "remote.origin.url")[1] for x in known if (x / ".git").exists()} | set(s.plan.get("origins", []))
    if (root not in known and origin not in places) or origin == D.git(s.p.root, "config", "remote.origin.url")[1]:      # a second copy of the project itself is the owner's
        D.die(f"{root} is not among the old places of the notes, and no second copy of one: it is not mine to take away.")
    own = [x for y in D.registry().values() for x in (y.get("path"), y.get("notebook")) if x]
    here = Path.cwd().resolve()
    if root in (here, *here.parents) or any(root == Path(x).resolve() or root in Path(x).resolve().parents for x in own):
        D.die(f"{root} stays: this chat, a project or a notebook stands in it.")
    if (root / ".git" / "worktrees").is_dir() and any((root / ".git" / "worktrees").iterdir()):
        D.die(f"{root} stays: other folders belong to it (git worktree list).")
    kept = keep_history(root)
    if not kept:
        D.die(f"{root} stays: a whole copy of its history could not be made.")
    lost = only_here(root)
    if lost:
        D.die(f"{root} stays: " + "; ".join(lost) + ".")
    if not D.remove_tree(root):
        D.die(f"{root} could not be removed whole, a program still has a file of it open. The owner closes it, then again.")
    s.plan["origins"] = sorted(places | {origin})
    s.save(f"{root.name} left this computer")
    print(f"Gone from this computer: {root}. All of it was on the internet and stands there as before: {origin}. A whole copy of its history also lies in {kept}.\n"
          "Tell the owner in one line. A line in the project that forbids opening it does no harm and may stay.\nEND")


def leave(s, folder: str, why: str | None, ranges, order_check, gone: bool = False) -> None:
    """May the old place of the notes go? Only when each piece has a new home or is named as dropped, and a whole copy of its history is kept."""
    root = Path(folder).expanduser().resolve()
    if gone:
        return go(s, root)
    mine = {label for x, label in s.plan.get("names", {}).items() if Path(x.rsplit("@", 1)[0] if not Path(x).exists() else x) == root}
    files = [x for x in s.plan["files"] if any(x["src"].startswith(f"_outside/{m}/") for m in mine)]
    if not files:
        D.die(f"{root} is not among the sources: collect plan --also \"{root.as_posix()}\"")
    bad, order = [], set(s.plan.get("order", []))
    for x in files:
        twin = re.match(r"equal to (F\d+)", x["why"]) if x["kind"] == "equal" else None
        if (twin[1] if twin else x["id"]) not in order:
            bad.append(f"{x['id']} {x['src']}: not given to `order files` yet, so nobody has shown where its lines went")
        if x.get("hidden") and not why:
            bad.append(f"{x['id']} {x['src']}: lines {ranges(x['hidden'])} look like a secret and are in no note that was copied. Tell the owner (file and line, never the "
                       "words), then again with --why \"told on <day>\"")
    if not bad and not order_check(s, say=False):
        bad.append("`order check` is not clean")
    if not s.plan.get("switched"):
        bad.append("the new text does not hold yet: `order switch`")
    read = {x["src"].split("/", 2)[2] for x in files}
    others = [f.relative_to(root).as_posix() for f in D.walk(root) if f.relative_to(root).as_posix() not in read]
    for b, n in elsewhere(root, [x.rsplit("@", 1)[1] for x in s.plan.get("also", []) if x.startswith(f"{root.as_posix()}@")]):
        bad.append(f"branch {b} holds {n} notes that were not read")
    named = [x for x in uses(s.p.root, root.name) if not x.startswith(("docsAi/reports", "history/")) and
             not (x.startswith(".claude/settings") and any(w[2].resolve() == root for w in walls(s.p.root)))]       # the wall stands as long as the folder
    if named:
        bad.append(f"the project still names '{root.name}' in {', '.join(named[:12])}. A line that keeps builders out of it must name the new notebook, the others go")
    dirty = D.git(root, "status", "--porcelain")[1]
    kept = "It has no git, so there is no history to keep."
    if (root / ".git").exists():
        if dirty:
            bad.append(f"{len(dirty.splitlines())} files there are not committed")
        bundle = keep_history(root)
        if not bundle:
            bad.append("a whole copy of its history could not be made")
        kept = f"Its whole history lies in one file on this computer: {bundle} (back with: git clone \"{bundle}\" <folder>)"
    print(f"# May {root} go?\nNotes: {len(files)}. {kept}")
    print(f"Files there that are no notes and were not carried over: {len(others)}" + "".join("\n- " + x for x in others[:40]) +
          (f"\n- and {len(others) - 40} more" if len(others) > 40 else ""))
    if bad:
        print(f"\nNOT YET. It stays as it is: {len(bad)} reasons\n- " + "\n- ".join(bad) + "\nEND")
        raise SystemExit(1)
    print("\nThe folder on this computer: " + (f"nothing of it is only there. `collect leave \"{root.as_posix()}\" --gone` takes it away, without a question."
          if not only_here(root) else "it stays, " + "; ".join(only_here(root)) + "."))
    print("\nEvery piece has a new home or is named as dropped. Next: a fresh chat must find the rules in the new place (step 5 of the large way). Then "
          "ask the owner for one yes: the old repository is set read-only on GitHub (gh repo archive), which can be taken back. Deleting it is "
          "the owner's own act, later; Dastour never does it and never asks for it. The file with the history stays on this computer and is "
          "never uploaded: whatever stood there, stands in it." + (" The deny line for the old folder stays as long as the folder does." if walls(s.p.root) else "") + "\nEND")


# ---------------------------------------------------------------- the private copy on GitHub
def gh(*args: str) -> tuple[int, str]:
    try:
        r = subprocess.run([shutil.which("gh") or "gh", *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
        return r.returncode, (r.stdout if r.returncode == 0 else r.stdout + r.stderr).strip()
    except OSError:
        return 127, "gh is not installed"


def secrets_in(where: Path, new_only: bool) -> tuple[list[str], int]:
    """Looks through every line that goes up for the first time: files, and the words of the commits, also of commits that change no file."""
    mark, at, name, n, hits, count = "\x01commit ", "", "the words of the commit", 0, [], 0
    text = D.git(where, "log", "--all", *(["--not", "--remotes=origin"] if new_only else []), "-m", "-p", "--text", "--unified=0", "--no-color",
                 f"--format={mark}%h%n%B")[1]
    for x in text.split("\n"):
        if x.startswith(mark):
            at, name, n, count = x[len(mark):], "the words of the commit", 0, count + 1
        elif x.startswith("+++ "):
            name, n = x[4:].strip().strip('"').removeprefix("b/"), 0
            if D.SECRET_NAME.search(Path(name).name):
                hits.append(f"{at} {name}: by its name")
        elif x.startswith("@@"):
            n = int((re.search(r"\+(\d+)", x) or [0, 1])[1]) - 1
        elif name == "the words of the commit" or x.startswith("+"):
            n += 1
            if D.SECRET_LINE.search(x):
                hits.append(f"{at} {name}:{n}")
    return list(dict.fromkeys(hits)), count


def upload(a) -> None:
    p = D.need_project()
    where, what = (p.root, "the project") if a.project else (p.notebook, "the notebook")
    if not a.project and not D.commit(where, "before the upload"):
        D.die("git does not take the notebook just now. Is another program at work in it?")
    branch = D.branch_of(where)
    if not branch or not D.head_of(where):
        D.die(f"{what} has no commit or no branch, so there is nothing to send up")
    if a.project and (branch in p.publish or "*" in p.publish) and p.live:
        D.die(f"a push of '{branch}' updates something that runs ({p.live[0]}). That is not an upload: it needs the owner's yes to exactly that, and a "
              "plain `git push` after it.")
    remote = "" if D.git(where, "config", "remote.origin.url")[0] else D.git(where, "config", "remote.origin.url")[1]
    hits, count = secrets_in(where, bool(remote))
    if hits and not a.checked:
        D.die(f"nothing was sent. {len(hits)} places look like a secret:\n- " + "\n- ".join(hits[:40]) + "\nLook at each without printing it. A real one: "
              "tell the owner, it must not go up, not even in an old commit. None is real: again with --checked.")
    if shutil.which("gh") is None:
        D.die(f"the program `gh` of GitHub is not on this computer, so {what} stays here only. It is free: after the owner's yes, on Windows `winget install "
              "-e --id GitHub.cli`, then `gh auth login --web`, where they press once in the browser. Or leave it: everything else works without it.")
    if gh("auth", "status")[0]:
        D.die("`gh` is not signed in. The owner does that once: `gh auth login --web` opens the browser, they press. Never ask for a password or a token.")
    if remote:
        m = re.search(r"github\.com[:/]+([\w.-]+/[\w.-]+?)(\.git)?/?$", remote)
        if not m:
            D.die(f"origin of {what} is not on GitHub: {remote}. Send it up with git, after a look whether strangers can read it.")
        full = m[1]
    else:
        plain = re.sub(r"[^A-Za-z0-9._-]+", "-", a.name or where.name).strip("-.")
        if not a.project and not a.name and plain and not plain.endswith("-dastour"):
            plain += "-dastour"             # on GitHub it stands beside the project, so there the name says what it is
        name = plain if re.search(r"[A-Za-z0-9]{2}", plain) else "project" + ("" if a.project else "-dastour")
        login = gh("api", "user", "--jq", ".login")[1]
        full = f"{login}/{name}"
        if gh("api", f"repos/{full}", "--jq", ".full_name")[0] == 0:
            D.die(f"{full} exists already. Is it this one, from another computer? Then `git remote add origin` with its address. Otherwise --name <another>.")
        if not a.yes:
            print(f"Ready: {count} commits, looked through for secrets: {len(hits)} places.\nDoes the guard run in this program? Then run the same command with --yes now: a box opens, and the box is the question. "
                  f"No guard: ask the owner one question: may I make a private repository on "
                  f"your GitHub, {full}, where only you can see {what}, and keep it up to date by myself after each finished work?\n"
                  "After the yes: the same command with --yes. Until then nothing was sent.\nEND")
            return
        code, out = gh("repo", "create", full, "--private")
        if code:
            D.die(f"GitHub did not make it: {out[-300:]}")
    if gh("api", f"repos/{full}", "--jq", ".private")[1] != "true":
        D.die(f"{full} is NOT private, or GitHub does not answer. Nothing was sent. Tell the owner.")
    if not remote:
        D.git(where, "remote", "add", "origin", f"https://github.com/{full}.git")
    code, out = D.git(where, "-c", "credential.helper=", "-c", "credential.helper=!gh auth git-credential", "push", "-u", "origin", branch)
    if code:
        D.die(f"the push was refused, nothing was forced: {out[-400:]}")
    there = D.git(where, "-c", "credential.helper=", "-c", "credential.helper=!gh auth git-credential", "ls-remote", "origin", f"refs/heads/{branch}")[1]
    if there.split()[:1] != [D.head_of(where)]:
        D.die("sent, but GitHub shows another state than this computer. Look before you say that it is up.")
    print(f"Up: {full}, private, branch {branch}, the same commit as here ({D.head_of(where)[:9]}). {count} commits were looked through for secrets first.\nEND")
