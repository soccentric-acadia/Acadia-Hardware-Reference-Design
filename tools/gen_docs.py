#!/usr/bin/env python3
"""Regenerate the computed part of the documentation."""
import os
print("docs are maintained in docs/; gen_docs.py only checks completeness")
req=["requirements.md","gates.md","deviations.md","value-provenance.md",
     "contract-change-proposal.md","compliance.md","toolchain.md",
     "datasheets.md","bring-up.md","test-spec.md","release-report-rev-A.md"]
root=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),"docs")
for r in req:
    p=os.path.join(root,r)
    if not os.path.exists(p):
        print("MISSING",r)
print("docs check complete")
