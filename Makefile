# Acadia-Hardware-Reference-Design — top-level developer entry point.
#
# Everything runs in Docker: the host needs only make and Docker (user in the
# docker group). No sudo is used anywhere. Containers run as the host user so
# files in output/ are owned by you, not root.
#
#   make setup   pull the pinned KiCad image, build the pinned FreeCAD image
#   make build   fab + BOM + schematic PDF + board STEP + enclosure STEP/STL

# ---- Pinned tool versions ---------------------------------------------------
KICAD_VERSION       := 9.0.9
KICAD_IMAGE         := kicad/kicad:$(KICAD_VERSION)

FREECAD_VERSION     := 1.0.0
FREECAD_DEB_VERSION := 1.0.0+dfsg-8+deb13u3
DEBIAN_IMAGE        := debian:trixie-20261123-slim
FREECAD_IMAGE       := hwref-freecad:$(subst +,-,$(FREECAD_DEB_VERSION))

# ---- Project ----------------------------------------------------------------
PRODUCT   := Acadia
SCH       := $(PRODUCT).kicad_sch
PCB       := $(PRODUCT).kicad_pcb
FCSTD     := enclosure/$(PRODUCT)-Enclosure.FCStd
OUT       := output

# Layers sent to fab. Add In1.Cu,In2.Cu,... for multilayer boards.
GERBER_LAYERS := F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts

DOCKER_RUN := docker run --rm -u $(shell id -u):$(shell id -g) \
	-e HOME=/tmp/home -v "$(CURDIR)":/work -w /work
KICAD     := $(DOCKER_RUN) --entrypoint kicad-cli $(KICAD_IMAGE)
FREECAD   := $(DOCKER_RUN) $(FREECAD_IMAGE)

.PHONY: setup build fab bom docs 3d enclosure enclosure-model check-images \
	clean version help

.DEFAULT_GOAL := help

setup: ## Pull the pinned KiCad image and build the pinned FreeCAD image
	docker image inspect $(KICAD_IMAGE) >/dev/null 2>&1 || docker pull $(KICAD_IMAGE)
	docker build -f docker/freecad.Dockerfile \
		--build-arg DEBIAN_IMAGE=$(DEBIAN_IMAGE) \
		--build-arg FREECAD_DEB_VERSION=$(FREECAD_DEB_VERSION) \
		-t $(FREECAD_IMAGE) docker

check-images:
	@for img in $(KICAD_IMAGE) $(FREECAD_IMAGE); do \
		docker image inspect $$img >/dev/null 2>&1 || { \
			echo "Missing Docker image $$img: run 'make setup' first." >&2; \
			exit 1; }; \
	done

build: check-images fab bom docs 3d enclosure ## Build all outputs into output/
	@echo "$(PRODUCT): build complete, outputs in $(OUT)/"

fab: check-images ## Gerbers, drill and position files -> output/fab/
	@mkdir -p $(OUT)/fab/gerbers $(OUT)/fab/drill
	$(KICAD) pcb export gerbers --layers $(GERBER_LAYERS) \
		-o $(OUT)/fab/gerbers/ $(PCB)
	$(KICAD) pcb export drill --format excellon --generate-map --map-format pdf \
		-o $(OUT)/fab/drill/ $(PCB)
	$(KICAD) pcb export pos --format csv --units mm --side both \
		-o $(OUT)/fab/$(PRODUCT)-pos.csv $(PCB)

bom: check-images ## Bill of materials CSV -> output/bom/
	@mkdir -p $(OUT)/bom
	$(KICAD) sch export bom -o $(OUT)/bom/$(PRODUCT)-bom.csv $(SCH)

docs: check-images ## Schematic PDF -> output/docs/
	@mkdir -p $(OUT)/docs
	$(KICAD) sch export pdf -o $(OUT)/docs/$(PRODUCT)-schematic.pdf $(SCH)

3d: check-images ## Board STEP (origin = lower-left corner) -> output/3d/
	@mkdir -p $(OUT)/3d
	$(KICAD) pcb export step --drill-origin --subst-models --force \
		-o $(OUT)/3d/$(PRODUCT).step $(PCB)

enclosure: check-images 3d ## Fit check + base/lid STEP and STL -> output/enclosure/
	@mkdir -p $(OUT)/enclosure
	$(FREECAD) enclosure/export.py

enclosure-model: check-images ## Regenerate the enclosure FCStd from generate.py
	$(FREECAD) enclosure/generate.py $(FCSTD)

clean: ## Remove output/
	rm -rf $(OUT) enclosure/__pycache__

version: ## Print the project version (from VERSION, if present)
	@if [ -f VERSION ]; then cat VERSION; else echo "$(PRODUCT): no VERSION file"; fi

help: ## Show this help
	@printf '\n  \033[1m%s\033[0m\n' '$(PRODUCT)-Hardware-Reference-Design'
	@printf '  Usage: make <target>\n'
	@printf '\n'
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z0-9_.\/-]+:.*?## / { printf "    \033[36m%-24s\033[0m %s\n", $$1, $$2 }' $(MAKEFILE_LIST)
	@printf '  Pinned: KiCad $(KICAD_VERSION) ($(KICAD_IMAGE)), FreeCAD $(FREECAD_VERSION) ($(FREECAD_IMAGE))\n'
	@printf '\n'
