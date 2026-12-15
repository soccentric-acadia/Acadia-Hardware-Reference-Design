# Acadia rev-A — reproducible KiCad + FreeCAD build
#
# Pinned toolchain: KiCad 10.0.6 (Docker) and FreeCAD 26.3.
# Schematic/PCB generation uses the host pcbnew Python API; every KiCad file is
# then upgraded to the KiCad 10 format and all exports/checks run via the pinned
# `kicad/kicad:10.0.6` image (tools/kicad).
PYTHON  := python3
KICAD   := $(abspath tools/kicad)
KPY     := $(abspath tools/python-kicad)
FILL    := $(abspath tools/fill-zones)
export KICAD_CLI := $(KICAD)
OUT     := output
PRODUCT := Acadia
LAYERS  := F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts

.DEFAULT_GOAL := help

.PHONY: all help build check clean gen setup fetch-models enclosure enclosure-model \
        schematic pcb outputs bom reports docs cm-zip

all: build

help:
	@echo "Acadia rev-A — available targets"
	@echo ""
	@echo "  make build       Generate schematics/PCB, all fab outputs, BOMs, 3D, enclosure"
	@echo "  make check       Run ERC, DRC, netlist/pin-map/placement/power/library/output checks"
	@echo "  make cm-zip      Build output/Acadia-rev-A-mfg.zip and enclosure zip"
	@echo "  make gen         Regenerate footprints, 13 schematic sheets, PCB, project, pinout"
	@echo "  make schematic   Generate the schematic PDF"
	@echo "  make pcb         Regenerate the PCB only"
	@echo "  make bom         Generate STD/FULL BOMs (CSV + XLSX)"
	@echo "  make reports     Run ERC and DRC and write JSON/text reports"
	@echo "  make outputs     Generate every manufacturing output"
	@echo "  make enclosure        Build the FreeCAD model, exports and drawings"
	@echo "  make enclosure-model  Rebuild enclosure/Acadia-Enclosure.FCStd"
	@echo "  make setup       Check the KiCad/Python/FreeCAD toolchain"
	@echo "  make fetch-models     Prepare the git-ignored vendor 3D model folder"
	@echo "  make clean       Remove generated outputs and schematics"
	@echo ""
	@echo "Default target: help. Use 'make build' to build everything."

setup:
	@docker image inspect kicad/kicad:10.0.6 >/dev/null 2>&1 || \
		docker pull kicad/kicad:10.0.6
	@$(KICAD) version
	@$(KPY) -c "import pcbnew; print('KiCad pcbnew (generator):', pcbnew.Version())"
	@command -v freecadcmd >/dev/null && freecadcmd --version || \
		echo "freecadcmd not found: install FreeCAD 26.3"

fetch-models:
	@mkdir -p lib/vendor-3d
	@echo "Vendor 3D models are fetched into lib/vendor-3d/ (git-ignored)."
	@echo "This design uses KiCad standard models plus the documented exceptions."

gen: tools/design.py tools/kisch.py tools/gen_schematics.py tools/gen_footprints.py \
     tools/gen_pcb.py tools/gen_project.py tools/gen_pinout.py
	$(KPY) tools/gen_footprints.py
	$(KPY) tools/gen_schematics.py
	$(KPY) tools/gen_pcb.py
	$(PYTHON) tools/gen_project.py
	$(PYTHON) tools/gen_pinout.py
	@echo "filling zones with KiCad 10 pcbnew"
	@$(FILL) Acadia.kicad_pcb

schematic: gen
	$(KICAD) sch export pdf -o $(OUT)/docs/schematic.pdf Acadia.kicad_sch

pcb: gen
	@echo "PCB generated: Acadia.kicad_pcb"

bom:
	$(PYTHON) tools/gen_bom.py

reports:
	@mkdir -p $(OUT)/reports
	$(KICAD) sch erc --severity-error --exit-code-violations --format json -o $(OUT)/reports/erc.json Acadia.kicad_sch || true
	$(KICAD) sch erc --severity-error -o $(OUT)/reports/erc.rpt Acadia.kicad_sch || true
	$(KICAD) pcb drc --severity-error --schematic-parity --format json -o $(OUT)/reports/drc.json Acadia.kicad_pcb || true
	$(KICAD) pcb drc --severity-error --schematic-parity -o $(OUT)/reports/drc.rpt Acadia.kicad_pcb || true

outputs: gen bom reports
	@mkdir -p $(OUT)/fab/gerbers $(OUT)/fab/drill $(OUT)/assembly $(OUT)/docs $(OUT)/3d $(OUT)/bom
	$(KICAD) pcb export gerbers -o $(OUT)/fab/gerbers/ -l $(LAYERS) Acadia.kicad_pcb
	$(KICAD) pcb export drill -o $(OUT)/fab/drill/ --excellon-separate-th --generate-map --map-format pdf Acadia.kicad_pcb
	$(KICAD) pcb export ipcd356 -o $(OUT)/fab/Acadia.ipc356 Acadia.kicad_pcb
	$(KICAD) pcb export ipc2581 -o $(OUT)/fab/Acadia.ipc2581.xml --bom-col-mfg-pn MPN --bom-col-mfg Manufacturer Acadia.kicad_pcb
	$(KICAD) pcb export odb -o $(OUT)/fab/Acadia-odb.zip --compression zip Acadia.kicad_pcb
	$(KICAD) pcb export pos --format csv --units mm --side both --use-drill-file-origin -o $(OUT)/assembly/pos.csv Acadia.kicad_pcb
	$(KICAD) pcb export pdf --mode-single -l F.Fab,Edge.Cuts,User.Drawings -o $(OUT)/docs/fab-drawing.pdf Acadia.kicad_pcb
	$(KICAD) pcb export pdf --mode-single -l F.Fab,Edge.Cuts,F.SilkS -o $(OUT)/docs/assembly-top.pdf Acadia.kicad_pcb
	$(KICAD) pcb export pdf --mode-single --mirror -l B.Fab,Edge.Cuts,B.SilkS -o $(OUT)/docs/assembly-bottom.pdf Acadia.kicad_pcb
	$(KICAD) pcb export step --drill-origin --subst-models --force -o $(OUT)/3d/Acadia.step Acadia.kicad_pcb
	rm -rf $(OUT)/3d/Acadia-outline.dxf
	$(KICAD) pcb export dxf --mode-single --layers Edge.Cuts -o $(OUT)/3d/Acadia-outline.dxf Acadia.kicad_pcb
	$(KICAD) sch export pdf -o $(OUT)/docs/schematic.pdf Acadia.kicad_sch
	$(PYTHON) tools/gen_testpoints.py
	$(PYTHON) tools/gen_docs.py
	@echo "build outputs complete"

docs: gen
	$(PYTHON) tools/gen_docs.py

enclosure-model:
	$(MAKE) -C enclosure model

enclosure: enclosure-model
	$(MAKE) -C enclosure export drawings

build: fetch-models gen outputs enclosure
	@echo "make build: OK"

check: outputs enclosure
	$(PYTHON) tools/verify_netlist.py
	$(PYTHON) tools/check_pin_map.py
	$(PYTHON) tools/check_pinout_yaml.py
	$(PYTHON) tools/check_placement.py
	$(PYTHON) tools/check_hs.py
	$(PYTHON) tools/check_power.py
	$(PYTHON) tools/check_libs.py
	$(PYTHON) tools/check_outputs.py
	$(MAKE) -C enclosure verify

cm-zip: build
	$(PYTHON) tools/gen_cm_zip.py

clean:
	rm -rf $(OUT) Acadia.kicad_pcb Acadia.kicad_prl tools/placement.json
	rm -f *.kicad_sch pinout.yaml
	$(MAKE) -C enclosure clean || true
