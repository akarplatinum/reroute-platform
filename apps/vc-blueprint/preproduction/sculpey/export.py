"""Read-only title search across SQLite catalog tables with ASINs."""
import csv
import re
import sqlite3
import sys
import unicodedata
from pathlib import Path

def match(title):
    normalized = unicodedata.normalize('NFKD', title).encode('ascii', 'ignore').decode().lower()
    terms = (
        ('Direct name', r'\b(?:sculpey|sculpy|poly[ -]?form)\b'),
        ('Product line candidate', r'\b(?:premo|souffle|bake[ -]?shop|living doll)\b'),
    )
    for kind, pattern in terms:
        term = re.search(pattern, normalized)
        if term and (kind == 'Direct name' or re.search(r'\b(?:clay|polymer|sculpting|oven.bake)\b', normalized)):
            return kind, term[0]
    return None

output = {}
for input_path in sys.argv[1:]:
    path = Path(input_path).resolve()
    with sqlite3.connect(f'{path.as_uri()}?mode=ro', uri=True) as conn:
        conn.execute('PRAGMA query_only=ON')
        for table in ('listings', 'discovered_asin'):
            cols = {row[1] for row in conn.execute(f'PRAGMA table_info({table})')}
            if not {'asin','title'} <= cols:
                continue
            fields = ['asin','title','brand','sku','parent_asin','updated_at','discovered_at']
            query = f"SELECT {', '.join(col if col in cols else 'NULL' for col in fields)} FROM {table} WHERE title IS NOT NULL AND asin IS NOT NULL"
            print(path, query)
            conn.create_function('title_match', 1, lambda title: int(match(title) is not None))
            for asin,title,brand,sku,parent,updated,discovered in conn.execute(query+' AND title_match(title) = 1'):
                kind, term = match(title)
                record = (asin,title,brand,sku,parent,updated or discovered,kind,term,f'{path.parent.name}/{path.name}:{table}')
                output.setdefault(asin, set()).add(record)
with Path(__file__).with_name('title-matches.csv').open('w', newline='') as stream:
    writer = csv.writer(stream)
    writer.writerow(['asin','title','catalog_brand','sku','parent_asin','source_row_timestamp','match_type','match_term','source'])
    for asin, records in sorted(output.items()):
        writer.writerows(sorted(records, key=lambda row: tuple(str(item) for item in row)))
print(f'{len(output)} distinct ASINs, {sum(map(len, output.values()))} source records')
