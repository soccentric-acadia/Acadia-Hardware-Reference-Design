#!/usr/bin/env python3
"""Assemble the CM release zip and the build-house enclosure zip."""
import hashlib, os, shutil, zipfile
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
OUT=os.path.join(ROOT,'output')
def add(z, src, arc):
    if os.path.isdir(src):
        for r,_,fs in os.walk(src):
            for f in fs:
                p=os.path.join(r,f); add(z,p,os.path.join(arc,os.path.relpath(p,src)))
    elif os.path.exists(src):
        z.write(src,arc)
def build(name, mapping, readme, readme_name='README-CM.md'):
    path=os.path.join(OUT,name)
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        for src,arc in mapping:
            add(z,os.path.join(OUT,src),arc)
        z.writestr(readme_name,readme)
    h=hashlib.sha256(open(path,'rb').read()).hexdigest()
    print(name,h)
    return path
readme='''# Acadia rev-A contract-manufacturer package

Quantity: <<QTY_STD>> STD, <<QTY_FULL>> FULL.
IPC-A-610 class 2, IPC-6012 class 2, ENIG, 1.6 mm +/-0.10 mm, 6 layers, Tg >=170 C.
1-up, no panel: the X edges slide in the enclosure slots, so no mouse-bites or
V-score on X. Stencil 0.12 mm (step 0.10 mm at RP2040/QFN-20/DF40).
X-ray first article on every BGA/QFN, AOI 100%, flying-probe test.
Programming and test: see docs/test-spec.md and docs/bring-up.md.
MSL: RP2040, USB2514B, LM61495, LM61460, ISOW7741 (bake per J-STD-033).
Consigned: CM5 modules. Contact: <<CONTACT>>.
'''
# copy the text docs and compliance package into output/ for the CM zip
for f in ('test-spec.md','bring-up.md','programming.md','deviations.md',
          'compliance.md','requirements.md','release-report-rev-A.md'):
    src=os.path.join(ROOT,'docs',f)
    if os.path.exists(src):
        shutil.copy2(src, os.path.join(OUT,'docs',f))
for sub in ('compliance',):
    src=os.path.join(ROOT,'docs',sub); dst=os.path.join(OUT,sub)
    if os.path.isdir(src):
        shutil.copytree(src,dst,dirs_exist_ok=True)
os.makedirs(os.path.join(OUT,'programming'),exist_ok=True)
with open(os.path.join(OUT,'programming','README.md'),'w') as fh:
    fh.write('# Programming images and scripts\n\nSee docs/programming.md. '
             'Production images are released separately with SHA-256 sums.\n')
build('Acadia-rev-A-mfg.zip',[
 ('fab','fab'),('assembly','assembly'),('bom','bom'),('3d','3d'),
 ('docs','docs'),('compliance','compliance'),('programming','programming')],readme)
readme_bh='''# Acadia rev-A enclosure build-house package

Parts: Extrusion 6063-T5, FrontCover 6061-T6, EndPlateTop/Bottom 5052-H32,
SimCover 5052-H32, PwrPlunger POM. Quantity <<QTY>> per order.
Finish: bead blast + Type II anodise (black; clear cover), 10-15 um; mask
bonding faces per drawings. General tolerance ISO 2768-mK. Edge break 0.2-0.5 mm.
First-article report + CMM on the profile section, pedestal height and light-pipe
pattern. Certificate of conformance and RoHS/REACH certificates required.
Contact: <<CONTACT>>.
'''
build('Acadia-rev-A-enclosure.zip',[
 ('enclosure','')],readme_bh, readme_name='README-build-house.md')
