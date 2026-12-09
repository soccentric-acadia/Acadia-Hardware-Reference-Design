# Acadia rev-A enclosure — local make targets (headless FreeCAD 1.0.x)
#
#   make -C enclosure model      rebuild Acadia-Enclosure.FCStd from an empty file
#   make -C enclosure export     STEP/STL/BOM + fit checks (exit 1 on failure)
#   make -C enclosure drawings   per-part PDF/SVG/DXF + assembly + labels
#   make -C enclosure all        model -> export -> drawings
#   make -C enclosure verify     model -> export (checks) only
#   make -C enclosure clean      remove generated output (keeps the FCStd)
#   make -C enclosure distclean  also remove the FCStd
#
# The project-root Makefile is owned by the EE side; this file only builds the
# mechanical deliverables.

HERE      := $(patsubst %/,%,$(dir $(abspath $(lastword $(MAKEFILE_LIST)))))
FREECAD   ?= freecadcmd
OUT       := $(HERE)/../output/enclosure
FCSTD     := $(HERE)/Acadia-Enclosure.FCStd
SCRIPTS   := $(HERE)/generate.py $(HERE)/export.py $(HERE)/drawings.py \
             $(HERE)/acadia_params.py $(HERE)/draw_lib.py $(HERE)/params.csv

.PHONY: all model export drawings verify clean distclean help

all: model export drawings

model: $(FCSTD)

$(FCSTD): $(SCRIPTS) $(HERE)/../output/3d/Acadia.step
	$(FREECAD) $(HERE)/generate.py

export: model
	$(FREECAD) $(HERE)/export.py

verify: export

drawings: model
	$(FREECAD) $(HERE)/drawings.py

clean:
	rm -rf $(OUT)/*.step $(OUT)/*.stl $(OUT)/*.csv $(OUT)/*.txt \
	       $(OUT)/drawings $(OUT)/labels

distclean: clean
	rm -f $(FCSTD) $(HERE)/Acadia-Enclosure.*.FCBak
	rm -rf $(HERE)/__pycache__

help:
	@echo "targets: model export drawings all verify clean distclean"
	@echo "outputs: $(OUT)  (STEP, STL, BOM, fit-check.txt, drawings/, labels/)"
