# DATE Authors Atlas

**Open the atlas: https://zebozebo702.github.io/DATE_atlas/**

A map of the people of **DATE (Design, Automation and Test in Europe)**, the large European
conference on electronic design automation, held every year since 1998.

- Every circle is a person who wrote a paper at DATE.
- A line joins two people who wrote a paper together. A thicker line means more joint papers.
- People linked by a chain of co-authors (a co-author of a co-author, and so on) form a *group*.
  The colours show the largest groups.

Click a circle to see the person's DATE papers and co-authors.
Type a name or a word of a title in the search box.

## What is inside

| | |
|---|---|
| Conferences in the atlas | 29 of 29 (DATE 1998 to 2026) |
| Papers | 9377 |
| Authors | 18608 |
| Co-author links | 78828 |

The exact numbers of the current build are in [`data/stats.json`](data/stats.json).

## Where the data come from

- **DATE 2020-2026**: from **dblp**, the computer science bibliography (https://dblp.org/db/conf/date/):
  the table of contents of the proceedings, with all papers and their authors.
  `tools/import_dblp.py` turns it into one text file per year in [`data/programs/`](data/programs/).
- **DATE 1998-2019**: from **OpenAlex** (https://openalex.org), an open catalogue of scientific papers,
  source "Design, Automation, and Test in Europe". `tools/import_openalex.py` writes the files;
  front matter, indexes and committee lists are left out, papers listed twice are kept once.
Dates and places of the conferences are in [`data/workshops.yaml`](data/workshops.yaml).

## How a person is found

dblp gives every author an id of their own and keeps people with the same name apart
("Gang Li 0001", "Gang Li 0015"). For 2020-2026 the atlas follows dblp exactly: one dblp person is
one circle, and the circle links to the person's dblp page.
For 1998-2019 (OpenAlex) a name that belongs to exactly one dblp person of 2020-2026 is joined to
that person; other names are joined by spelling, with the same careful rules as in every
conference atlas (short and long spellings only when there is exactly one way).
If dblp is wrong (one person split in two, or two people joined), the fix is a line in
[`data/people.yaml`](data/people.yaml). Even better, tell dblp, so that every user of dblp gets the fix.

## Not in yet

- Some papers of 1998-2019 that OpenAlex does not list.
- Keynotes, panels, special sessions and session chairs (dblp lists the papers only).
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
| `data/programs/date<year>.txt` | the papers of one conference ([format](data/programs/README.md)) |
| `data/workshops.yaml` | number, year, dates, place and dblp page of every DATE |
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
python3 tools/import_dblp.py dblp-date.tsv 2020 2021 2022 2023 2024 2025 2026   # 2020-2026 from a dblp export
python3 tools/import_openalex.py openalex-date.tsv dblp-date.tsv 1998 ... 2019    # 1998-2019 from OpenAlex
python3 tools/check_atlas.py           # are the data files correct?
python3 tools/build_atlas.py           # build docs/atlas.js, docs/exchange.json, data/*.csv, data/stats.json
python3 tools/build_atlas.py --layout  # the same, with new positions for everyone
```

The page uses [vis-network](https://visjs.github.io/vis-network/) for the drawing.

## Visit counter

The page counts visits with [GoatCounter](https://www.goatcounter.com/). It sets no cookies and
stores no personal data: only the page, the site a visitor came from, the country, the browser
and the screen size.
