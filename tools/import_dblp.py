"""Write the DATE programme files from a dblp table of contents (only this atlas has this tool).

DATE has hundreds of papers a year, so the papers are not copied by hand: they come from dblp
(https://dblp.org/db/conf/date/), which lists every paper of the proceedings with its authors,
and gives every author a *dblp person id* ("pid"). Two people with the same name have different
pids (dblp prints them "Gang Li 0015", "Gang Li 0001"), so the pid tells people apart better than
the name.

Input: a text file with one line per dblp record, fields separated by a TAB:
    year, dblp key, dblp type, title, authors, pages, doi
where authors are "Name#pid" joined by ";". It is made from the dblp XML dump (https://dblp.org/xml/,
free under CC0): the records with keys "conf/date/<year>" (and "conf/date/2006p", the Designers'
Forum of DATE 2006), with the person ids taken from the dblp person records ("homepages/<pid>").

Run:  python3 tools/import_dblp.py dblp-date.tsv 2024 2025 2026
It writes data/programs/date<year>.txt for the years named, and the dblp ids of all people
at the end of data/people.yaml (after the line "# dblp ids, written by tools/import_dblp.py").

How a person is written in a programme file: "Gang Li {Gang Li Dblpgcxccffyfb}".
The page shows the name as dblp prints it, without the number ("Gang Li").
The part in braces is the person's id: the name plus the dblp pid written in letters
(digits 0-9 -> a-j, "/" -> x, "-" -> y). So every dblp person is exactly one circle:
two people with one name are never joined, and one person is never split.
"""
import collections
import html
import pathlib
import re
import sys

from atlas_lib import DATA, PROGRAMS, name_key, title_key

MARK = "# dblp ids, written by tools/import_dblp.py (do not edit by hand below this line)"
SUFFIX = re.compile(r"\s+\d{4}$")          # dblp homonym number: "Gang Li 0015"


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
    if t[:1] in "@#":
        t = "​" + t     # a title may not start like a command or a comment
    return t


def main():
    src = pathlib.Path(sys.argv[1])
    years = {int(y) for y in sys.argv[2:]}
    rows = collections.defaultdict(list)
    pid_of = {}                                   # person id in the atlas -> dblp pid
    lines = src.read_text(encoding="utf-8").splitlines()
    # one id per dblp person, even when papers print the name in two ways:
    # the id is made from the spelling used most often
    spellings = collections.defaultdict(collections.Counter)
    for line in lines:
        for a in html.unescape(line.split("\t")[4]).split(";"):
            if a:
                name, _, pid = a.rpartition("#")
                spellings[pid][SUFFIX.sub("", name).strip()] += 1
    main_name = {pid: sorted(c.items(), key=lambda x: (-x[1], x[0]))[0][0] for pid, c in spellings.items()}
    for line in lines:
        f = line.split("\t")
        if len(f) != 7:
            raise SystemExit(f"bad line: {line[:80]}")
        year, key, typ, title, authors, pages, doi = f
        year = int(year)
        if year not in years or typ == "Editorship":
            continue
        people = []
        for a in html.unescape(authors).split(";"):
            if not a:
                continue
            name, _, pid = a.rpartition("#")
            shown = SUFFIX.sub("", name).strip()
            full = f"{main_name[pid]} {code(pid)}"
            people.append(f"{shown} {{{full}}}")
            pid_of[name_key(full)] = pid
        if not people:      # no authors: front matter or an entry of the programme only
            continue
        art = int(re.sub(r"\D", "", doi.rsplit(".", 1)[-1]) or 0) if doi else 0
        rows[year].append((art, key, clean_title(title), people, doi))
    for year in sorted(rows):
        lines = [f"# DATE {year}",
                 f"# source: https://dblp.org/db/conf/date/date{year}.html (dblp XML dump https://dblp.org/xml/, release of 2026-12-03)",
                 "# All papers of the proceedings as dblp lists them, in the order of their IEEE article numbers.",
                 "# GAP: no sessions, session chairs, keynotes or panels yet (dblp lists the papers only)."]
        seen, body = set(), []
        for art, key, title, people, doi in sorted(rows[year]):
            tk = title_key(title)
            if tk in seen:     # dblp lists a few papers twice (two records, one paper)
                lines.append(f"# dblp lists this paper twice, kept once: {title}")
                continue
            seen.add(tk)
            body.append(f"{title} | {'; '.join(people)}")
        lines += body
        (PROGRAMS / f"date{year}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"date{year}.txt: {len(body)} papers")
    # dblp ids of every person in every programme file (old years too)
    path = DATA / "people.yaml"
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    head = text.split(MARK)[0].rstrip() + "\n\n"
    old = {}
    for m in re.finditer(r"- \{id: (name:[a-z0-9-]+), dblp: \"([^\"]+)\"\}", text.split(MARK)[1] if MARK in text else ""):
        old[m.group(1)] = m.group(2)
    old.update(pid_of)
    used = set()
    for p in PROGRAMS.glob("date*.txt"):
        for m in re.finditer(r"\{([^}]+)\}", p.read_text(encoding="utf-8")):
            used.add(name_key(m.group(1)))
    body = [f"  - {{id: {k}, dblp: \"{old[k]}\"}}" for k in sorted(used) if k in old]
    if "info:" not in head:
        head += "info:\n"
    path.write_text(head + MARK + "\n" + "\n".join(body) + "\n", encoding="utf-8")
    print(f"people.yaml: {len(body)} dblp ids")


if __name__ == "__main__":
    main()
