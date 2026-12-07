# DATE Authors Atlas

**Open the atlas: https://zebozebo702.github.io/DATE_atlas/**

A map of the people of **DATE (Design, Automation and Test in Europe)**, the large European
conference on electronic design automation, held every year since 1998.

- Every circle is a person who wrote a paper at DATE, gave a keynote or a talk, sat on a panel
  or chaired a session.
- A line joins two people who wrote a paper together. A thicker line means more joint papers.
- People linked by a chain of co-authors (a co-author of a co-author, and so on) form a *group*.
  The colours show the largest groups.

Click a circle to see the person's DATE papers and co-authors.
Type a name or a word of a title in the search box.

## What is inside

| | |
|---|---|
| Conferences in the atlas | 29 of 29 (DATE 1998 to 2026) |
| Papers | 8700 |
| Keynotes, panels and invited talks | 754 |
| Sessions | 2230 (1998 with their chairs) |
| Authors | 18484 |
| People without a paper (chairs, speakers) | 779 |
| Co-author links | 77938 |

The exact numbers of the current build are in [`data/stats.json`](data/stats.json).

## Where the data come from

From **dblp**, the computer science bibliography (https://dblp.org/db/conf/date/): the tables of
contents of the proceedings of every DATE (and of the Designers' Forum of DATE 2006), with all papers
and their authors, read from the dblp XML dump (https://dblp.org/xml/, free under CC0).

The sessions, the session chairs, the keynotes and the panels come from the programmes on the DATE
web sites (2012-2026, https://date26.date-conference.com/archive) and from the tables of contents of the
DATE proceedings archive (1998-2011, https://past.date-conference.com/proceedings-archive/).
Each paper is put into its session; a keynote or a panel that dblp lists as a paper is shown as a
keynote or a panel.
`tools/import_dblp.py` turns both into one text file per year in [`data/programs/`](data/programs/).

**Papers that dblp misses**: every year was compared with Crossref (the DOI registry of the IEEE
proceedings), title by title. The few papers of the proceedings that dblp does not list are added from
Crossref; they are listed in [`data/additions.tsv`](data/additions.tsv).

**Posters** are a category of their own (labelled "poster", counted apart from papers): the papers of the
interactive presentation, poster and late breaking results sessions, and the PhD Forum posters, which are
not in the proceedings and come only from the programmes (`tools/add_programme_posters.py`; posters known
from elsewhere are in [`data/extra-programme/`](data/extra-programme/)).
Dates and places of the conferences are in [`data/workshops.yaml`](data/workshops.yaml).

## How a person is found

dblp gives every author an id of their own and keeps people with the same name apart
("Gang Li 0001", "Gang Li 0015"). The atlas follows dblp exactly: one dblp person is one circle,
and the circle links to the person's dblp page.
A chair or a speaker gets a dblp id only when exactly one dblp person fits the printed name.
A name printed only with initials ("J. Henkel") is linked only to a DATE author; when that is not
possible, it is left out and named in a comment at the top of the file of that year.
If dblp is wrong (one person split in two, or two people joined), the fix is a line in
[`data/people.yaml`](data/people.yaml). Even better, tell dblp, so that every user of dblp gets the fix.

## Not in yet

- Posters, university booth demos, PhD forum, workshops and tutorials of the programmes
  (only keynotes, panels and talks of special sessions are taken from the programmes).
- A few papers per year are not found in the programme and are shown without a session
  (most in 2022: 75 papers).
- Affiliations.

## One of several conference atlases

This atlas is built with the same tools and the same data format as the other conference atlases
(for example the [IWLS Authors Atlas](https://github.com/ZeboZebo702/IWLS_ATLAS)). Every build also writes
[`docs/exchange.json`](docs/exchange.json) in the shared format described in
[`CONFERENCE-ATLAS.md`](CONFERENCE-ATLAS.md), so that a combined atlas can follow one person
across conferences.

## Files

| File | What it is |
|---|---|
| `data/atlas.yaml` | settings of this atlas: name, links, texts of the page |
| `data/programs/date<year>.txt` | the sessions, papers and talks of one conference ([format](data/programs/README.md)) |
| `data/workshops.yaml` | number, year, dates, place and dblp page of every DATE |
| `data/additions.tsv` | papers of the proceedings that dblp misses, added from Crossref |
| `data/people.yaml` | fixes to dblp, and the dblp id of every person |
| `data/authors.csv` | one line per person: name, papers, co-authors, group |
| `data/papers.csv` | one line per paper |
| `data/layout.json` | positions of the circles (kept between builds) |
| `docs/index.html`, `docs/atlas.js` | the web page (served by GitHub Pages) |
| `docs/exchange.json` | all data in the shared format of the conference atlases |
| `tools/` | the scripts below |

## Building it again

```
pip install -r requirements.txt
python3 tools/import_dblp.py dblp-date.tsv --programme prog --names person-names.tsv.gz 1998 ... 2026
                                       # programme files from a dblp export and the DATE programmes
python3 tools/add_programme_posters.py --programme prog   # then the posters that are not in the proceedings
python3 tools/check_atlas.py           # are the data files correct?
python3 tools/build_atlas.py           # build docs/atlas.js, docs/exchange.json, data/*.csv, data/stats.json
python3 tools/build_atlas.py --layout  # the same, with new positions for everyone
```

The page uses [vis-network](https://visjs.github.io/vis-network/) for the drawing.

## Visit counter

The page counts visits with [GoatCounter](https://www.goatcounter.com/). It sets no cookies and
stores no personal data: only the page, the site a visitor came from, the country, the browser
and the screen size.
