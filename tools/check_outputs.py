#!/usr/bin/env python3
"""Verify every manufacturing output exists and is non-empty."""
import csv, glob, os, sys
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
OUT=os.path.join(ROOT,'output')
REQ=[
 'fab/gerbers/Acadia-F_Cu.gtl','fab/gerbers/Acadia-B_Cu.gbl',
 'fab/gerbers/Acadia-In1_Cu.g1','fab/gerbers/Acadia-In4_Cu.g4',
 'fab/gerbers/Acadia-Edge_Cuts.gm1','fab/drill/Acadia-PTH.drl',
 'fab/drill/Acadia-NPTH.drl','fab/Acadia.ipc356','fab/Acadia.ipc2581.xml',
 'fab/Acadia-odb.zip','assembly/pos.csv','assembly/testpoints.csv',
 'bom/Acadia-rev-A-bom-STD.csv','bom/Acadia-rev-A-bom-STD.xlsx',
 'bom/Acadia-rev-A-bom-FULL.csv','bom/Acadia-rev-A-bom-FULL.xlsx',
 'docs/schematic.pdf','docs/fab-drawing.pdf','docs/assembly-top.pdf',
 'docs/assembly-bottom.pdf','3d/Acadia.step','3d/Acadia-outline.dxf',
 'reports/erc.rpt','reports/drc.rpt',
 'enclosure/Acadia-assembly.step','enclosure/Acadia-mech-bom.csv',
 'enclosure/fit-check.txt',
]
problems=[]
for rel in REQ:
 p=os.path.join(OUT,rel)
 if not os.path.exists(p): problems.append(f'missing {rel}')
 elif os.path.getsize(p)==0: problems.append(f'empty {rel}')
# gerber layer count = 6 copper + paste/mask/silk/edge = 13
cu=glob.glob(os.path.join(OUT,'fab/gerbers','Acadia-*.g*'))
if len(glob.glob(os.path.join(OUT,'fab/gerbers','Acadia-In*_Cu.g*'))) != 4:
 problems.append('expected 4 inner copper gerbers')
# BOM MPNs
for v in ('STD','FULL'):
 p=os.path.join(OUT,f'bom/Acadia-rev-A-bom-{v}.csv')
 if os.path.exists(p):
  for i,row in enumerate(csv.DictReader(open(p)),2):
   if not row.get('MPN','').strip(): problems.append(f'{v} BOM line {i}: empty MPN')
# position file has one row per fitted part (>=300)
p=os.path.join(OUT,'assembly/pos.csv')
if os.path.exists(p):
 n=sum(1 for _ in open(p))-1
 if n < 300: problems.append(f'pos.csv only {n} rows')
print(f'check_outputs: {len(REQ)} required outputs, {len(problems)} problems')
for x in problems[:30]: print(' -',x)
sys.exit(1 if problems else 0)
