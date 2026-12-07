"""Write the DATE programme files from dblp and from the DATE programmes (only this atlas has this tool).

DATE has hundreds of papers a year, so the papers are not copied by hand.

1. The papers and their authors come from dblp (https://dblp.org/db/conf/date/), which lists
   every paper of the proceedings and gives every author a *dblp person id* ("pid"). Two people
   with the same name have different pids (dblp prints them "Gang Li 0015", "Gang Li 0001"),
   so the pid tells people apart better than the name.
2. The sessions, the session chairs, the keynotes and the panels come from the programmes on
   the DATE web sites (2012-2026) and from the tables of contents of the DATE proceedings
   archive (1998-2011), https://past.date-conference.com/proceedings-archive/.

Input 1: a text file with one line per dblp record, fields separated by a TAB:
    year, dblp key, dblp type, title, authors, pages, doi
where authors are "Name#pid" joined by ";". It is made from the dblp XML dump (https://dblp.org/xml/,
free under CC0): the records with keys "conf/date/<year>" (and "conf/date/2006p", the Designers'
Forum of DATE 2006), with the person ids taken from the dblp person records ("homepages/<pid>").

Input 2 (optional): --programme DIR with one file date<year>.json per year:
    {"year": 2010, "source": "<url>", "sessions": [
        {"code": "2.3", "title": "...", "people": [["chair", "Name"], ...],
         "items": [{"title": "...", "people": [["author" | "speaker" | "moderator" ..., "Name"], ...]}]}]}
Input 3 (optional): --names FILE, all dblp person names "Name<TAB>pid" (from the dblp person
records), to find the dblp id of a chair or speaker who has no paper at DATE.
Input 4: data/additions.tsv, papers of the proceedings that dblp does not list (found by comparing
every year with Crossref): year, kind, title, names (";"), pages, doi, note; a name gets a dblp id as a chair does.

Run:  python3 tools/import_dblp.py dblp-date.tsv --programme prog --names person-names.tsv.gz 1998 ... 2026
It writes data/programs/date<year>.txt for the years named, and the dblp ids of all people
at the end of data/people.yaml (after the line "# dblp ids, written by tools/import_dblp.py").

How a person is written in a programme file: "Gang Li {Gang Li Dblpgcxccffyfb}".
The page shows the name as printed, without the dblp number ("Gang Li").
The part in braces is the person's id: the name plus the dblp pid written in letters
(digits 0-9 -> a-j, "/" -> x, "-" -> y). So every dblp person is exactly one circle:
two people with one name are never joined, and one person is never split.

A chair or speaker is linked to a dblp id only when exactly one dblp person fits the printed
name (first among the authors of the same year, then among all DATE authors, then in all of dblp;
a name printed with initials, "J. Henkel", only among DATE authors). Otherwise the name is kept
as printed, or, when it is only initials, left out and listed in a comment of the file.
"""
import argparse
import collections
import difflib
import gzip
import html
import json
import pathlib
import re
import string

from atlas_lib import DATA, PROGRAMS, fold, name_key, name_parts, title_key

MARK = "# dblp ids, written by tools/import_dblp.py (do not edit by hand below this line)"
SUFFIX = re.compile(r"\s+\d{4}$")          # dblp homonym number: "Gang Li 0015"
SKIP = re.compile(r"^(introduction$|greetings|introduction (and|of the session)|q ?& ?a\b|open discussion|wrap.?up|welcome|presentation of (distinguished )?awards?|award|opening|closing|end of session|"
                  r"coffee|lunch|break|reception|party|tba|to be announced|tbd)", re.I)


def code(pid):
    out = []
    for c in pid.lower():
        if c.isdigit():
            out.append("abcdefghij"[int(c)])
        elif c.isalpha():
            out.append(c)
        elif c == "/":
            out.append("x")
        else:
            out.append("y")
    return "Dblp" + "".join(out)


def clean_title(t):
    t = html.unescape(t).strip().replace("|", "/")
    t = re.sub(r"\s+", " ", t)
    if t.endswith(".") and not t.endswith(".."):
        t = t[:-1]
    if sum(c.isupper() for c in t) > 0.7 * sum(c.isalpha() for c in t) > 10:     # SHOUTED TITLE
        t = unshout(t)
    if t[:1] in "@#":
        t = "​" + t     # a title may not start like a command or a comment
    return t


PREFIX = re.compile(r"^(keynote|panel|invited talk|embedded tutorial|special session|interactive presentation|hot topic)\s*[:\-]\s*", re.I)


SMALL = {"a", "an", "the", "of", "and", "or", "for", "to", "in", "on", "at", "by", "with", "from", "as", "vs", "via"}


def unshout(t):
    """'IT'S TIME FOR AI AND REAL-TIME 3D' -> 'It's Time for AI and Real-Time 3D' (words of one or two
    letters that are not small English words, and words with digits, stay in capitals: mostly acronyms)."""
    out = []
    for i, w in enumerate(t.split(" ")):
        parts = []
        for p in w.split("-"):
            core = re.sub(r"[^A-Za-z0-9]", "", p.split("’")[0].split("'")[0])
            low = core.lower()
            if core and (re.search(r"\d", core) or (len(core) <= 2 and low not in SMALL)):
                parts.append(p)
            elif low in SMALL and i > 0:
                parts.append(p.lower())
            else:
                parts.append(p[:1] + p[1:].lower())
        out.append("-".join(parts))
    return " ".join(out)


def match_key(title):
    return title_key(PREFIX.sub("", title))


def clean_text(t):
    return re.sub(r"\s+", " ", t.replace("|", "/").replace(";", ",")).strip()


def initials(given):
    return [g[0] for g in given if g]


class People:
    """Finds the dblp id of a printed name."""

    def __init__(self, lines, names_file):
        self.spell = collections.defaultdict(collections.Counter)
        self.year_pids = collections.defaultdict(set)
        for line in lines:
            f = line.split("\t")
            for a in html.unescape(f[4]).split(";"):
                if a:
                    name, _, pid = a.rpartition("#")
                    self.spell[pid][SUFFIX.sub("", name).strip()] += 1
                    self.year_pids[int(f[0])].add(pid)
        self.main = {pid: sorted(c.items(), key=lambda x: (-x[1], x[0]))[0][0] for pid, c in self.spell.items()}
        self.full = collections.defaultdict(set)       # folded name -> pids (DATE authors)
        self.short = collections.defaultdict(set)      # surname -> pids (DATE authors)
        for pid, c in self.spell.items():
            for n in c:
                self.full[fold(n)].add(pid)
                self.short[name_parts(n)[1]].add(pid)
        self.names_file = names_file
        self.world = {}                                 # folded name -> pids (all of dblp), filled on demand
        self.world_main = {}

    def load_world(self, wanted):
        if not self.names_file or not wanted:
            return
        opener = gzip.open if str(self.names_file).endswith(".gz") else open
        hits = collections.defaultdict(set)
        with opener(self.names_file, "rt", encoding="utf-8") as fh:
            for line in fh:
                name, _, pid = line.rstrip("\n").partition("\t")
                plain = SUFFIX.sub("", name).strip()
                k = fold(plain)
                if k in wanted:
                    hits[k].add(pid)
                    self.world_main.setdefault(pid, plain)
        self.world.update(hits)

    def is_short(self, name):
        given, _ = name_parts(name)
        return bool(given) and any(len(g) == 1 for g in given[:1])

    def resolve(self, name, year, near=()):
        """(name as shown, dblp pid or None), or None when the name cannot be kept."""
        name = re.sub(r"^[A-Za-z -]+:\s*", "", name)                # "Panelists: H. Hanselmann"
        name = re.sub(r"\b([A-Z])\.(?=[A-Z][a-z])", r"\1. ", name)    # "D.Borrione"
        w = name.split()
        if len(w) > 2 and w[0] == w[1]:                                # "Anton Anton Klotz"
            name = " ".join(w[1:])
        pid = self.find(name, year, near)
        if pid:
            return name, pid
        words = name.split()
        if len(words) == 2 and not self.is_short(name):         # printed surname first: "Tahoori Mehdi"
            rev = f"{words[1]} {words[0]}"
            pid = self.find(rev, year, near)
            if pid:
                return rev, pid
        if self.is_short(name) or not plausible(name):
            return None
        return name, None

    def find(self, name, year, near=()):
        """dblp pid for a printed name, or None."""
        k = fold(name)
        if self.is_short(name):
            given, sur = name_parts(name)
            ini = initials(given)

            def fits(pid):
                for n in self.spell[pid]:
                    g, s = name_parts(n)
                    if s == sur and initials(g)[:len(ini)] == ini:
                        return True
                return False
            for pool in (set(near), self.year_pids[year], set(self.short.get(sur, ()))):
                hit = {p for p in pool if p in self.spell and fits(p)}
                if len(hit) == 1:
                    return hit.pop()
                if len(hit) > 1:
                    return None
            return None
        for pool in (set(near), self.year_pids[year]):
            hit = {p for p in pool if k in {fold(n) for n in self.spell.get(p, ())}}
            if len(hit) == 1:
                return hit.pop()
        hit = self.full.get(k, set())
        if len(hit) == 1:
            return next(iter(hit))
        if hit:
            return None
        hit = self.world.get(k, set())
        if len(hit) == 1:
            return next(iter(hit))
        return None

    def id_name(self, pid):
        return self.main.get(pid) or self.world_main.get(pid)


NOT_NAME = {"the", "minister", "university", "univ", "berlin", "netherlands", "lyon", "irvine", "berkeley", "chapel",
            "hill", "llc", "inc", "ltd", "gmbh", "france", "germany", "italy", "spain", "college", "institute", "team",
            "panel", "session", "keynote", "driving", "automated", "highly", "award", "committee", "forum", "booth",
            "education", "higher", "research", "center", "centre", "systems", "design", "charite", "tinytapeout",
            "lab", "labs", "technologies", "technology", "company", "group", "chair", "president", "director",
            "materials", "photonics", "ggmbh", "state", "santa", "barbara", "catalyst", "nano", "fair", "panelists",
            "academia", "careers", "mark"}


def plausible(name):
    """A printed name that has no dblp id is kept only when it looks like a person's name."""
    words = [re.sub(r"[^\w]", "", w) for w in name.split()]
    if any(len(w) >= 2 and w.isupper() for w in words):
        return False
    return not (set(fold(name).split()) & NOT_NAME)


def kind_of(session_title, item_title, roles):
    s, t = session_title.lower(), item_title.lower()
    if "keynote" in t or ("keynote" in s and "panel" not in t):
        return "keynote"
    if "panel" in t or {"panelist", "moderator"} & set(roles) or re.search(r"\bpanel\b", s):
        return "panel"
    if re.search(r"special|hot topic|embedded tutorial|focus session|invited|special day|executive", s):
        return "invited"
    return ""


def person(shown, pid, people):
    if pid:
        return f"{shown} {{{people.id_name(pid)} {code(pid)}}}"
    return shown


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tsv")
    ap.add_argument("years", nargs="+", type=int)
    ap.add_argument("--programme", help="folder with date<year>.json (sessions, chairs, keynotes)")
    ap.add_argument("--names", help="all dblp person names, 'Name<TAB>pid' (.tsv or .tsv.gz)")
    args = ap.parse_args()
    years = set(args.years)
    lines = pathlib.Path(args.tsv).read_text(encoding="utf-8").splitlines()
    people = People(lines, args.names)
    pid_of = {}                                   # person id in the atlas -> dblp pid
    rows = collections.defaultdict(list)
    for line in lines:
        f = line.split("\t")
        if len(f) != 7:
            raise SystemExit(f"bad line: {line[:80]}")
        year, key, typ, title, authors, pages, doi = f
        year = int(year)
        if year not in years or typ == "Editorship":
            continue
        authors_out = []
        for a in html.unescape(authors).split(";"):
            if not a:
                continue
            name, _, pid = a.rpartition("#")
            authors_out.append((SUFFIX.sub("", name).strip(), pid))
        if not authors_out:      # no authors: front matter or an entry of the programme only
            continue
        art = int(re.sub(r"\D", "", doi.rsplit(".", 1)[-1]) or 0) if doi else 0
        rows[year].append({"art": art, "key": key, "title": clean_title(title), "people": authors_out})

    # items of the proceedings that dblp does not list: data/additions.tsv (found by a Crossref check).
    # A name gets a dblp id only as for a chair or speaker (exactly one DATE person fits it).
    added = collections.defaultdict(list)
    add_path = DATA / "additions.tsv"
    for line in (add_path.read_text(encoding="utf-8").splitlines() if add_path.exists() else []):
        if not line.strip() or line.startswith("#"):
            continue
        year, kind, title, names, pages, doi, note = line.split("\t")
        year = int(year)
        if year not in years:
            continue
        ppl = []
        for n in names.split(";"):
            got = people.resolve(n.strip(), year)
            if got:
                ppl.append((got[0], got[1] or ""))
        art = int(re.sub(r"\D", "", doi.rsplit(".", 1)[-1]) or 0) if doi else 0
        rows[year].append({"art": art, "key": doi, "title": clean_title(title), "people": ppl,
                           "kind": "" if kind == "paper" else kind})
        added[year].append(f"# added (not in dblp): {clean_title(title)} ({note})")

    progs = {}
    if args.programme:
        for y in sorted(years):
            p = pathlib.Path(args.programme) / f"date{y}.json"
            if p.exists():
                progs[y] = json.loads(p.read_text(encoding="utf-8"))
        # names of chairs and speakers that are not DATE authors: look them up in all of dblp
        wanted = set()
        for y, prog in progs.items():
            for s in prog["sessions"]:
                for _, n in s["people"] + [x for it in s["items"] for x in it["people"]]:
                    if not people.is_short(n) and len(people.full.get(fold(n), ())) != 1:
                        wanted.add(fold(n))
                        w = n.split()
                        if len(w) == 2:
                            wanted.add(fold(f"{w[1]} {w[0]}"))
        people.load_world(wanted)

    def fmt(shown, pid):
        s = person(shown, pid, people)
        if pid:
            pid_of[name_key(f"{people.id_name(pid)} {code(pid)}")] = pid
        return s

    for year in sorted(rows):
        papers = sorted(rows[year], key=lambda r: (r["art"], r["key"]))
        seen, dup = {}, []
        for r in papers:
            tk = match_key(r["title"])
            if tk in seen:     # dblp lists a few papers twice (two records, one paper)
                dup.append(r["title"])
                r["dup"] = True
                continue
            seen[tk] = r
        head = [f"# DATE {year}",
                f"# source: https://dblp.org/db/conf/date/date{year}.html (papers; dblp XML dump https://dblp.org/xml/, release of 2026-12-03)"]
        head += [f"# dblp lists this paper twice, kept once: {t}" for t in dup]
        head += added[year]

        def paper_line(r, kind=""):
            ppl = "; ".join(fmt(n, pid) for n, pid in r["people"])
            title = r["title"]
            kind = kind or r.get("kind", "")
            if not kind and re.match(r"^(panel|keynote)\b", title, re.I):
                kind = title.split()[0].lower().rstrip(":")
            return (f"@{kind} " if kind else "") + f"{title} | {ppl}"

        prog = progs.get(year)
        if not prog:
            head += ["# All papers of the proceedings as dblp lists them, in the order of their IEEE article numbers.",
                     "# GAP: no sessions, session chairs, keynotes or panels yet (dblp lists the papers only)."]
            body = [paper_line(r) for r in papers if not r.get("dup")]
            (PROGRAMS / f"date{year}.txt").write_text("\n".join(head + body) + "\n", encoding="utf-8")
            print(f"date{year}.txt: {len(body)} papers, no programme")
            continue

        keys = list(seen)
        used = set()

        def match(title):
            tk = match_key(title)
            if len(tk) < 12:
                return None
            if tk in seen and tk not in used:
                return tk
            for k in keys:
                if k not in used and min(len(k), len(tk)) >= 25 and (k.startswith(tk) or tk.startswith(k)):
                    return k
            got = difflib.get_close_matches(tk, [k for k in keys if k not in used], n=1, cutoff=0.88)
            return got[0] if got else None

        out_sessions, skipped, lost = [], 0, set()
        titles, prev = collections.Counter(s["title"] for s in prog["sessions"] if not s["code"]), ""
        for s in prog["sessions"]:
            stitle = clean_title(f"{s['code']} {s['title']}".strip())
            if s["code"]:
                prev = s["code"]
            elif titles[s["title"]] > 1:
                stitle = f"{stitle} (after {prev})" if prev else stitle
            items = []
            for it in s["items"]:
                if SKIP.match(it["title"].strip()):
                    continue
                k = match(it["title"])
                roles = [r for r, _ in it["people"]]
                if k:
                    used.add(k)
                    kind = kind_of(s["title"], it["title"], roles)
                    items.append(paper_line(seen[k], kind if kind in ("keynote", "panel") else ""))
                    continue
                kind = kind_of(s["title"], it["title"], roles)
                if not kind or not it["people"]:
                    skipped += 1
                    continue
                near = [pid for k2 in used for _, pid in seen[k2]["people"]]
                ppl = []
                for role, n in it["people"]:
                    if role == "author" and any(r == "speaker" for r in roles):
                        continue      # the speaker is listed; the co-authors are not on stage
                    got = people.resolve(n, year, near)
                    if not got:
                        lost.add(n)
                        continue
                    tag = f" [{role}]" if role in ("moderator", "organizer") else ""
                    ppl.append(fmt(*got) + tag)
                if ppl:
                    items.append(f"@{kind} {clean_title(it['title'])} | {'; '.join(dict.fromkeys(ppl))}")
            if not items:
                # a keynote or panel given only by its session heading
                kind = kind_of(s["title"], s["title"], [r for r, _ in s["people"]])
                on_stage = [(r, n) for r, n in s["people"] if r in ("speaker", "panelist", "moderator")]
                if kind in ("keynote", "panel") and on_stage:
                    ppl = []
                    for role, n in on_stage:
                        got = people.resolve(n, year)
                        if got:
                            ppl.append(fmt(*got) + (" [moderator]" if role == "moderator" else ""))
                        else:
                            lost.add(n)
                    if ppl:
                        items.append(f"@{kind} {clean_title(s['title'])} | {'; '.join(dict.fromkeys(ppl))}")
            if not items:
                continue
            if any(o[0] == f"@session {stitle} |" or o[0].startswith(f"@session {stitle} | ") for o in out_sessions):
                stitle += f" ({len(out_sessions) + 1})"
            chairs = []
            for role, n in s["people"]:
                if role not in ("chair", "organizer", "moderator"):
                    continue
                got = people.resolve(n, year)
                if not got:
                    lost.add(n)
                    continue
                chairs.append(fmt(*got) + ("" if role == "chair" else f" [{role}]"))
            out_sessions.append([f"@session {stitle} | {'; '.join(dict.fromkeys(chairs))}"] + items)

        rest = [r for r in papers if not r.get("dup") and match_key(r["title"]) not in used]
        head += [f"# source: {prog['source']} (sessions, chairs, keynotes, panels; fetched 2026-12-04)",
                 "# Papers are placed in the sessions of the programme; a paper of the proceedings that the",
                 "# programme does not name comes first, before the sessions.",
                 "# Talks of the programme that are not in the proceedings are kept only when they are keynotes,",
                 "# panels or talks of special sessions (left out: %d other entries, e.g. posters, booths, workshops)." % skipped]
        if lost:
            head.append("# GAP: names printed only with initials (or not as a person's name) and not found in dblp,"
                        " left out: " + ", ".join(sorted(lost)))
        body = [paper_line(r) for r in rest]
        if rest:
            body = ["# papers of the proceedings not found in the programme"] + body
        for sess in out_sessions:
            body += [""] + sess
        (PROGRAMS / f"date{year}.txt").write_text("\n".join(head + body) + "\n", encoding="utf-8")
        n_in = sum(1 for r in papers if not r.get("dup")) - len(rest)
        print(f"date{year}.txt: {len(out_sessions)} sessions, {n_in} papers in sessions, {len(rest)} outside, "
              f"{skipped} programme entries left out, {len(lost)} initials-only names left out")

    # dblp ids of every person in every programme file (old years too)
    path = DATA / "people.yaml"
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    head = text.split(MARK)[0].rstrip() + "\n\n"
    old = {}
    for m in re.finditer(r"- \{id: (name:[a-z0-9-]+), dblp: \"([^\"]+)\"\}", text.split(MARK)[1] if MARK in text else ""):
        old[m.group(1)] = m.group(2)
    old.update(pid_of)
    used_ids = set()
    for p in PROGRAMS.glob("date*.txt"):
        for m in re.finditer(r"\{([^}]+)\}", p.read_text(encoding="utf-8")):
            used_ids.add(name_key(m.group(1)))
    body = [f"  - {{id: {k}, dblp: \"{old[k]}\"}}" for k in sorted(used_ids) if k in old]
    if "info:" not in head:
        head += "info:\n"
    path.write_text(head + MARK + "\n" + "\n".join(body) + "\n", encoding="utf-8")
    print(f"people.yaml: {len(body)} dblp ids")


if __name__ == "__main__":
    main()
