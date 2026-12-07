"""Add the posters of the DATE programmes that are not papers of the proceedings (only this atlas has this tool).

dblp lists the papers of the DATE proceedings. The PhD Forum and some other poster sessions of the
programme are not in the proceedings, so tools/import_dblp.py leaves them out. This tool adds them,
as posters ("@poster" lines), at the end of data/programs/date<year>.txt, in a block of their own
that it writes again on every run. Run it AFTER tools/import_dblp.py (which writes the files anew).

Input: --programme DIR with date<year>.json (the same files as for tools/import_dblp.py), and the
small files in data/extra-programme/date<year>.json (posters known from elsewhere, same format).
Only sessions whose title says they are posters (POSTER_SESSION in tools/atlas_lib.py: poster,
interactive presentations, late breaking results, PhD forum) and that are not in the file yet are added.

A name gets the dblp id of a person already in the DATE programme files when exactly one person
there fits it (the same name, or for "G.A. Gillani" the same surname and initials); otherwise it is
kept as printed (a name of initials only is left out and listed in a comment).

Run:  python3 tools/add_programme_posters.py --programme prog
"""
import argparse
import collections
import json
import pathlib
import re

from atlas_lib import DATA, POSTER_SESSION, PROGRAMS, fold, name_parts, title_key
from build_atlas import given_compatible

START = "# --- posters of the programme that are not in the proceedings (tools/add_programme_posters.py) ---"
SKIP = re.compile(r"^(introduction|opening|closing|welcome|end of session|break|lunch|coffee|$)", re.I)
NOT_NAME = re.compile(r"\b(univ|university|universit|universite|universita|institute|institut|college|school|gmbh|inc|ltd|lab|labs|team|"
                      r"politecnico|eth|epfl|tu|uc|kit|telecom|t\u00e9l\u00e9com|paris|inria|cnrs|cea|imec|ibm|intel|fraunhofer|"
                      r"rwth|tum|kth|nus|ntu|corp|corporation|research|center|centre|department|dept|fair|booth|academy|sciences|candidate|phd)\b", re.I)


def clean(t):
    t = re.sub(r"\s+", " ", t).strip()
    if t.isupper():
        small = {"a", "an", "the", "of", "for", "and", "or", "in", "on", "with", "to", "by", "via", "at", "from"}
        words = t.lower().split()
        t = " ".join(w if (k and w in small) else w[:1].upper() + w[1:] for k, w in enumerate(words))
    return t


def known_people():
    """Everybody already in the programme files: folded name -> ids, surname -> ids, id -> spellings."""
    by_name, by_sur, spell = collections.defaultdict(set), collections.defaultdict(set), collections.defaultdict(set)
    for path in PROGRAMS.glob("date*.txt"):
        text = path.read_text(encoding="utf-8").split(START)[0]
        for m in re.finditer(r"([^;|{}\n]+?)\s*\{([^}]+ Dblp[a-z]+)\}", text):
            shown, pid = m.group(1).strip(), m.group(2).strip()
            main = pid.rsplit(" ", 1)[0]
            for n in (shown, main):
                by_name[fold(n)].add(pid)
                by_sur[name_parts(n)[1]].add(pid)
                spell[pid].add(n)
    return by_name, by_sur, spell


def resolve(name, by_name, by_sur, spell):
    """'Name {Main Dblp...}' when exactly one known person fits, the name itself, or None (initials only)."""
    name = re.sub(r"\b([A-Z])\.(?=[A-Z])", r"\1. ", name.strip())        # "G.A. Gillani" -> "G. A. Gillani"
    if name.isupper():
        name = " ".join(w[:1] + w[1:].lower() for w in name.split())     # "TOM GLINT" -> "Tom Glint"
    if len(name.split()) > 5 or re.search(r"[|,;/()\d@]", name):
        return None
    given, sur = name_parts(name)
    hit = by_name.get(fold(name), set())
    if len(hit) == 1:
        return f"{name} {{{next(iter(hit))}}}"
    short = bool(given) and len(given[0]) == 1
    if short:
        ini = "".join(g[0] for g in given)
        fit = {p for p in by_sur.get(sur, ()) if any(
            name_parts(n)[1] == sur and "".join(g[0] for g in name_parts(n)[0]).startswith(ini) for n in spell[p])}
        return f"{name} {{{fit.pop()}}}" if len(fit) == 1 else None
    if NOT_NAME.search(name) or len(name.split()) < 2:
        return None
    if not hit:
        # the same first name, a middle name or initial more or less: "Danila Gorodecky" = "Danila A. Gorodecky"
        fit = {p for p in by_sur.get(sur, ()) if any(
            name_parts(n)[1] == sur and given_compatible(given, name_parts(n)[0]) and name_parts(n)[0][:1] == given[:1]
            for n in spell[p])}
        if len(fit) == 1:
            return f"{name} {{{fit.pop()}}}"
    return name


def pid_of(person):
    """The id of a resolved name: the part in braces, or the folded name."""
    m = re.search(r"\{(.+)\}", person)
    return m.group(1) if m else fold(person).replace(" ", "")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--programme", required=True, help="folder with date<year>.json")
    args = ap.parse_args()
    by_name, by_sur, spell = known_people()
    total = 0
    for path in sorted(PROGRAMS.glob("date*.txt")):
        year = int(re.sub(r"\D", "", path.stem)[:4])
        progs = [pathlib.Path(args.programme) / f"date{year}.json", DATA / "extra-programme" / f"date{year}.json"]
        progs = [json.loads(p.read_text(encoding="utf-8")) for p in progs if p.exists()]
        text = path.read_text(encoding="utf-8").split("\n" + START)[0].rstrip("\n")
        have_titles = {title_key(re.sub(r"^@\w+ ", "", line).split("|")[0]) for line in text.splitlines()
                       if "|" in line and not line.startswith("#")}
        have_sessions = {fold(m.group(1)) for m in re.finditer(r"^@session (.*?) \|", text, re.M)}
        block, lost = [], set()
        for prog in progs:
            for s in prog["sessions"]:
                stitle = clean(f"{s.get('code', '')} {s['title']}".strip())
                if not POSTER_SESSION.search(s["title"]) or fold(stitle) in have_sessions:
                    continue
                lines = []
                for it in s["items"]:
                    t = clean(it["title"])
                    if SKIP.match(t) or title_key(t) in have_titles or not it["people"]:
                        continue
                    ppl = []
                    for _, n in it["people"]:
                        got = resolve(n, by_name, by_sur, spell)
                        if got is None:
                            lost.add(n)
                        elif not any(pid_of(got) == pid_of(x) for x in ppl):
                            ppl.append(got)
                    if ppl:
                        lines.append(f"@poster {t} | {'; '.join(ppl)}")
                        have_titles.add(title_key(t))
                if lines:
                    chairs = [c for c in (resolve(n, by_name, by_sur, spell) for r, n in s["people"] if r in ("chair", "organizer")) if c]
                    block += ["", f"@session {stitle} | {'; '.join(dict.fromkeys(chairs))}"] + lines
                    have_sessions.add(fold(stitle))
                    src = prog.get("source", "")
                    if src:
                        block.insert(len(block) - len(lines) - 1, f"# source: {src}")
        if not block:
            path.write_text(text + "\n", encoding="utf-8")
            continue
        head = [START]
        if lost:
            head.append("# GAP: names printed only with initials (or not a person's name), left out: " + ", ".join(sorted(lost)))
        n = sum(1 for x in block if x.startswith("@poster"))
        total += n
        path.write_text(text + "\n\n" + "\n".join(head + block) + "\n", encoding="utf-8")
        print(f"{path.name}: {n} posters")
    print(f"{total} posters added")


if __name__ == "__main__":
    main()
