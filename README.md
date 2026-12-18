# Acadia-Hardware-Reference-Design

Raspberry Pi CM5 carrier and DIN-rail enclosure. Revision A.

A complete, open reference design: the electrical design (KiCad) and the mechanical design (FreeCAD enclosure), generated from one shared interface specification so the board and enclosure always agree. Use it as it is, or modify it into your own product.

![Acadia PCB, 3D view](Electrical%20Design/images/Acadia-pcb.png) ![Acadia enclosure, 3D view](Mechanical%20Design/images/Acadia-enclosure.png)

## At a glance

|  |  |
|---|---|
| Product | Acadia, revision A |
| PCB | 6 layers, 180 × 110 mm, 1.6 mm |
| Enclosure | 190.00 x 117.60 x 43.60 mm |
| Design | 659 parts, 483 nets, 24 schematic sheets |
| BOM variants | STD · FULL |
| Verification | ERC 0 violations · DRC 0 violations, 276 unconnected · Fit check 11/11 pass |
| License | CERN-OHL-P-2.0 (open hardware) |

## Contents

- [Electrical Design](Electrical%20Design/): KiCad schematic and PCB, fabrication, assembly and BOM outputs, 3D model, ERC/DRC reports
- [Mechanical Design](Mechanical%20Design/): enclosure model (FreeCAD, STEP, STL), drawings, labels, mechanical BOM, board-to-enclosure fit check
- [LICENSE](LICENSE): CERN Open Hardware Licence v2, permissive

## Verification status

These results come from the build that produced this repository and are published as reported.

| Check | Result |
|---|---|
| ERC | 0 violations |
| DRC | 0 violations, 276 unconnected items, 0 schematic parity errors |
| Enclosure fit check | 11 of 11 checks pass |

## Using this as a starting point

1. Start from the electrical design, open the KiCad project and change it for your product.
2. Update `interface.yaml` in both folders if the board outline or connectors change.
3. Adapt the enclosure in the mechanical design and re-run the fit check.
4. Re-run ERC and DRC and re-verify before ordering boards or tooling.

Each folder's README has the detailed steps.

## Changelog

### rev-A

- Initial release: schematic, routed PCB, fabrication and assembly outputs, and enclosure model.

## License

Copyright 2026 Soccentric. This source describes Open Hardware and is licensed under the CERN-OHL-P v2 (permissive). You may use, modify and distribute it, including commercially, provided the license text and notices are kept. See [LICENSE](LICENSE) for the full text.
