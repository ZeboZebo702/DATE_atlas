"""Write the programme files of the older DATE conferences from OpenAlex (only this atlas has this tool).

For DATE 2020 and later the papers come from dblp (tools/import_dblp.py). For the older years
they come from OpenAlex (https://openalex.org), an open catalogue of scientific papers, which
lists the papers of DATE as the source "Design, Automation, and Test in Europe" (S4306418181).

Input:
  1. the OpenAlex export: one line per paper, fields separated by a TAB:
     year, OpenAlex id, type, title, authors, pages, doi
     where authors are "Name#OpenAlex author id|ORCID" joined by ";";
  2. the dblp export used by tools/import_dblp.py (to find the dblp id of a person).

Run:  python3 tools/import_openalex.py openalex-date.tsv dblp-date.tsv 1998 1999 ... 2019

How a person is written:
- if the name, as printed, belongs to exactly one dblp person of the dblp export (also a short
  spelling: "L. Benini" fits only "Luca Benini"), the person is written with that dblp id, in the same form as import_dblp.py writes it
  ("Luca Benini {Luca Benini Dblpbaxfdbh}"), so the person is the same circle in every year;
- otherwise the name is written as printed, and the build joins spellings as in every atlas.
Titles starting with "Panel" or "Keynote" are written as @panel / @keynote (not counted as papers).
Not papers, and left out: front matter, indexes, lists of committees, welcome messages.
A paper that OpenAlex lists twice (from two publishers) is kept once.
"""
import collections
import html
import pathlib
import re
import sys

from atlas_lib import PROGRAMS, fold, name_parts, title_key
from build_atlas import given_compatible, pair_ok
from import_dblp import SUFFIX, clean_title, code

NOT_PAPERS = re.compile(r"^(front ?matter|frontmatter|author index|index of authors|table of contents|contents|"
                        r"committees?|.*program(me)? committee.*|welcome.*|message from.*|foreword|preface|"
                        r"reviewers?|sponsors?|copyright.*|title page.*|keynote.*address|cover.*|"
                        r"\[?front cover\]?|\[?back cover\]?|.*proceedings.*)$", re.I)


def main():
    oa_path, dblp_path = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    years = {int(y) for y in sys.argv[3:]}
    # dblp persons by name: folded name -> {pid}, and the main spelling of every pid
    pids = collections.defaultdict(set)
    spellings = collections.defaultdict(collections.Counter)
    for line in dblp_path.read_text(encoding="utf-8").splitlines():
        for a in html.unescape(line.split("\t")[4]).split(";"):
            if a:
                name, _, pid = a.rpartition("#")
                shown = SUFFIX.sub("", name).strip()
                spellings[pid][shown] += 1
                pids[fold(shown)].add(pid)
    main_name = {pid: sorted(c.items(), key=lambda x: (-x[1], x[0]))[0][0] for pid, c in spellings.items()}
    by_sur = collections.defaultdict(list)          # surname -> [(given names, spelling, pid)]
    for pid, c in spellings.items():
        for shown in c:
            g, s = name_parts(shown)
            by_sur[s].append((g, shown, pid))

    def dblp_person(name):
        """The dblp pid of this name, when exactly one dblp person fits it ("L. Benini" -> Luca Benini)."""
        exact = pids.get(fold(name), set())
        if exact:
            return next(iter(exact)) if len(exact) == 1 else None
        g, s = name_parts(name)
        fit = {pid for g2, shown, pid in by_sur.get(s, []) if given_compatible(g, g2) and pair_ok(name, g, shown, g2)}
        return next(iter(fit)) if len(fit) == 1 and g else None

    rows = collections.defaultdict(list)
    skipped = collections.Counter()
    linked = unlinked = 0
    for line in oa_path.read_text(encoding="utf-8").splitlines():
        f = line.split("\t")
        if len(f) != 7:
            raise SystemExit(f"bad line: {line[:80]}")
        year, wid, typ, title, authors, pages, doi = f
        year = int(year)
        if year not in years:
            continue
        title = clean_title(title)
        if typ in ("paratext", "erratum", "retraction") or not title or NOT_PAPERS.match(title.strip(" .")):
            skipped[year] += 1
            continue
        people = []
        for a in authors.split(";"):
            name = re.sub(r"\s+", " ", a.split("#")[0]).strip()
            if not fold(name):
                continue
            name = name.replace(",", " ").strip()
            pid = dblp_person(name)
            if pid:
                people.append(f"{name} {{{main_name[pid]} {code(pid)}}}")
                linked += 1
            else:
                people.append(name)
                unlinked += 1
        if not people:
            skipped[year] += 1
            continue
        rows[year].append((title_key(title), title, people, doi))
    for year in sorted(rows):
        lines = [f"# DATE {year}",
                 f"# source: https://api.openalex.org/works?filter=primary_location.source.id:S4306418181,publication_year:{year} (OpenAlex, fetched 2026-12-03)",
                 "# The papers of the proceedings as OpenAlex lists them, sorted by title.",
                 "# GAP: no sessions, session chairs, keynotes or panels (OpenAlex lists the papers only).",
                 f"# Left out: {skipped[year]} records that are not papers (front matter, indexes, committees) or have no authors."]
        best = {}
        for tk, title, people, doi in rows[year]:
            if tk not in best or len(people) > len(best[tk][1]):
                best[tk] = (title, people)
        dup = len(rows[year]) - len(best)
        if dup:
            lines.append(f"# {dup} papers are listed twice by OpenAlex (two publishers) and kept once.")
        for tk in sorted(best):
            title, people = best[tk]
            kind = ""
            if re.match(r"^panel\b", title, re.I):
                kind = "@panel "            # a panel: shown, but not counted as a paper
            elif re.match(r"^keynote\b", title, re.I):
                kind = "@keynote "
            lines.append(f"{kind}{title} | {'; '.join(people)}")
        (PROGRAMS / f"date{year}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"date{year}.txt: {len(best)} papers ({skipped[year]} records left out, {dup} doubles)")
    print(f"authors with a dblp id: {linked}, by name only: {unlinked}")


if __name__ == "__main__":
    main()
