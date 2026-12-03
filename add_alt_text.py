"""Update slide alt text in the slides database.

Two operating modes, triggered by the number of arguments you provide the
script: updating a single slide, or updating a batch.

## Single slide update

Usage to update one single slide is triggered with three arguments:

  $ python add_alt_text.py slides_db.db3 id:1234 /tmp/alt.txt

Those arguments are:

1)  `slides_db.db3` is the sqlite3 db file used for the slides posts.
2)  `id:1234` is the rowid from the table `slides` of the slide you whose alt
      text you want to update/replace.
3)  `/tmp/alt.txt` is a text file containing the new alt text.

## Bulk slides update

Usage to update many slides is triggered with two arguments:

  $ python add_alt_text.py slides_db.db3 alt_texts.csv

1)  `slides_db.db3` is the sqlite3 db file used for the slides posts.
2)  `alt_texts.csv` a CSV of alt text updates.  It should have two columns:
  - `rowid`, the rowid from the table `slides` of the slide you whose alt
      text you want to update/replace.  It should just parse as a positive
      integer (no `id:` prefix like in the single-slide usage above).
  - `alt_text`, the text you want to use as that slide's alt text
"""

import csv
import sqlite3
import sys


class AltTextUpdater:
  """Use this to update the alt text for one row of the slides table."""
  _QUERY = "UPDATE slides SET alt_text = ? WHERE rowid = ?"

  def __init__(self, rowid: int, alt_text: str):
    if rowid < 1:
      raise ValueError(f"Unexpectedly low rowid: {rowid}")
    self._rowid = rowid
    self._alt_text = alt_text
  
  def execute(self, cur: sqlite3.Cursor):
    cur.execute(AltTextUpdater._QUERY, (self._alt_text, self._rowid))


def single_slide_update(
        db_filename: str, rowid_str: str, alt_text_filename: str):

  if not rowid_str.startswith('id:'):
    raise ValueError(f'rowid arg must start with "id:", got {rowid_str}')
  rowid_num = int(rowid_str[3:])

  alt_text = None
  with open(alt_text_filename, 'rt') as alt_text_file:
    alt_text = alt_text_file.read().strip()
  if not alt_text:
    raise ValueError(f'Empty alt text after reading {alt_text_filename}')
  
  print(f'Attempting to update rowid {rowid_num} with alt text:\n{alt_text}')
  proceed = input('Proceed [y/n]? ')
  if proceed.strip() != 'y':
    print(f'Exiting (got non-"y" response: {proceed.strip()})')
  
  conn = sqlite3.connect(db_filename)
  cur = conn.cursor()
  AltTextUpdater(rowid=rowid_num, alt_text=alt_text).execute(cur)
  conn.commit()  
  conn.close()


def bulk_slides_update(db_filename: str, alt_text_csv_filename: str):
  rows = None
  with open(alt_text_csv_filename, 'rt') as csvfile:
    reader = csv.DictReader(csvfile)
    rows = tuple((int(row['rowid']), row['alt_text']) for row in reader)

  conn = sqlite3.connect(db_filename)
  cur = conn.cursor()
  cur.execute('''
    SELECT rowid, alt_text FROM slides WHERE LENGTH(alt_text) > 0
  ''')
  existing_alts = {
    rowid: alt for (rowid, alt) in cur.fetchall()
  }
  for rowid, alt_text in rows:
    update = True
    if rowid in existing_alts:
      print(f'\nAbout to overwrite alt text for id:{rowid}\n')
      print(f'Old text:\n{existing_alts[rowid]}\n')
      print(f'New text:\n{alt_text}')
      proceed = input('Proceed [y/n]? ')
      update = (proceed.strip() == 'y')
    if update:
      AltTextUpdater(rowid=rowid, alt_text=alt_text).execute(cur)
  conn.commit()  
  conn.close()


def main():
  if len(sys.argv) == 4:
    single_slide_update(
      db_filename=sys.argv[1],
      rowid_str=sys.argv[2],
      alt_text_filename=sys.argv[3],
    )
    return
  if len(sys.argv) == 3:
    bulk_slides_update(
      db_filename=sys.argv[1],
      alt_text_csv_filename=sys.argv[2],
    )
    return
  raise RuntimeError(
    f'Must provide two or three arguments, got: [{", ".join(sys.argv[1:])}]'
  )
  

if __name__ == "__main__":
    main()