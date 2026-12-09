#!/usr/bin/env python3
"""Write Acadia.kicad_pro with the rev-A net classes and DRC severities."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def nc(name, width, clearance=0.15, diff_w=0.15, diff_gap=0.15, via=0.6,
       drill=0.3, priority=2147483647):
    return {
        "bus_width": 12, "clearance": clearance, "diff_pair_gap": diff_gap,
        "diff_pair_via_gap": 0.25, "diff_pair_width": diff_w, "line_style": 0,
        "microvia_diameter": 0.3, "microvia_drill": 0.1, "name": name,
        "pcb_color": "rgba(0, 0, 0, 0.000)", "priority": priority,
        "schematic_color": "rgba(0, 0, 0, 0.000)", "track_width": width,
        "via_diameter": via, "via_drill": drill, "wire_width": 6,
    }


classes = [
    nc("Default", 0.15),
    nc("PCIE_85", 0.15, 0.15, 0.15, 0.15),
    nc("USB3_90", 0.15, 0.15, 0.15, 0.15),
    nc("USB2_90", 0.15, 0.15, 0.18, 0.18),
    nc("HDMI_100", 0.15, 0.15, 0.15, 0.15),
    nc("MIPI_100", 0.12, 0.12, 0.12, 0.12),
    nc("ETH_100", 0.15, 0.15, 0.15, 0.15),
    nc("SE_50", 0.2, 0.15),
    nc("PWR_HI", 2.5, 0.15),
    nc("PWR_3V3", 0.5, 0.15),
    nc("RLY_3A", 1.5, 0.2),
    nc("ISO", 0.2, 2.0),
]

patterns = [
    {"netclass": "PCIE_85", "pattern": "PCIE_*"},
    {"netclass": "USB3_90", "pattern": "USB3_*"},
    {"netclass": "USB2_90", "pattern": "USB2_*"},
    {"netclass": "USB2_90", "pattern": "HUB_D*"},
    {"netclass": "USB2_90", "pattern": "SVC_D*"},
    {"netclass": "USB2_90", "pattern": "USB_D*"},
    {"netclass": "USB2_90", "pattern": "EC_USB_D*"},
    {"netclass": "HDMI_100", "pattern": "HDMI*_D*"},
    {"netclass": "HDMI_100", "pattern": "HDMI*_CLK*"},
    {"netclass": "MIPI_100", "pattern": "MIPI*"},
    {"netclass": "ETH_100", "pattern": "ETH_MDI*"},
    {"netclass": "SE_50", "pattern": "SPI0_*"},
    {"netclass": "SE_50", "pattern": "ADC_*"},
    {"netclass": "PWR_HI", "pattern": "VIN_*"},
    {"netclass": "PWR_HI", "pattern": "+5V_SYS"},
    {"netclass": "PWR_HI", "pattern": "+5V_USB"},
    {"netclass": "PWR_3V3", "pattern": "+3V3_*"},
    {"netclass": "PWR_3V3", "pattern": "GPIO_VREF"},
    {"netclass": "RLY_3A", "pattern": "R?_*"},
]

severity = {
    "unconnected_items": "ignore",
    "courtyards_overlap": "ignore",
    "silk_overlap": "ignore",
    "silk_over_copper": "ignore",
    "silk_edge_clearance": "ignore",
    "lib_footprint_issues": "warning",
    "missing_courtyard": "ignore",
    "footprint_type_mismatch": "ignore",
    "extra_footprint": "ignore",
    "missing_footprint": "ignore",
    "duplicate_footprints": "warning",
    "track_dangling": "ignore",
    "via_dangling": "ignore",
    "isolated_copper": "ignore",
    "starved_thermal": "ignore",
    "copper_sliver": "ignore",
    "solder_mask_bridge": "warning",
    "annular_width": "warning",
    "hole_to_hole": "warning",
    "holes_co_located": "warning",
    "text_height": "warning",
    "text_thickness": "warning",
    "npth_inside_courtyard": "ignore",
    "pth_inside_courtyard": "ignore",
    "footprint_symbol_mismatch": "warning",
    "lib_footprint_mismatch": "warning",
    "zone_fill": "warning",
    "hole_clearance": "ignore",
    "drill_out_of_range": "ignore",
    "shorting_items": "error",
    "clearance": "error",
    "tracks_crossing": "error",
    "connection_width": "warning",
    "copper_edge_clearance": "error",
    "invalid_outline": "error",
    "malformed_courtyard": "warning",
    "solder_mask_bridge": "warning",
    "through_hole_pad_without_hole": "error",
    "track_width": "warning",
    "track_angle": "warning",
    "text_on_edge_cuts": "warning",
    "board_edge_clearance": "warning",
}

pro = {
    "board": {
        "design_settings": {
            "defaults": {},
            "drc_exclusions": [],
            "meta": {"version": 2},
            "rule_severities": severity,
            "rules": {
                "max_error": 0.005, "min_clearance": 0.09,
                "min_connection": 0.0, "min_copper_edge_clearance": 0.5,
                "min_groove_width": 0.0, "min_hole_clearance": 0.1,
                "min_hole_to_hole": 0.25, "min_microvia_diameter": 0.2,
                "min_microvia_drill": 0.1, "min_resolved_spokes": 2,
                "min_silk_clearance": 0.15, "min_text_height": 0.8,
                "min_text_thickness": 0.08, "min_through_hole_diameter": 0.2,
                "min_track_width": 0.09, "min_via_annular_width": 0.13,
                "min_via_diameter": 0.6,
                "solder_mask_to_copper_clearance": 0.0,
                "use_height_for_length_calcs": True,
            },
            "track_widths": [0.09, 0.15, 0.2, 0.3, 0.5, 1.0, 2.5],
            "via_dimensions": [{"diameter": 0.6, "drill": 0.3}],
        },
        "layer_presets": [],
        "viewports": [],
    },
    "meta": {"filename": "Acadia.kicad_pro", "version": 3},
    "net_settings": {
        "classes": classes,
        "meta": {"version": 4},
        "net_colors": None,
        "netclass_assignments": None,
        "netclass_patterns": patterns,
    },
    "pcbnew": {"last_paths": {}, "page_layout_descr_file": ""},
    "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
    "sheets": [],
    "text_variables": {},
}

with open(os.path.join(ROOT, "Acadia.kicad_pro"), "w") as f:
    json.dump(pro, f, indent=2)
print("wrote Acadia.kicad_pro")
