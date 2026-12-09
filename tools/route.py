#!/usr/bin/env python3
"""Export the Specctra DSN, optionally run Freerouting, import the SES.

The critical interfaces are meant to be routed first (scripted), then the
remaining nets are passed to Freerouting.  This script is the integration point;
it is deliberately not part of `make build` because a Java/Freerouting container
is not present on every build host.
"""
import os, shutil, subprocess, sys
import pcbnew
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
def main():
    brd=pcbnew.LoadBoard(os.path.join(ROOT,'Acadia.kicad_pcb'))
    dsn=os.path.join(ROOT,'output','fab','Acadia.dsn')
    ses=os.path.join(ROOT,'output','fab','Acadia.ses')
    os.makedirs(os.path.dirname(dsn),exist_ok=True)
    pcbnew.ExportSpecctraDSN(brd,dsn)
    print('exported',dsn)
    fr=shutil.which('freerouting')
    if fr:
        subprocess.run([fr,'-de',dsn,'-do',ses,'-mp','100'],check=True)
        pcbnew.ImportSpecctraSES(brd,ses)
        brd.Save(os.path.join(ROOT,'Acadia.kicad_pcb'))
        print('imported',ses)
    else:
        print('freerouting not installed; DSN ready. Run Freerouting, then:')
        print('  pcbnew.ImportSpecctraSES(board, "output/fab/Acadia.ses")')
if __name__=='__main__':
    main()
