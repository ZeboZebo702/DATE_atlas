# Programme files

One text file per conference, `date<year>.txt`. DATE has hundreds of papers a year, so these
files are not copied by hand: `tools/import_dblp.py` writes them from the tables of contents
of the proceedings in dblp (https://dblp.org/db/conf/date/) and from the DATE programmes
(sessions, chairs, keynotes, panels: the DATE web sites for 2012-2026 and the DATE proceedings
archive for 1998-2011). The file is named in
`data/workshops.yaml` (field `program`).

## Format

One item per line. `|` separates the title from the people, `;` separates people.

```
# IWSBP 2022 (15th)
# source: https://www.informatik.uni-bremen.de/iwsbp/2022/program.php (fetched 2026-12-02)
# Corrections of the page are written here, one by one.
@session Session 1: Retiming | Chair One; Chair Two
Characterization of Feasible Retimings | Philip Chong; Robert K. Brayton
@keynote Title of the keynote | Speaker
@panel Title of the panel | Qiang Xu [moderator]; Panelist One; Panelist Two
```

- A line with no `@` is a **paper** of the workshop.
- `@keynote`, `@invited`, `@talk`, `@panel` are talks that are not papers.
  They are shown in the atlas, but they never change the paper numbers.
- `@session` starts a session and names its chairs (the part after `|` may be empty).
  Papers and talks below it belong to that session until the next `@session`.
- A role in square brackets: `[moderator]`, `[organizer]`. Chairs get the role `chair`.
- A fuller name in braces, when the printed one would be mixed up with another person:
  `C. Liu {C. L. Liu}` (printed "C. Liu", but this is C. L. Liu, not the C. Liu of 2003).
- Lines starting with `#` are comments.

## Rules

- Names are written "Given Surname", as printed. Names printed "Surname, Initial."
  are turned around ("Acosta, A.J." -> "A.J. Acosta").
- An obvious typo of the page is corrected, and the correction is written in a
  comment at the top of the file ("Sapatneker" -> Sapatnekar). Nothing else is changed.
- Affiliations, times and rooms are left out.
- Each file says where it was copied from and when (`# source:` line).
- Known gaps are written at the top of the file with the word `GAP`.

## DATE: people carry their dblp id

In the DATE files every person is written `Name {Name Dblp<letters>}`, for example
`Gang Li {Gang Li Dblpgcxccffyfb}`. The page shows "Gang Li"; the part in braces is the
dblp person id written in letters (digits 0-9 -> a-j, "/" -> x, "-" -> y). So two people
with one name (dblp: "Gang Li 0015", "Gang Li 0001") stay two circles, and one person whose
name is printed in two ways stays one circle.

A chair or a speaker who has no paper at DATE gets the dblp id too, when exactly one dblp person
has the printed name. Otherwise the name is written as printed (no braces). A name printed only
with initials that fits no single DATE author is left out and listed in a `# GAP:` comment.
