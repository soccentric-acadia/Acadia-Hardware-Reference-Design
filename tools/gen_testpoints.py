#!/usr/bin/env python3
"""Export the bed-of-nails test-point list (output/assembly/testpoints.csv)."""
import csv, json, os, sys
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
sys.path.insert(0,HERE); import design
pl={p['alias']:p for p in json.load(open(os.path.join(ROOT,'tools','placement.json')))}
rows=[]
for p in design.PARTS:
    if not p['alias'].startswith('TP_'):
        continue
    net=list(p['pads'].values())[0]
    q=pl.get(p['alias'])
    if q:
        rows.append([p['alias'],net,f"{q['x']:.3f}",f"{q['y']:.3f}",q['side']])
rows.sort(key=lambda r:r[0])
out=os.path.join(ROOT,'output','assembly','testpoints.csv')
os.makedirs(os.path.dirname(out),exist_ok=True)
with open(out,'w',newline='') as f:
    w=csv.writer(f); w.writerow(['name','net','x_mm','y_mm','side']); w.writerows(rows)
print('wrote',out,len(rows),'test points')
