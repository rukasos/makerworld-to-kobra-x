# /// script
# requires-python = ">=3.12"
# dependencies = []
#
# [tool.orcaslicer.plugin]
# name = "MakerWorld to Anycubic Converter"
# description = "Convert MakerWorld / Bambu Studio .3mf projects to Anycubic printers (Kobra X, Kobra S1/Max, Kobra 3/V2/Max, Kobra 2, etc.) in OrcaSlicer 2.5+, preserving creator print settings, supports, infill, and multi-color painting."
# author = "rukasos"
# version = "1.1.4"
# ///
"""
MakerWorld to Anycubic Converter plugin for OrcaSlicer 2.5.0+.

Converts .3mf project files (Bambu Lab A1 / A1 Mini / P1S / X1C / Prusa) to any
Anycubic printer profile (Kobra X, Kobra S1 / S1 Max, Kobra 3 / V2 / Max / Max V2,
Kobra 2 series, and classic Anycubic printers) while keeping the original creator's
print settings (layer height, walls, infill, supports, seam, multi-color painting,
and filament colors/types).
"""

import base64
import copy
import glob
import html as _html
import io
import json
import math
import xml.etree.ElementTree as ET
import os
import re
import zipfile
import tempfile
import shutil
from pathlib import Path

import orca

PLUGIN_VERSION = "1.1.4"
ORCA_CLIENT_VERSION = "02.08.01.55"
ORCA_VERSION = "2.5.2"
ORCA_MACHINE_SYSTEM = "Anycubic Kobra X 0.4 nozzle"
ORCA_MACHINE_CLOUD = "Anycubic Kobra X 0.4 nozzle - Anycubic Cloud"

STOCK_KOBRA_X_MACHINE = json.loads("{\n    \"printer_model\": \"Anycubic Kobra X\",\n    \"printer_structure\": \"i3\",\n    \"printer_technology\": \"FFF\",\n    \"printer_variant\": \"0.4\",\n    \"printable_area\": [\n        \"0x0\",\n        \"260x0\",\n        \"260x260\",\n        \"0x260\"\n    ],\n    \"printable_height\": \"260\",\n    \"gcode_flavor\": \"klipper\",\n    \"curr_bed_type\": \"Textured PEI Plate\",\n    \"machine_max_acceleration_extruding\": [\n        \"10000\",\n        \"6500\"\n    ],\n    \"machine_max_acceleration_retracting\": [\n        \"6500\",\n        \"6500\"\n    ],\n    \"machine_max_acceleration_travel\": [\n        \"10000\",\n        \"10000\"\n    ],\n    \"machine_max_acceleration_x\": [\n        \"10000\",\n        \"10000\"\n    ],\n    \"machine_max_acceleration_y\": [\n        \"10000\",\n        \"10000\"\n    ],\n    \"machine_max_acceleration_z\": [\n        \"1000\",\n        \"1000\"\n    ],\n    \"machine_max_acceleration_e\": [\n        \"6500\",\n        \"6500\"\n    ],\n    \"machine_max_speed_x\": [\n        \"450\",\n        \"450\"\n    ],\n    \"machine_max_speed_y\": [\n        \"450\",\n        \"450\"\n    ],\n    \"machine_max_speed_z\": [\n        \"12\",\n        \"12\"\n    ],\n    \"machine_max_speed_e\": [\n        \"250\",\n        \"250\"\n    ],\n    \"machine_max_jerk_x\": [\n        \"20\",\n        \"20\"\n    ],\n    \"machine_max_jerk_y\": [\n        \"20\",\n        \"20\"\n    ],\n    \"machine_max_jerk_z\": [\n        \"20\",\n        \"20\"\n    ],\n    \"machine_max_jerk_e\": [\n        \"1\",\n        \"1\"\n    ],\n    \"auxiliary_fan\": \"0\",\n    \"nozzle_type\": [\n        \"hardened_steel\"\n    ],\n    \"nozzle_volume\": [\n        \"79\"\n    ],\n    \"nozzle_height\": \"4\",\n    \"nozzle_hrc\": \"0\",\n    \"retraction_length\": [\n        \"0.8\"\n    ],\n    \"retraction_speed\": [\n        \"30\"\n    ],\n    \"deretraction_speed\": [\n        \"30\"\n    ],\n    \"z_hop\": [\n        \"0.4\"\n    ],\n    \"z_hop_types\": [\n        \"Slope Lift\"\n    ],\n    \"machine_start_gcode\": \"G9111 bedTemp=[first_layer_bed_temperature] extruderTemp=[first_layer_temperature[initial_tool]]\\nM117\\n; print_bed_min = {print_bed_min[0]},{print_bed_min[1]}\\n; print_bed_max = {print_bed_max[0]},{print_bed_max[1]}\\n; print_bed_size = {print_bed_size[0]},{print_bed_size[1]}\\n; first_layer_print_min = {first_layer_print_min[0]},{first_layer_print_min[1]}\\n; first_layer_print_max = {first_layer_print_max[0]},{first_layer_print_max[1]}\\n; first_layer_print_size = {first_layer_print_size[0]},{first_layer_print_size[1]}\",\n    \"machine_end_gcode\": \"M400\\nM140 S0 ; turn off heatbed\\nM104 S0 ; turn off temperature\\nM107;turn off fan\\nM84; disable motors\\n; disable stepper motors\",\n    \"machine_pause_gcode\": \"M600\",\n    \"change_filament_gcode\": \"; FLUSH_START\\n;@2026-04-03 17:46:45 3+n\u6362\u6599gcode\uff0c\u5305\u62ec7=3+4\uff0c19=3+4\u00d74\\n;_GP_INLINE_ESTIMATED_PRINTING_TIME_PLACEHOLDER\\n;;; SET_VELOCITY_LIMIT VELOCITY=350 ACCEL=10000\\n;;; G1 E-2 F4800\\n;;; G1 Z{toolchange_z+0.6} F1800\\n;;; M106 S0\\n;;; G1 X265 F21000\\n;;; M400 P370\\n;;; G1 X277.5 F600\\n;;; G1 E-2 F300\\n;;; M400 P361\\n;;; G1 Z{toolchange_z+3} F1200\\n;;; G1 X0 F21000\\n;;; G1 X-17.5 F5250\\n;;; M400 P1569\\n\\n{local minimal_extrude_ = 5.0}\\n{if one_of(filament_type[current_extruder], \\\"TPU\\\", \\\"PVA\\\")}\\n{local minimal_extrude_ = 8.0}\\n{endif}\\n;;; G1 E{minimal_extrude_} F300\\n;;; G1 E-33 F600\\n\\n{ local curr_t = current_extruder; local next_t = next_extruder;}\\n{ local tab_step_time_   = (0, 850, 1350, 850, 850, 0, 1350, 1350, 1350, 1350, 0, 850, 850, 1350, 850, 0)};\\n{ if (0 <= curr_t && curr_t < 3) then local step_from_=curr_t else local step_from_=3 endif}; from {step_from_}\\n{ if (0 <= next_t && next_t < 3) then local step_into_=next_t else local step_into_=3 endif}; from {step_into_}\\n;;; M400 P{tab_step_time_[step_from_ * 4 + step_into_]}\\n\\n\\nT[next_extruder]\\n\\n;;; G1 E8 F300\\n;;; M400 P3643\\n;;; G1 E13 F1200\\n;;; M400 P1000\\n\\n{local flush_length_= flush_length}\\n{local loops_=max(1,int((flush_length_-70+150) / 150))}\\n{local extrude_length_=flush_length_ / loops_}\\n{local EXTRUDE_SPEED_ = 5 * 60}\\n{local UNWIND_SPEED_ = 20 *60}\\n{local index_ = 0}\\n\\n{ if (loops_ > 0)  }\\n{ local loops_ = loops_ - 1}\\n{ local index_ = index_ + 1}\\n; {index_} + {loops_}\\n;;; M106 S0\\n;;; M400 P1000\\n;;; G1 E{extrude_length_*0.18} F{EXTRUDE_SPEED_}\\n;;; G1 E{extrude_length_*0.02} F{EXTRUDE_SPEED_}\\n;;; G1 E{extrude_length_*0.18} F{EXTRUDE_SPEED_}\\n;;; G1 E{extrude_length_*0.02} F{EXTRUDE_SPEED_}\\n;;; G1 E{extrude_length_*0.18} F{EXTRUDE_SPEED_}\\n;;; G1 E{extrude_length_*0.02} F{EXTRUDE_SPEED_}\\n;;; G1 E{extrude_length_*0.18} F{EXTRUDE_SPEED_}\\n;;; G1 E{extrude_length_*0.02} F{EXTRUDE_SPEED_}\\n;;; G1 E{extrude_length_*0.18} F{EXTRUDE_SPEED_}\\n;;; G1 E{extrude_length_*0.02} F{EXTRUDE_SPEED_}\\n;;; M400 P{extrude_length_/0.03}\\n;;; G1 E0.000001\\n;;; M106 S255\\n;;; M400 P2005\\n;;; G1 E-2 F{UNWIND_SPEED_}\\n;;; M400 P414\\n{endif}\\n{ if (loops_ > 0)  }\\n{ loops_ = loops_ - 1}\\n{ index_ = index_ + 1}\\n; {index_} + {loops_}\\n;;; M106 S0\\n;;; M400 P1000\\n;;; G1 E{extrude_length_*0.18} F{EXTRUDE_SPEED_}\\n;;; G1 E{extrude_length_*0.02} F{EXTRUDE_SPEED_}\\n;;; G1 E{extrude_length_*0.18} F{EXTRUDE_SPEED_}\\n;;; G1 E{extrude_length_*0.02} F{EXTRUDE_SPEED_}\\n;;; G1 E{extrude_length_*0.18} F{EXTRUDE_SPEED_}\\n;;; G1 E{extrude_length_*0.02} F{EXTRUDE_SPEED_}\\n;;; G1 E{extrude_length_*0.18} F{EXTRUDE_SPEED_}\\n;;; G1 E{extrude_length_*0.02} F{EXTRUDE_SPEED_}\\n;;; G1 E{extrude_length_*0.18} F{EXTRUDE_SPEED_}\\n;;; G1 E{extrude_length_*0.02} F{EXTRUDE_SPEED_}\\n;;; M400 P{extrude_length_/0.03}\\n;;; M106 S255\\n;;; M400 P2005\\n;;; G1 E-2 F{UNWIND_SPEED_}\\n;;; M400 P414\\n{endif}\\n{ if (loops_ > 0)  }\\n{ loops_ = loops_ - 1}\\n{ index_ = index_ + 1}\\n; {index_} + {loops_}\\n;;; M106 S0\\n;;; M400 P1000\\n;;; G1 E{extrude_length_*0.18} F{EXTRUDE_SPEED_}\\n;;; G1 E{extrude_length_*0.02} F{EXTRUDE_SPEED_}\\n;;; G1 E{extrude_length_*0.18} F{EXTRUDE_SPEED_}\\n;;; G1 E{extrude_length_*0.02} F{EXTRUDE_SPEED_}\\n;;; G1 E{extrude_length_*0.18} F{EXTRUDE_SPEED_}\\n;;; G1 E{extrude_length_*0.02} F{EXTRUDE_SPEED_}\\n;;; G1 E{extrude_length_*0.18} F{EXTRUDE_SPEED_}\\n;;; G1 E{extrude_length_*0.02} F{EXTRUDE_SPEED_}\\n;;; G1 E{extrude_length_*0.18} F{EXTRUDE_SPEED_}\\n;;; G1 E{extrude_length_*0.02} F{EXTRUDE_SPEED_}\\n;;; M400 P{extrude_length_/0.03}\\n;;; M106 S255\\n;;; M400 P2005\\n;;; G1 E-2 F{UNWIND_SPEED_}\\n;;; M400 P414\\n{endif}\\n\\n; G1 X{x_after_toolchange} Y{y_after_toolchange} F12000\\n; G1 Z{toolchange_z} F1200\\n;;; G1 E2 F1800\\n; SET_VELOCITY_LIMIT VELOCITY=450 ACCEL=10000\\n;;; M400 P0\\n;_GP_INLINE_ESTIMATED_PRINTING_TIME_PLACEHOLDER\\n; FLUSH_END\",\n    \"layer_change_gcode\": \"; AFTER_LAYER_CHANGE [layer_num] @ [layer_z]mm\",\n    \"before_layer_change_gcode\": \"\",\n    \"default_print_profile\": \"0.20mm Standard @Anycubic Kobra X 0.4 nozzle;0.08mm Standard @Anycubic Kobra X 0.4 nozzle\",\n    \"default_filament_profile\": [\n        \"Anycubic PLA @Anycubic Kobra X 0.4 nozzle\",\n        \"Anycubic ABS @Anycubic Kobra X 0.4 nozzle\",\n        \"Anycubic ASA @Anycubic Kobra X 0.4 nozzle\",\n        \"Anycubic PETG @Anycubic Kobra X 0.4 nozzle\",\n        \"Anycubic PLA+ @Anycubic Kobra X 0.4 nozzle\",\n        \"Anycubic PLA Glow @Anycubic Kobra X 0.4 nozzle\",\n        \"Anycubic PLA High Speed @Anycubic Kobra X 0.4 nozzle\",\n        \"Anycubic PLA Matte @Anycubic Kobra X 0.4 nozzle\",\n        \"Anycubic PLA Silk @Anycubic Kobra X 0.4 nozzle\",\n        \"Anycubic PVA @Anycubic Kobra X 0.4 nozzle\",\n        \"Anycubic TPU 95A @Anycubic Kobra X 0.4 nozzle\",\n        \"Anycubic TPU for ACE @Anycubic Kobra X 0.4 nozzle\",\n        \"Generic PETG @Anycubic Kobra X 0.4 nozzle\"\n    ],\n    \"extruder_clearance_height_to_lid\": \"250\",\n    \"extruder_clearance_height_to_rod\": \"30\",\n    \"extruder_clearance_radius\": \"65\",\n    \"extruder_colour\": [\n        \"FF4D4F\"\n    ],\n    \"extruder_offset\": [\n        \"0x0\"\n    ],\n    \"purge_in_prime_tower\": \"0\",\n    \"enable_filament_ramming\": \"0\",\n    \"single_extruder_multi_material\": \"1\",\n    \"support_multi_bed_types\": \"1\",\n    \"thumbnails\": \"230x110/PNG\",\n    \"thumbnails_format\": \"PNG\",\n    \"best_object_pos\": \"0.5,0.5\",\n    \"bed_exclude_area\": [],\n    \"bed_mesh_max\": \"0,0\",\n    \"bed_mesh_min\": \"0,0\",\n    \"bed_mesh_probe_distance\": \"0,0\"\n}")

STOCK_FILAMENT_MAP = {
    "PLA": "Anycubic PLA @Anycubic Kobra X 0.4 nozzle",
    "PLA+": "Anycubic PLA+ @Anycubic Kobra X 0.4 nozzle",
    "PETG": "Anycubic PETG @Anycubic Kobra X 0.4 nozzle",
    "TPU": "Anycubic TPU 95A @Anycubic Kobra X 0.4 nozzle",
    "ABS": "Anycubic ABS @Anycubic Kobra X 0.4 nozzle",
    "ASA": "Anycubic ASA @Anycubic Kobra X 0.4 nozzle",
    "PVA": "Anycubic PVA @Anycubic Kobra X 0.4 nozzle",
}


def _rect_area(w: int, h: int):
    return ["0x0", f"{w}x0", f"{w}x{h}", f"0x{h}"]


def _build_machine_spec(**ov):
    base = copy.deepcopy(STOCK_KOBRA_X_MACHINE)
    base.update(ov)
    return base


def _std_filaments(printer_id: str, has_pla_plus=True, has_petg=True, tpu_name="Anycubic TPU", has_abs=True, has_asa=True, has_pva=False):
    return {
        "PLA": f"Anycubic PLA @{printer_id}",
        "PLA+": f"Anycubic PLA+ @{printer_id}" if has_pla_plus else "Generic PLA @Anycubic",
        "PETG": f"Anycubic PETG @{printer_id}" if has_petg else "Generic PETG @Anycubic",
        "TPU": f"{tpu_name} @{printer_id}" if tpu_name else "Generic TPU @Anycubic",
        "ABS": f"Anycubic ABS @{printer_id}" if has_abs else "Generic ABS @Anycubic",
        "ASA": f"Anycubic ASA @{printer_id}" if has_asa else "Generic ASA @Anycubic",
        "PVA": f"Anycubic PVA @{printer_id}" if has_pva else "Generic PVA @Anycubic",
    }


def _generic_filaments():
    return {
        "PLA": "Generic PLA @Anycubic",
        "PLA+": "Generic PLA @Anycubic",
        "PETG": "Generic PETG @Anycubic",
        "TPU": "Generic TPU @Anycubic",
        "ABS": "Generic ABS @Anycubic",
        "ASA": "Generic ASA @Anycubic",
        "PVA": "Generic PVA @Anycubic",
    }


# Verified OrcaSlicer 2.5+ Anycubic 0.4 nozzle system printer catalog
ANYCUBIC_PRINTERS = {
    "Anycubic Kobra X 0.4 nozzle": {
        "label": "Anycubic Kobra X (260×260×260 · ACE Pro)",
        "slug": "kobra_x",
        "group": "ace",
        "machine": copy.deepcopy(STOCK_KOBRA_X_MACHINE),
        "processes": [
            (0.08, "0.08mm Standard @Anycubic Kobra X"),
            (0.12, "0.12mm Standard @Anycubic Kobra X"),
            (0.16, "0.16mm Standard @Anycubic Kobra X"),
            (0.20, "0.20mm Standard @Anycubic Kobra X"),
            (0.24, "0.24mm Standard @Anycubic Kobra X"),
            (0.28, "0.28mm Standard @Anycubic Kobra X"),
        ],
        "filaments": dict(STOCK_FILAMENT_MAP),
    },
    "Anycubic Kobra S1 0.4 nozzle": {
        "label": "Anycubic Kobra S1 (250×250×250 · CoreXY · ACE Pro)",
        "slug": "kobra_s1",
        "group": "ace",
        "machine": _build_machine_spec(
            printer_model="Anycubic Kobra S1",
            printer_structure="corexy",
            printable_area=_rect_area(250, 250),
            printable_height="250",
            auxiliary_fan="1",
            nozzle_type=["brass"],
            nozzle_volume=["71.6"],
            machine_max_acceleration_extruding=["20000", "20000"],
            machine_max_acceleration_retracting=["5000", "5000"],
            machine_max_acceleration_travel=["20000", "20000"],
            machine_max_acceleration_x=["10000", "10000"],
            machine_max_acceleration_y=["10000", "10000"],
            machine_max_acceleration_z=["500", "500"],
            machine_max_acceleration_e=["5000", "5000"],
            machine_max_speed_x=["600", "600"],
            machine_max_speed_y=["600", "600"],
            machine_max_speed_z=["15", "15"],
            machine_max_speed_e=["80", "80"],
            machine_max_jerk_x=["9", "9"],
            machine_max_jerk_y=["9", "9"],
            machine_max_jerk_z=["3", "3"],
            machine_max_jerk_e=["2.5", "2.5"],
            retraction_length=["0.8"],
            retraction_speed=["40"],
            deretraction_speed=["0"],
            z_hop=["0.4"],
            z_hop_types=["Slope Lift"],
            support_multi_bed_types="0",
            extruder_clearance_height_to_lid="240",
            extruder_clearance_height_to_rod="48",
            extruder_clearance_radius="60",
            extruder_colour=["#FF4D4F"],
            before_layer_change_gcode="; BEFORE_LAYER_CHANGE [layer_num] @ [layer_z]mm",
            layer_change_gcode="; AFTER_LAYER_CHANGE [layer_num] @ [layer_z]mm",
            machine_pause_gcode="M601",
            machine_start_gcode="G9111 bedTemp=[first_layer_bed_temperature] extruderTemp=[first_layer_temperature[initial_tool]]\nM117",
            machine_end_gcode="G92 E0\nG1 E-2 F3000\n{if max_layer_z < max_print_height-1}G1 Z{z_offset+min(max_layer_z+2, max_print_height)} F900 ; Move print head further up{endif} \nG1 F12000; present print\nG1 X44;  throw_position_x\nG1 Y270; throw_position_y\nM140 S0 ; turn off heatbed\nM104 S0 ; turn off temperature\nM106 P1 S0 ; turn off fan\nM106 P2 S0\nM106 P3 S0\nM84; disable motors                  \n; disable stepper motors",
            change_filament_gcode="; FLUSH_START\n;;; M400 P0\nT[next_extruder] ; change extruder\n; 1\n;;; G90\n;;; G1 Z{toolchange_z+2} F480\n;;; G1 X261 Y25 F12000\n;;; G1 Y1 F600\n;;; M400 P2730\n;;; G1 Y25 F3000\n;;; M400 P76250\n;;; M400 P35780\n; 2.1\n;;; G90\n;;; G1 Z{toolchange_z+2} F480\n;;; G1 X47 Y230 F12000\n;;; M400 P0\n; 2.2\n;;; G1 X47 Y276 F600\n;;; G1 X47 Y230 F12000\n;;; G1 X47 Y276 F600\n;;; G1 X47 Y230 F12000\n; 3.1\n;;; G1 F36000\n;;; G1 Y250\n;;; G1 F8000\n;;; G1 X81\n;;; G1 Y273\n; 3.2\n;;; G1 F8000\n;;; G1 X96\n;;; G1 X81\n;;; G1 F8000\n;;; G1 X96\n;;; G1 X81\n;;; G1 F8000\n;;; G1 X96\n;;; G1 X81\n;;; G1 X96\n;;; G1 X81\n;;; G1 X96\n;;; G1 X81\n;;; G1 X96\n;;; G1 X81\n; 3.3\n;;; G1 X72\n;;; G1 X77\n;;; G1 Z{toolchange_z}\n;;; M400 P0\n; FLUSH_END",
            default_print_profile="0.20mm Standard @Anycubic Kobra S1 0.4 nozzle",
            default_filament_profile=["Anycubic PLA @Anycubic Kobra S1 0.4 nozzle"],
        ),
        "processes": [(0.20, "0.20mm Standard @Anycubic Kobra S1 0.4 nozzle")],
        "filaments": _std_filaments("Anycubic Kobra S1 0.4 nozzle"),
    },
    "Anycubic Kobra S1 Max 0.4 nozzle": {
        "label": "Anycubic Kobra S1 Max (350×350×350 · CoreXY · ACE Pro)",
        "slug": "kobra_s1_max",
        "group": "ace",
        "machine": _build_machine_spec(
            printer_model="Anycubic Kobra S1 Max",
            printer_structure="corexy",
            printable_area=_rect_area(350, 350),
            printable_height="350",
            auxiliary_fan="1",
            nozzle_type=["hardened_steel"],
            nozzle_volume=["107"],
            machine_max_acceleration_extruding=["20000", "20000"],
            machine_max_acceleration_retracting=["5000", "5000"],
            machine_max_acceleration_travel=["20000", "20000"],
            machine_max_acceleration_x=["20000", "20000"],
            machine_max_acceleration_y=["20000", "20000"],
            machine_max_acceleration_z=["400", "400"],
            machine_max_acceleration_e=["5000", "5000"],
            machine_max_speed_x=["600", "300"],
            machine_max_speed_y=["600", "300"],
            machine_max_speed_z=["10", "5"],
            machine_max_speed_e=["80", "40"],
            machine_max_jerk_x=["15", "15"],
            machine_max_jerk_y=["15", "15"],
            machine_max_jerk_z=["1", "1"],
            machine_max_jerk_e=["1", "1"],
            retraction_length=["0.4"],
            retraction_speed=["30"],
            deretraction_speed=["0"],
            z_hop=["0.4"],
            z_hop_types=["Slope Lift"],
            extruder_clearance_height_to_lid="340",
            extruder_clearance_height_to_rod="30",
            extruder_clearance_radius="55",
            before_layer_change_gcode="{if layer_num==0} ; PURGE LINE\nM204 P500\nSET_VELOCITY_LIMIT SQUARE_CORNER_VELOCITY=9\nG1 Z0.75 F900 ; for object exclusion\nG1 X135 Y352 F18000\nG1 Z.25 F900\nG1 E0.8 F2400\nG1 E0.6 F2400\nG1 F3000\nG1 X205 Y352 E3.72454\nG1 X205 Y352.45 E.0252\nG1 X135 Y352.45 E3.72454\nG1 X135 Y352.02 E.02305\nG1 Z0.5 F600\n{endif}\n",
            layer_change_gcode="; AFTER_LAYER_CHANGE [layer_num] @ [layer_z]mm",
            machine_start_gcode="G9111 bedTemp=[first_layer_bed_temperature] extruderTemp=[first_layer_temperature[initial_tool]]\nM117\n; print_bed_min = {print_bed_min[0]},{print_bed_min[1]}\n; print_bed_max = {print_bed_max[0]},{print_bed_max[1]}\n; print_bed_size = {print_bed_size[0]},{print_bed_size[1]}\n; first_layer_print_min = {first_layer_print_min[0]},{first_layer_print_min[1]}\n; first_layer_print_max = {first_layer_print_max[0]},{first_layer_print_max[1]}\n; first_layer_print_size = {first_layer_print_size[0]},{first_layer_print_size[1]}\n; first_layer_fan_speed = 2, {int(additional_cooling_fan_speed[initial_tool] * 255 / 100)}",
            machine_end_gcode="M400\nM140 S0 ; turn off heatbed\nM104 S0 ; turn off temperature\nM141 S0 ; turn off box temperature\nM106 P1 S0 ; turn off fan\nM106 P2 S0\nM106 P3 S0\nM84; disable motors                  \n; disable stepper motors",
            change_filament_gcode="; FLUSH_START\n;@2026-04-03 S1M\n;;; M400 P0\n;_GP_INLINE_ESTIMATED_PRINTING_TIME_PLACEHOLDER\n{local flush_length_= flush_length}\n{local loops_=max(1,int((flush_length_+89.9) / 90))}\n{local extrude_length_=flush_length_ / loops_}\n{local time_flush_=int(extrude_length_ * loops_ * 300)}\n;;; M400 P{time_flush_} ; ={flush_length_}*300\n\n; retract and z hop\n; G1 E-0.4 F2400\n; G1 Z{toolchange_z+0.6} F600\n\n; MOVE_TO_IMPACT_POSITION\n;;; G1 X352 Y23 F18000\n;;; G1 X356.5 F6000\n;;; M400\n\n; cut filament\n;;; G1 Y13\n;;; G1 Y23 F600\n;;; M400 P76250\n;;; M400 P35780\n\nT[next_extruder] ; change extruder\n\n; MOVE_TO_PRE_SWEEP_POSITION_SAFE\n;;; G1 Y0 F12000\n;;; G1 X0 F12000\n\n; MOVE_TO_PRE_SWEEP_POSITION\n;;; G1 Y375 F12000\n;;; G1 X105 F12000\n;;; M400\n\n; MOVE_TO_SWEEP_POSITION\n;;; G1 X87 F6000\n;;; G1 Y375 F12000\n;;; M400\n\n; EXIT_THROW_POSITION\n;;; G1 Z{toolchange_z+2.1} F6000\n;;; G1 X105 F12000\n;;; G1 Y352 F12000\n;;; G1 Z{toolchange_z} F600\n;;; G1 E0.4 F2400\n;;; M400\n;_GP_INLINE_ESTIMATED_PRINTING_TIME_PLACEHOLDER\n; FLUSH_END\n",
            default_print_profile="0.20mm Standard @Anycubic Kobra S1 Max 0.4 nozzle",
            default_filament_profile=["Anycubic PLA @Anycubic Kobra S1 Max 0.4 nozzle"],
        ),
        "processes": [
            (0.08, "0.08mm Standard @Anycubic Kobra S1 Max 0.4 nozzle"),
            (0.12, "0.12mm Standard @Anycubic Kobra S1 Max 0.4 nozzle"),
            (0.16, "0.16mm Standard @Anycubic Kobra S1 Max 0.4 nozzle"),
            (0.20, "0.20mm Standard @Anycubic Kobra S1 Max 0.4 nozzle"),
            (0.24, "0.24mm Standard @Anycubic Kobra S1 Max 0.4 nozzle"),
            (0.28, "0.28mm Standard @Anycubic Kobra S1 Max 0.4 nozzle"),
        ],
        "filaments": _std_filaments("Anycubic Kobra S1 Max 0.4 nozzle", tpu_name="Anycubic TPU 95A", has_pva=True),
    },
    "Anycubic Kobra 3 0.4 nozzle": {
        "label": "Anycubic Kobra 3 (255×255×260 · ACE Pro)",
        "slug": "kobra_3",
        "group": "ace",
        "machine": _build_machine_spec(
            printer_model="Anycubic Kobra 3",
            printer_structure="i3",
            printable_area=_rect_area(255, 255),
            printable_height="260",
            bed_exclude_area=["0x0", "255x0", "255x255", "0x255", "0x0", "2x2", "2x253", "253x253", "253x2", "2x2"],
            nozzle_type=["brass"],
            nozzle_volume=["58.7795"],
            machine_max_acceleration_extruding=["20000", "20000"],
            machine_max_acceleration_retracting=["20000", "20000"],
            machine_max_acceleration_travel=["20000", "20000"],
            machine_max_acceleration_x=["15000", "15000"],
            machine_max_acceleration_y=["15000", "15000"],
            machine_max_acceleration_z=["5000", "5000"],
            machine_max_acceleration_e=["20000", "20000"],
            machine_max_speed_x=["600", "600"],
            machine_max_speed_y=["600", "600"],
            machine_max_speed_z=["10", "10"],
            machine_max_speed_e=["80", "80"],
            machine_max_jerk_z=["5", "5"],
            machine_max_jerk_e=["10", "10"],
            retraction_length=["1"],
            retraction_speed=["60"],
            deretraction_speed=["60"],
            z_hop=["0.4"],
            z_hop_types=["Auto Lift"],
            support_multi_bed_types="0",
            extruder_clearance_height_to_lid="200",
            extruder_clearance_radius="130",
            extruder_colour=["#FF4D4F"],
            before_layer_change_gcode="; BEFORE_LAYER_CHANGE [layer_num] @ [layer_z]mm",
            layer_change_gcode="; AFTER_LAYER_CHANGE [layer_num] @ [layer_z]mm",
            machine_pause_gcode="M601",
            machine_start_gcode="G9111 bedTemp=[first_layer_bed_temperature] extruderTemp=[first_layer_temperature[initial_tool]]\nM117\nM900 K0.051",
            machine_end_gcode="M400\nG92 E0 ; zero the extruder\nG1 E-2 F3600\n{if max_layer_z < max_print_height-1}G1 Z{max_layer_z+2} F900 ; Move print head further up{endif}\nG1 X250 Y220 F12000 ; present print\nM140 S0 ; turn off heatbed\nM104 S0 ; turn off temperature\nM107;turn off fan\nM84; disable stepper motors",
            change_filament_gcode="",
            default_print_profile="0.16mm Optimal @Anycubic Kobra 3 0.4 nozzle",
            default_filament_profile=["Anycubic PLA @Anycubic Kobra 3 0.4 nozzle"],
        ),
        "processes": [
            (0.08, "0.08mm HighDetail @Anycubic Kobra 3 0.4 nozzle"),
            (0.12, "0.12mm Detail @Anycubic Kobra 3 0.4 nozzle"),
            (0.16, "0.16mm Optimal @Anycubic Kobra 3 0.4 nozzle"),
            (0.20, "0.20mm Standard @Anycubic Kobra 3 0.4 nozzle"),
            (0.24, "0.24mm Draft @Anycubic Kobra 3 0.4 nozzle"),
            (0.28, "0.28mm SuperDraft @Anycubic Kobra 3 0.4 nozzle"),
        ],
        "filaments": {
            "PLA": "Anycubic PLA @Anycubic Kobra 3 0.4 nozzle",
            "PLA+": "Anycubic PLA+ @Anycubic Kobra 3 0.4 nozzle",
            "PETG": "Anycubic PETG @Anycubic Kobra 3 0.4 nozzle",
            "TPU": "Generic TPU @Anycubic Kobra 3 0.4 nozzle",
            "ABS": "Generic ABS @Anycubic Kobra 3 0.4 nozzle",
            "ASA": "Anycubic ASA @Anycubic Kobra 3 0.4 nozzle",
            "PVA": "Generic PVA @Anycubic",
        },
    },
    "Anycubic Kobra 3 V2 0.4 nozzle": {
        "label": "Anycubic Kobra 3 V2 (255×255×260 · ACE Pro)",
        "slug": "kobra_3_v2",
        "group": "ace",
        "machine": _build_machine_spec(
            printer_model="Anycubic Kobra 3 V2",
            printer_structure="i3",
            printable_area=_rect_area(255, 255),
            printable_height="260",
            nozzle_type=["brass"],
            nozzle_volume=["107"],
            machine_max_acceleration_extruding=["20000", "20000"],
            machine_max_acceleration_retracting=["20000", "20000"],
            machine_max_acceleration_travel=["20000", "20000"],
            machine_max_acceleration_x=["20000", "20000"],
            machine_max_acceleration_y=["20000", "20000"],
            machine_max_acceleration_z=["1000", "1000"],
            machine_max_acceleration_e=["20000", "20000"],
            machine_max_speed_x=["600", "300"],
            machine_max_speed_y=["600", "300"],
            machine_max_speed_z=["15", "10"],
            machine_max_speed_e=["600", "300"],
            machine_max_jerk_e=["20", "20"],
            retraction_length=["1"],
            retraction_speed=["60"],
            deretraction_speed=["60"],
            z_hop=["0.4"],
            z_hop_types=["Slope Lift"],
            extruder_clearance_height_to_rod="20",
            before_layer_change_gcode="; BEFORE_LAYER_CHANGE [layer_num] @ [layer_z]mm",
            layer_change_gcode="; AFTER_LAYER_CHANGE [layer_num] @ [layer_z]mm",
            machine_start_gcode="G9111 bedTemp=[first_layer_bed_temperature] extruderTemp=[first_layer_temperature[initial_tool]]\nM117\nM900 K0.051\n; print_bed_min = {print_bed_min[0]},{print_bed_min[1]}\n; print_bed_max = {print_bed_max[0]},{print_bed_max[1]}\n; print_bed_size = {print_bed_size[0]},{print_bed_size[1]}\n; first_layer_print_min = {first_layer_print_min[0]},{first_layer_print_min[1]}\n; first_layer_print_max = {first_layer_print_max[0]},{first_layer_print_max[1]}\n; first_layer_print_size = {first_layer_print_size[0]},{first_layer_print_size[1]}",
            machine_end_gcode="M400\nG92 E0 ; zero the extruder\nG1 E-2 F3600\n{if max_layer_z < max_print_height-1}G1 Z{max_layer_z+2} F900 ; Move print head further up{endif}\nG1 X250 Y220 F12000 ; present print\nM140 S0 ; turn off heatbed\nM104 S0 ; turn off temperature\nM107;turn off fan\nM84; disable motors\n; disable stepper motors",
            change_filament_gcode="; FLUSH_START\n;;; M400 P0\nT[next_extruder] ; change extruder\n; 1\n;;; G1 E-2 F2400\n;;; G1 Z{max(toolchange_z+0.6, 5.0)} F600\n;;; G1 X271.5 F12000\n;;; G1 E-5 F600\n;;; G1 X278 F600\n;;; M400 P3530\n;;; G1 E-1 F600\n;;; G1 Z{max(toolchange_z+2.6, 7.0)}  F600\n;;; G1 X278 F18000\n;;; G1 X271.5 F1200\n;;; G1 E2 F300\n;;; M400 P31050\n;;; M400 P17510\n; 2\n;;; G1 X278 F18000\n;;; G1 X271.5 F1200\n;;; G1 E2 F300\n;;; M400 P0\n;;; G1 X250 F1200\n;;; M400 P0\n;;; G1 X278 F18000\n;;; G1 X271.5 F1200\n;;; G1 E2 F300\n;;; M400 P0\n; 3.1\n;;; M106 S255\n;;; G1 X36 Y260 Z-0.8 F9600\n;;; G1 X50 Y260 Z1 F9600\n;;; G1 X86 Y260 Z1 F9600\n;;; G1 X90 Y260 Z-0.8 F9600\n;;; G1 X90 Y259 Z-0.8 F9600\n;;; G1 X86 Y259 Z1 F9600\n;;; G1 X50 Y259 Z1 F9600\n;;; G1 X36 Y259 Z-0.8 F9600\n;;; G1 Z{toolchange_z}\n;;; M400 P0\n; FLUSH_END",
            default_print_profile="0.20mm Standard @Anycubic Kobra 3 V2 0.4 nozzle",
            default_filament_profile=["Anycubic PLA @Anycubic Kobra 3 V2 0.4 nozzle"],
        ),
        "processes": [
            (0.08, "0.08mm Standard @Anycubic Kobra 3 V2 0.4 nozzle"),
            (0.12, "0.12mm Standard @Anycubic Kobra 3 V2 0.4 nozzle"),
            (0.16, "0.16mm Standard @Anycubic Kobra 3 V2 0.4 nozzle"),
            (0.20, "0.20mm Standard @Anycubic Kobra 3 V2 0.4 nozzle"),
            (0.24, "0.24mm Standard @Anycubic Kobra 3 V2 0.4 nozzle"),
            (0.28, "0.28mm Standard @Anycubic Kobra 3 V2 0.4 nozzle"),
        ],
        "filaments": _std_filaments("Anycubic Kobra 3 V2 0.4 nozzle", has_pla_plus=False),
    },
    "Anycubic Kobra 3 Max 0.4 nozzle": {
        "label": "Anycubic Kobra 3 Max (426×420×501 · ACE Pro)",
        "slug": "kobra_3_max",
        "group": "ace",
        "machine": _build_machine_spec(
            printer_model="Anycubic Kobra 3 Max",
            printer_structure="i3",
            printable_area=["0x0", "426x0", "426x420", "0x420"],
            printable_height="501",
            bed_exclude_area=["0x0", "3x0", "3x420", "0x420", "0x0", "423x0", "426x0", "426x420", "423x420", "423x0"],
            nozzle_type=["brass"],
            nozzle_volume=["71.9"],
            machine_max_acceleration_extruding=["10000", "10000"],
            machine_max_acceleration_retracting=["10000", "10000"],
            machine_max_acceleration_travel=["10000", "10000"],
            machine_max_acceleration_x=["10000", "10000"],
            machine_max_acceleration_y=["10000", "10000"],
            machine_max_acceleration_z=["3000", "3000"],
            machine_max_acceleration_e=["10000", "10000"],
            machine_max_speed_x=["600", "300"],
            machine_max_speed_y=["600", "300"],
            machine_max_speed_z=["20", "10"],
            machine_max_speed_e=["600", "300"],
            machine_max_jerk_e=["20", "20"],
            retraction_length=["0.8"],
            retraction_speed=["30"],
            deretraction_speed=["0"],
            z_hop=["0.4"],
            z_hop_types=["Slope Lift"],
            extruder_clearance_height_to_lid="500",
            extruder_clearance_height_to_rod="20",
            extruder_clearance_radius="57",
            extruder_colour=["#FF4D4F"],
            before_layer_change_gcode="; BEFORE_LAYER_CHANGE [layer_num] @ [layer_z]mm",
            layer_change_gcode="; AFTER_LAYER_CHANGE [layer_num] @ [layer_z]mm",
            machine_pause_gcode="M601",
            machine_start_gcode="G9111 bedTemp=[first_layer_bed_temperature] extruderTemp=[first_layer_temperature[initial_tool]]\nM117\n; print_bed_min = {print_bed_min[0]},{print_bed_min[1]}\n; print_bed_max = {print_bed_max[0]},{print_bed_max[1]}\n; print_bed_size = {print_bed_size[0]},{print_bed_size[1]}\n; first_layer_print_min = {first_layer_print_min[0]},{first_layer_print_min[1]}\n; first_layer_print_max = {first_layer_print_max[0]},{first_layer_print_max[1]}\n; first_layer_print_size = {first_layer_print_size[0]},{first_layer_print_size[1]}",
            machine_end_gcode="M400\nG92 E0 ; zero the extruder\nG1 E-2 F3600\n{if max_layer_z < max_print_height-1}G1 Z{max_layer_z+2} F900 ; Move print head further up{endif}\nG1 X420 Y420 F12000 ; present print\nM140 S0 ; turn off heatbed\nM104 S0 ; turn off temperature\nM107;turn off fan\nM84; disable motors\n; disable stepper motors",
            change_filament_gcode="; FLUSH_START\n;;; M400 P0\nT[next_extruder] ; change extruder\n; 1\n;;; G1 E-2 F2400\n;;; G1 Z{max(toolchange_z+0.6, 5.0)} F600\n;;; G1 X445.0 F12000\n;;; G1 E-5 F600\n;;; G1 X472.7 F600\n;;; M400 P3530\n;;; G1 E-1 F600\n;;; G1 Z{max(toolchange_z+2.6, 7.0)}  F600\n;;; G1 X445 F18000\n;;; G1 X457 F1200\n;;; G1 X445 F1200\n;;; G1 E2 F300\n;;; M400 P31050\n;;; M400 P17510\n; 2\n;;; G1 X445 F18000\n;;; G1 X457 F1200\n;;; G1 X445 F1200\n;;; G1 E2 F300\n;;; M400 P0\n;;; G1 X420 F6000\n;;; M400 P0\n;;; G1 X445 F18000\n;;; G1 X457 F1200\n;;; G1 X445 F1200\n;;; G1 E2 F300\n;;; M400 P0\n; 3.1\n;;; M106 S255\n;;; G1 X42 Y430.5 Z-0.8 F9600\n;;; G1 X46 Y430.5 Z1 F9600\n;;; G1 X98 Y430.5 Z1 F9600\n;;; G1 X102 Y430.5 Z-0.8 F9600\n;;; G1 X102 Y428 Z-0.8 F9600\n;;; G1 X98 Y428 Z1 F9600\n;;; G1 X48 Y428 Z1 F9600\n;;; G1 X42 Y428 Z-0.8 F9600\n;;; G1 Z{toolchange_z}\n;;; M400 P0\n; FLUSH_END",
            default_print_profile="0.20mm Standard @Anycubic Kobra 3 Max 0.4 nozzle",
            default_filament_profile=["Anycubic PLA @Anycubic Kobra 3 Max 0.4 nozzle"],
        ),
        "processes": [
            (0.08, "0.08mm Standard @Anycubic Kobra 3 Max 0.4 nozzle"),
            (0.12, "0.12mm Standard @Anycubic Kobra 3 Max 0.4 nozzle"),
            (0.16, "0.16mm Standard @Anycubic Kobra 3 Max 0.4 nozzle"),
            (0.20, "0.20mm Standard @Anycubic Kobra 3 Max 0.4 nozzle"),
            (0.24, "0.24mm Standard @Anycubic Kobra 3 Max 0.4 nozzle"),
            (0.28, "0.28mm Standard @Anycubic Kobra 3 Max 0.4 nozzle"),
        ],
        "filaments": _std_filaments("Anycubic Kobra 3 Max 0.4 nozzle", has_asa=False),
    },
    "Anycubic Kobra 3 Max V2 0.4 nozzle": {
        "label": "Anycubic Kobra 3 Max V2 (426×420×501 · ACE Pro)",
        "slug": "kobra_3_max_v2",
        "group": "ace",
        "machine": _build_machine_spec(
            printer_model="Anycubic Kobra 3 Max V2",
            printer_structure="i3",
            printable_area=["0x0", "426x0", "426x420", "0x420"],
            printable_height="501",
            nozzle_type=["hardened_steel"],
            nozzle_volume=["71.9"],
            machine_max_acceleration_extruding=["6500", "6500"],
            machine_max_acceleration_retracting=["6500", "6500"],
            machine_max_acceleration_travel=["10000", "10000"],
            machine_max_acceleration_x=["10000", "10000"],
            machine_max_acceleration_y=["10000", "10000"],
            machine_max_acceleration_z=["100", "100"],
            machine_max_acceleration_e=["6500", "6500"],
            machine_max_speed_x=["600", "300"],
            machine_max_speed_y=["600", "300"],
            machine_max_speed_z=["20", "10"],
            machine_max_speed_e=["600", "300"],
            machine_max_jerk_e=["20", "20"],
            retraction_length=["0.8"],
            retraction_speed=["30"],
            deretraction_speed=["0"],
            z_hop=["0.4"],
            z_hop_types=["Slope Lift"],
            extruder_clearance_height_to_lid="500",
            extruder_clearance_height_to_rod="20",
            extruder_clearance_radius="57",
            extruder_colour=["#FF4D4F"],
            before_layer_change_gcode="; BEFORE_LAYER_CHANGE [layer_num] @ [layer_z]mm",
            layer_change_gcode="; AFTER_LAYER_CHANGE [layer_num] @ [layer_z]mm",
            machine_pause_gcode="M601",
            machine_start_gcode="G9111 bedTemp=[first_layer_bed_temperature] extruderTemp=[first_layer_temperature[initial_tool]]\nM117\n; print_bed_min = {print_bed_min[0]},{print_bed_min[1]}\n; print_bed_max = {print_bed_max[0]},{print_bed_max[1]}\n; print_bed_size = {print_bed_size[0]},{print_bed_size[1]}\n; first_layer_print_min = {first_layer_print_min[0]},{first_layer_print_min[1]}\n; first_layer_print_max = {first_layer_print_max[0]},{first_layer_print_max[1]}\n; first_layer_print_size = {first_layer_print_size[0]},{first_layer_print_size[1]}",
            machine_end_gcode="M400\nG92 E0 ; zero the extruder\nG1 E-2 F3600\n{if max_layer_z < max_print_height-1}G1 Z{max_layer_z+2} F900 ; Move print head further up{endif}\nG1 X420 Y420 F12000 ; present print\nM140 S0 ; turn off heatbed\nM104 S0 ; turn off temperature\nM107;turn off fan\nM84; disable motors\n; disable stepper motors",
            change_filament_gcode="; FLUSH_START\n;;; M400 P0\nT[next_extruder] ; change extruder\n; 1\n;;; G1 E-2 F2400\n;;; G1 Z{max(toolchange_z+0.6, 5.0)} F600\n;;; G1 X445.0 F12000\n;;; G1 E-5 F600\n;;; G1 X472.7 F600\n;;; M400 P3530\n;;; G1 E-1 F600\n;;; G1 Z{max(toolchange_z+2.6, 7.0)}  F600\n;;; G1 X445 F18000\n;;; G1 X457 F1200\n;;; G1 X445 F1200\n;;; G1 E2 F300\n;;; M400 P31050\n;;; M400 P17510\n; 2\n;;; G1 X445 F18000\n;;; G1 X457 F1200\n;;; G1 X445 F1200\n;;; G1 E2 F300\n;;; M400 P0\n;;; G1 X420 F6000\n;;; M400 P0\n;;; G1 X445 F18000\n;;; G1 X457 F1200\n;;; G1 X445 F1200\n;;; G1 E2 F300\n;;; M400 P0\n; 3.1\n;;; M106 S255\n;;; G1 X42 Y430.5 Z-0.8 F9600\n;;; G1 X46 Y430.5 Z1 F9600\n;;; G1 X98 Y430.5 Z1 F9600\n;;; G1 X102 Y430.5 Z-0.8 F9600\n;;; G1 X102 Y428 Z-0.8 F9600\n;;; G1 X98 Y428 Z1 F9600\n;;; G1 X48 Y428 Z1 F9600\n;;; G1 X42 Y428 Z-0.8 F9600\n;;; G1 Z{toolchange_z}\n;;; M400 P0\n; FLUSH_END",
            default_print_profile="0.20mm Standard @Anycubic Kobra 3 Max V2 0.4 nozzle",
            default_filament_profile=["Anycubic PLA @Anycubic Kobra 3 Max V2 0.4 nozzle"],
        ),
        "processes": [
            (0.08, "0.08mm Standard @Anycubic Kobra 3 Max V2 0.4 nozzle"),
            (0.12, "0.12mm Standard @Anycubic Kobra 3 Max V2 0.4 nozzle"),
            (0.16, "0.16mm Standard @Anycubic Kobra 3 Max V2 0.4 nozzle"),
            (0.20, "0.20mm Standard @Anycubic Kobra 3 Max V2 0.4 nozzle"),
            (0.24, "0.24mm Standard @Anycubic Kobra 3 Max V2 0.4 nozzle"),
            (0.28, "0.28mm Standard @Anycubic Kobra 3 Max V2 0.4 nozzle"),
        ],
        "filaments": _std_filaments("Anycubic Kobra 3 Max V2 0.4 nozzle"),
    },
    "Anycubic Kobra 2 Pro 0.4 nozzle": {
        "label": "Anycubic Kobra 2 Pro (220×220×250 · Klipper)",
        "slug": "kobra_2_pro",
        "group": "kobra2",
        "machine": _build_machine_spec(
            printer_model="Anycubic Kobra 2 Pro",
            printable_area=_rect_area(220, 220),
            printable_height="250",
            nozzle_type=["brass"],
            nozzle_volume=["117"],
            machine_max_acceleration_extruding=["20000", "20000"],
            machine_max_acceleration_retracting=["20000", "20000"],
            machine_max_acceleration_travel=["9000", "9000"],
            machine_max_acceleration_x=["20000", "20000"],
            machine_max_acceleration_y=["20000", "20000"],
            machine_max_acceleration_z=["5000", "5000"],
            machine_max_acceleration_e=["20000", "20000"],
            machine_max_speed_x=["500", "500"],
            machine_max_speed_y=["500", "500"],
            machine_max_speed_z=["16", "16"],
            machine_max_speed_e=["80", "80"],
            machine_max_jerk_z=["8", "8"],
            machine_max_jerk_e=["20", "20"],
            retraction_length=["1.5"],
            retraction_speed=["30"],
            deretraction_speed=["30"],
            z_hop=["0"],
            z_hop_types=["Auto Lift"],
            support_multi_bed_types="0",
            extruder_clearance_height_to_lid="256",
            extruder_clearance_height_to_rod="25",
            extruder_clearance_radius="73",
            extruder_colour=["#018001"],
            before_layer_change_gcode="",
            layer_change_gcode="; layer num/total_layer_count: {layer_num+1}/[total_layer_count]\n; update layer progress\nM73 L{layer_num+1}\nM991 S0 P{layer_num} ;notify layer change",
            machine_pause_gcode="M601",
            machine_start_gcode="G90 ;Use absolute coordinates\nM83 ;Extruder relative mode\nM140 S[first_layer_bed_temperature] ;Set bed temp\nM190 S[first_layer_bed_temperature] ;Wait for bed temp\nM104 S[first_layer_temperature] ;Set extruder temp\nM109 S[first_layer_temperature] ;Wait for extruder temp\nG28 ;Move X/Y/Z to min endstops\nG1 Z0.28 ;Lift nozzle a bit\nG92 E0 ;Specify current extruder position as zero\nG1 Y226 F1800 ;Move Y to purge point\nG1 X180 E25 F500 ;Extrude 25mm of filament in a 5cm line\nG92 E0 ;Zero the extruded length again\nG1 E-0.2 F500 ;Retract a little\nG1 X181 F4000 ;Quickly wipe away from the filament line\nM117\nM900 K0.07",
            machine_end_gcode="{if max_layer_z < max_print_height}G1 Z{z_offset+min(max_layer_z+2, max_print_height)} F600 ; Move print head up{endif}\nG1 X5 Y{print_bed_max[1]*0.95} F{travel_speed*60} ; present print\n{if max_layer_z < max_print_height-10}G1 Z{z_offset+min(max_layer_z+70, max_print_height-10)} F600 ; Move print head further up{endif}\n{if max_layer_z < max_print_height*0.6}G1 Z{max_print_height*0.6} F600 ; Move print head further up{endif}\nM140 S0 ; turn off heatbed\nM104 S0 ; turn off temperature\nM84; disable stepper motors",
            change_filament_gcode="",
            default_print_profile="0.16mm Optimal @Anycubic Kobra 2 Pro 0.4 nozzle",
            default_filament_profile=["Anycubic PLA @Anycubic Kobra 2 Pro 0.4 nozzle"],
        ),
        "processes": [
            (0.16, "0.16mm Optimal @Anycubic Kobra 2 Pro 0.4 nozzle"),
            (0.20, "0.20mm Standard @Anycubic Kobra 2 Pro 0.4 nozzle"),
            (0.28, "0.28mm Draft @Anycubic Kobra 2 Pro 0.4 nozzle"),
        ],
        "filaments": _std_filaments("Anycubic Kobra 2 Pro 0.4 nozzle", False, False, None, False, False, False),
    },
    "Anycubic Kobra 2 Plus 0.4 nozzle": {
        "label": "Anycubic Kobra 2 Plus (320×320×400 · Klipper)",
        "slug": "kobra_2_plus",
        "group": "kobra2",
        "machine": _build_machine_spec(
            printer_model="Anycubic Kobra 2 Plus",
            printable_area=_rect_area(320, 320),
            printable_height="400",
            nozzle_type=["brass"],
            nozzle_volume=["117"],
            machine_max_acceleration_extruding=["10000", "10000"],
            machine_max_acceleration_retracting=["10000", "10000"],
            machine_max_acceleration_travel=["9000", "9000"],
            machine_max_acceleration_x=["10000", "10000"],
            machine_max_acceleration_y=["10000", "10000"],
            machine_max_acceleration_z=["5000", "5000"],
            machine_max_acceleration_e=["10000", "10000"],
            machine_max_speed_x=["500", "500"],
            machine_max_speed_y=["500", "500"],
            machine_max_speed_z=["16", "16"],
            machine_max_speed_e=["80", "80"],
            machine_max_jerk_z=["8", "8"],
            machine_max_jerk_e=["20", "20"],
            retraction_length=["1.5"],
            retraction_speed=["30"],
            deretraction_speed=["30"],
            z_hop=["0"],
            z_hop_types=["Auto Lift"],
            support_multi_bed_types="0",
            extruder_clearance_height_to_lid="256",
            extruder_clearance_height_to_rod="25",
            extruder_clearance_radius="73",
            extruder_colour=["#018001"],
            before_layer_change_gcode="",
            layer_change_gcode="; layer num/total_layer_count: {layer_num+1}/[total_layer_count]\n; update layer progress\nM73 L{layer_num+1}\nM991 S0 P{layer_num} ;notify layer change",
            machine_pause_gcode="M601",
            machine_start_gcode="G90 ; use absolute coordinates\nM83 ; extruder relative mode\nM140 S[first_layer_bed_temperature] ; set bed temp\nM190 S[first_layer_bed_temperature] ; wait for bed temp\nM104 S[first_layer_temperature] ; set extruder temp\nM109 S[first_layer_temperature] ; wait for extruder temp\nG28 ; move X/Y/Z to min endstops\nG1 Z0.28 ; lift nozzle a bit\nG92 E0\nG1 Y3 F2400 ; zero the extruded length\nG1 X180  E40 F500 ; Extrude 25mm of filament in a 5cm line.\nG92 E0 ; zero the extruded length again\nG1 E-2 F3000 ; Retract a little\nG1 X181 F4000 ; Quickly wipe away from the filament line\nM117",
            machine_end_gcode="{if max_layer_z < max_print_height}G1 Z{z_offset+min(max_layer_z+2, max_print_height)} F600 ; Move print head up{endif}\nG1 X5 Y{print_bed_max[1]*0.85} F{travel_speed*60} ; present print\n{if max_layer_z < max_print_height-10}G1 Z{z_offset+min(max_layer_z+70, max_print_height-10)} F600 ; Move print head further up{endif}\n{if max_layer_z < max_print_height*0.6}G1 Z{max_print_height*0.6} F600 ; Move print head further up{endif}\nM140 S0 ; turn off heatbed\nM104 S0 ; turn off temperature\nM107 ; turn off fan\nM84; disable motors ; disable stepper motors",
            change_filament_gcode="",
            default_print_profile="0.20mm Standard @Anycubic Kobra 2 Plus 0.4 nozzle",
            default_filament_profile=["Anycubic PLA @Anycubic Kobra 2 Plus 0.4 nozzle"],
        ),
        "processes": [(0.20, "0.20mm Standard @Anycubic Kobra 2 Plus 0.4 nozzle")],
        "filaments": _std_filaments("Anycubic Kobra 2 Plus 0.4 nozzle", False, False, None, False, False, False),
    },
    "Anycubic Kobra 2 Max 0.4 nozzle": {
        "label": "Anycubic Kobra 2 Max (420×420×500 · Klipper)",
        "slug": "kobra_2_max",
        "group": "kobra2",
        "machine": _build_machine_spec(
            printer_model="Anycubic Kobra 2 Max",
            printable_area=_rect_area(420, 420),
            printable_height="500",
            nozzle_type=["brass"],
            nozzle_volume=["117"],
            nozzle_height="2.5",
            machine_max_acceleration_extruding=["10000", "10000"],
            machine_max_acceleration_retracting=["10000", "10000"],
            machine_max_acceleration_travel=["9000", "9000"],
            machine_max_acceleration_x=["10000", "10000"],
            machine_max_acceleration_y=["10000", "10000"],
            machine_max_acceleration_z=["5000", "5000"],
            machine_max_acceleration_e=["10000", "10000"],
            machine_max_speed_x=["500", "500"],
            machine_max_speed_y=["500", "500"],
            machine_max_speed_z=["16", "16"],
            machine_max_speed_e=["80", "80"],
            machine_max_jerk_z=["8", "8"],
            machine_max_jerk_e=["20", "20"],
            retraction_length=["1.5"],
            retraction_speed=["30"],
            deretraction_speed=["30"],
            z_hop=["0"],
            z_hop_types=["Auto Lift"],
            support_multi_bed_types="0",
            extruder_clearance_height_to_lid="256",
            extruder_clearance_height_to_rod="25",
            extruder_clearance_radius="73",
            extruder_colour=["#018001"],
            before_layer_change_gcode="",
            layer_change_gcode="; layer num/total_layer_count: {layer_num+1}/[total_layer_count]\n; update layer progress\nM73 L{layer_num+1}\nM991 S0 P{layer_num} ;notify layer change",
            machine_pause_gcode="M601",
            machine_start_gcode="G90 ; use absolute coordinates\nM83 ; extruder relative mode\nM140 S[first_layer_bed_temperature] ; set bed temp\nM190 S[first_layer_bed_temperature] ; wait for bed temp\nM104 S[first_layer_temperature] ; set extruder temp\nM109 S[first_layer_temperature] ; wait for extruder temp\nG28 ; move X/Y/Z to min endstops\nG1 Z0.28 ; lift nozzle a bit\nG92 E0\nG1 Y3 F2400 ; zero the extruded length\nG1 X180  E40 F500 ; Extrude 25mm of filament in a 5cm line.\nG92 E0 ; zero the extruded length again\nG1 E-2 F3000 ; Retract a little\nG1 X181 F4000 ; Quickly wipe away from the filament line\nM117\nM900 K0.07",
            machine_end_gcode="{if max_layer_z < max_print_height}G1 Z{z_offset+min(max_layer_z+2, max_print_height)} F600 ; Move print head up{endif}\nG1 X5 Y{print_bed_max[1]*0.85} F{travel_speed*60} ; present print\n{if max_layer_z < max_print_height-10}G1 Z{z_offset+min(max_layer_z+70, max_print_height-10)} F600 ; Move print head further up{endif}\n{if max_layer_z < max_print_height*0.6}G1 Z{max_print_height*0.6} F600 ; Move print head further up{endif}\nM140 S0 ; turn off heatbed\nM104 S0 ; turn off temperature\nM107 ; turn off fan\nM84; disable motors",
            change_filament_gcode="",
            default_print_profile="0.20mm Standard @Anycubic Kobra 2 Max 0.4 nozzle",
            default_filament_profile=["Anycubic PLA @Anycubic Kobra 2 Max 0.4 nozzle"],
        ),
        "processes": [(0.20, "0.20mm Standard @Anycubic Kobra 2 Max 0.4 nozzle")],
        "filaments": _std_filaments("Anycubic Kobra 2 Max 0.4 nozzle", False, False, None, False, False, False),
    },
    "Anycubic Kobra 2 Neo 0.4 nozzle": {
        "label": "Anycubic Kobra 2 Neo (220×220×250 · Marlin)",
        "slug": "kobra_2_neo",
        "group": "kobra2",
        "machine": _build_machine_spec(
            printer_model="Anycubic Kobra 2 Neo",
            printable_area=_rect_area(220, 220),
            printable_height="250",
            gcode_flavor="marlin2",
            nozzle_type=["brass"],
            nozzle_volume=["0"],
            machine_max_acceleration_extruding=["2000", "2000"],
            machine_max_acceleration_retracting=["2000", "2000"],
            machine_max_acceleration_travel=["20000", "20000"],
            machine_max_acceleration_x=["2000", "2000"],
            machine_max_acceleration_y=["2000", "2000"],
            machine_max_acceleration_z=["800", "800"],
            machine_max_acceleration_e=["2000", "2000"],
            machine_max_speed_x=["300", "300"],
            machine_max_speed_y=["300", "300"],
            machine_max_speed_z=["8", "8"],
            machine_max_speed_e=["100", "100"],
            machine_max_jerk_x=["10", "10"],
            machine_max_jerk_y=["10", "10"],
            machine_max_jerk_z=["2", "2"],
            machine_max_jerk_e=["5", "5"],
            retraction_length=["2.5"],
            retraction_speed=["100"],
            deretraction_speed=["0"],
            z_hop=["0"],
            z_hop_types=["Auto Lift"],
            support_multi_bed_types="0",
            extruder_clearance_height_to_lid="20",
            extruder_clearance_height_to_rod="20",
            extruder_clearance_radius="20",
            extruder_colour=["#FF4D4F"],
            before_layer_change_gcode="G92 E0 ; zero the extruded length again\n; BEFORE_LAYER_CHANGE [layer_num] @ [layer_z]mm",
            layer_change_gcode="; AFTER_LAYER_CHANGE [layer_num] @ [layer_z]mm",
            machine_pause_gcode="M601",
            machine_start_gcode="G21 ; metric values\nG90 ; use absolute coordinates\nM83 ; extruder relative mode\nM104 S[first_layer_temperature] ; set extruder temp\nM140 S[first_layer_bed_temperature] ; set bed temp\nG28; move X/Y/Z to min endstops\nM420 S1\nM300 S1318 P266\nG1 Z5 F5000 ; lift nozzle\nG1 X0 Y0  F3000\nG1 Z0.3; lift nozzle a bit\nG92 E0 ; zero after lift\nG1 X10 Y5 F1800 ; move to purge line start position\nM190 S[first_layer_bed_temperature] ; wait for bed temp\nM109 S[first_layer_temperature] ; wait for extruder temp\nG1 X60 Y5 E20 F500 ; Extrude 20mm of filament in a 5cm line.\nG92 E0 ; zero the extruded length again\nG1 E-4.5 F4000 ; Retract a little\nG92 E0 ; zero the extruded length again\nG1 X120 F4000 ; Quickly wipe away from the filament line\nM117 Printing... ; Display status message",
            machine_end_gcode="M140 S0; Heatbed off\nM107; Fan off\nG91; relative positioning\nM83 ; extruder relative mode\nG1 E-3 F3000 ;retract the filament a bit before lifting the nozzle\nG1 Z+0.5 F3000 ;move Z up a bit and retract filament even more\nM104 S0; Extruder off\nG28 X Y;move X/Y to min endstops\nG90; absolute positioning\nG1 Y220 F3000\nM84 ;steppers off\nM300 S1318 P266",
            change_filament_gcode="",
            default_print_profile="0.20mm Standard @Anycubic Kobra 2 Neo 0.4 nozzle",
            default_filament_profile=["Anycubic PLA @Anycubic Kobra 2 Neo 0.4 nozzle"],
        ),
        "processes": [
            (0.12, "0.12mm Detail @Anycubic Kobra 2 Neo 0.4 nozzle"),
            (0.16, "0.16mm Standard @Anycubic Kobra 2 Neo 0.4 nozzle"),
            (0.20, "0.20mm Standard @Anycubic Kobra 2 Neo 0.4 nozzle"),
            (0.28, "0.28mm Standard @Anycubic Kobra 2 Neo 0.4 nozzle"),
        ],
        "filaments": _std_filaments("Anycubic Kobra 2 Neo 0.4 nozzle", False, False, None, False, False, False),
    },
    "Anycubic Kobra 2 0.4 nozzle": {
        "label": "Anycubic Kobra 2 (220×220×250 · Marlin)",
        "slug": "kobra_2",
        "group": "kobra2",
        "machine": _build_machine_spec(
            printer_model="Anycubic Kobra 2",
            printer_structure="undefine",
            printable_area=_rect_area(220, 220),
            printable_height="250",
            gcode_flavor="marlin",
            nozzle_type=["undefine"],
            nozzle_volume=["0"],
            nozzle_height="2.5",
            machine_max_acceleration_extruding=["2500", "2500"],
            machine_max_acceleration_retracting=["2500", "2500"],
            machine_max_acceleration_travel=["3000", "1250"],
            machine_max_acceleration_x=["2500", "2500"],
            machine_max_acceleration_y=["2500", "2500"],
            machine_max_acceleration_z=["800", "800"],
            machine_max_acceleration_e=["5000", "5000"],
            machine_max_speed_x=["300", "300"],
            machine_max_speed_y=["250", "250"],
            machine_max_speed_z=["8", "8"],
            machine_max_speed_e=["80", "80"],
            machine_max_jerk_x=["15", "15"],
            machine_max_jerk_y=["10", "10"],
            machine_max_jerk_z=["2", "2"],
            machine_max_jerk_e=["10", "10"],
            retraction_length=["2"],
            retraction_speed=["80"],
            deretraction_speed=["80"],
            z_hop=["0.4"],
            z_hop_types=["Normal Lift"],
            enable_filament_ramming="1",
            purge_in_prime_tower="1",
            support_multi_bed_types="0",
            extruder_clearance_height_to_lid="140",
            extruder_clearance_height_to_rod="36",
            extruder_colour=["#018001"],
            before_layer_change_gcode=";BEFORE_LAYER_CHANGE\n;[layer_num] @ [layer_z]mm\nG92 E0",
            layer_change_gcode=";AFTER_LAYER_CHANGE\n;[layer_num] @ [layer_z]mm",
            machine_pause_gcode="M601",
            machine_start_gcode="G90 ;Use absolute coordinates\nM83 ;Extruder relative mode\nM104 S[first_layer_temperature] ;Set extruder temp\nM140 S[first_layer_bed_temperature] ;Set bed temp\nM190 S[first_layer_bed_temperature] ;Wait for bed temp\nM109 S[first_layer_temperature] ;Wait for extruder temp\nG28 ;Move X/Y/Z to min endstops\nG1 Z0.28 ;Lift nozzle a bit\nG92 E0 ;Specify current extruder position as zero\nG1 Y3 F1800 ;Move Y to purge point\nG1 X60 E25 F500 ;Extrude 25mm of filament in a 5cm line\nG92 E0 ;Zero the extruded length again\nG1 E-2 F500 ;Retract a little\nG1 X70 F4000 ;Quickly wipe away from the filament line\nM117",
            machine_end_gcode="M104 S0 ;Extruder off\nM140 S0 ;Heatbed off\nM107 ;Fan off\nG91 ;Relative positioning\nG1 E-5 F3000 ;Retract filament\nG1 Z+0.3 F3000 ;Lift print head\nG28 X0 F3000 ;Home X axis\nM84 ;Disable stepper motors",
            change_filament_gcode="M600",
            default_print_profile="0.20mm Standard @Anycubic Kobra2",
            default_filament_profile=["Generic PLA @Anycubic"],
        ),
        "processes": [
            (0.15, "0.15mm Optimal @Anycubic Kobra2"),
            (0.20, "0.20mm Standard @Anycubic Kobra2"),
            (0.30, "0.30mm Draft @Anycubic Kobra2"),
        ],
        "filaments": _generic_filaments(),
    },
    "Anycubic Kobra Neo 0.4 nozzle": {
        "label": "Anycubic Kobra Neo (220×220×250)",
        "slug": "kobra_neo",
        "group": "classic",
        "machine": _build_machine_spec(
            printer_model="Anycubic Kobra Neo",
            printable_area=_rect_area(220, 220),
            printable_height="250",
            gcode_flavor="marlin2",
            nozzle_type=["brass"],
            nozzle_volume=["0"],
            machine_max_acceleration_extruding=["2000", "2000"],
            machine_max_acceleration_retracting=["2000", "2000"],
            machine_max_acceleration_travel=["20000", "20000"],
            machine_max_acceleration_x=["2000", "2000"],
            machine_max_acceleration_y=["2000", "2000"],
            machine_max_acceleration_z=["800", "800"],
            machine_max_acceleration_e=["2000", "2000"],
            machine_max_speed_x=["300", "300"],
            machine_max_speed_y=["300", "300"],
            machine_max_speed_z=["8", "8"],
            machine_max_speed_e=["100", "100"],
            machine_max_jerk_x=["10", "10"],
            machine_max_jerk_y=["10", "10"],
            machine_max_jerk_z=["2", "2"],
            machine_max_jerk_e=["5", "5"],
            retraction_length=["2.5"],
            retraction_speed=["100"],
            deretraction_speed=["0"],
            z_hop=["0"],
            z_hop_types=["Auto Lift"],
            support_multi_bed_types="0",
            extruder_clearance_height_to_lid="20",
            extruder_clearance_height_to_rod="20",
            extruder_clearance_radius="20",
            extruder_colour=["#FF4D4F"],
            before_layer_change_gcode="G92 E0 ; zero the extruded length again\n; BEFORE_LAYER_CHANGE [layer_num] @ [layer_z]mm",
            layer_change_gcode="; AFTER_LAYER_CHANGE [layer_num] @ [layer_z]mm",
            machine_pause_gcode="M601",
            machine_start_gcode="G21 ; metric values\nG90 ; use absolute coordinates\nM83 ; extruder relative mode\nM104 S[first_layer_temperature] ; set extruder temp\nM140 S[first_layer_bed_temperature] ; set bed temp\nG28 ; home all axes\nG29 ; auto bed leveling\nM300 S1318 P266\nG1 Z5 F5000 ; lift nozzle\nG1 X0 Y0 F3000\nG1 Z0.3 ; lower nozzle\nG92 E0 ; zero extruded length\nG1 X10 Y5 F1800 ; move to purge line start\nM190 S[first_layer_bed_temperature] ; wait for bed temp\nM109 S[first_layer_temperature] ; wait for extruder temp\nG1 X60 Y5 E20 F500 ; purge line\nG92 E0 ; zero extruded length\nG1 E-4.5 F4000 ; retract\nG92 E0 ; zero extruded length\nG1 X120 F4000 ; wipe\nM117 Printing...",
            machine_end_gcode="M140 S0 ; heatbed off\nM107 ; fan off\nG91 ; relative positioning\nM83 ; extruder relative mode\nG1 E-3 F3000 ; retract\nG1 Z+0.5 F3000 ; lift nozzle\nM104 S0 ; extruder off\nG28 X Y ; home X/Y\nG90 ; absolute positioning\nG1 Y220 F3000\nM84 ; steppers off\nM300 S1318 P266",
            change_filament_gcode="",
            default_print_profile="0.20mm Standard @Anycubic Kobra Neo 0.4 nozzle",
            default_filament_profile=["Anycubic PLA @Anycubic Kobra Neo 0.4 nozzle"],
        ),
        "processes": [
            (0.12, "0.12mm Detail @Anycubic Kobra Neo 0.4 nozzle"),
            (0.16, "0.16mm Standard @Anycubic Kobra Neo 0.4 nozzle"),
            (0.20, "0.20mm Standard @Anycubic Kobra Neo 0.4 nozzle"),
            (0.28, "0.28mm Standard @Anycubic Kobra Neo 0.4 nozzle"),
        ],
        "filaments": _std_filaments("Anycubic Kobra Neo 0.4 nozzle", False, False, None, False, False, False),
    },
    "Anycubic Kobra 0.4 nozzle": {
        "label": "Anycubic Kobra (220×220×250)",
        "slug": "kobra",
        "group": "classic",
        "machine": _build_machine_spec(
            printer_model="Anycubic Kobra",
            printer_structure="undefine",
            printable_area=_rect_area(220, 220),
            printable_height="250",
            gcode_flavor="marlin",
            nozzle_type=["undefine"],
            nozzle_volume=["0"],
            nozzle_height="2.5",
            machine_max_acceleration_extruding=["1000", "1000"],
            machine_max_acceleration_retracting=["1000", "1000"],
            machine_max_acceleration_travel=["1000", "1000"],
            machine_max_acceleration_x=["700", "700"],
            machine_max_acceleration_y=["600", "600"],
            machine_max_acceleration_z=["50", "50"],
            machine_max_acceleration_e=["5000", "5000"],
            machine_max_speed_x=["300", "300"],
            machine_max_speed_y=["250", "250"],
            machine_max_speed_z=["20", "20"],
            machine_max_speed_e=["80", "80"],
            machine_max_jerk_z=["0.6", "0.6"],
            machine_max_jerk_e=["10", "10"],
            retraction_length=["6"],
            retraction_speed=["40"],
            deretraction_speed=["50"],
            z_hop=["0.4"],
            z_hop_types=["Normal Lift"],
            enable_filament_ramming="1",
            purge_in_prime_tower="1",
            support_multi_bed_types="0",
            extruder_clearance_height_to_lid="140",
            extruder_clearance_height_to_rod="36",
            extruder_colour=["#018001"],
            before_layer_change_gcode=";BEFORE_LAYER_CHANGE\nG92 E0.0\n;[layer_z]\n\n",
            layer_change_gcode=";AFTER_LAYER_CHANGE\n;[layer_z]",
            machine_pause_gcode="M601",
            machine_start_gcode="G90 ; use absolute coordinates\nM83 ; extruder relative mode\nM204 P[machine_max_acceleration_extruding] R[machine_max_acceleration_retracting] T[machine_max_acceleration_travel]\nM104 S[nozzle_temperature_initial_layer] ; set extruder temp\nM140 S[bed_temperature_initial_layer_single] ; set bed temp\nG28 ; home all\nG1 Y1.0 Z0.3 F{travel_speed*60} ; move print head up\nM190 S[bed_temperature_initial_layer_single] ; wait for bed temp\nM109 S[nozzle_temperature_initial_layer] ; wait for extruder temp\nG92 E0.0\nG1 X205.0 E19 F1000\nG1 Y1.6\nG1 X5.0 E19 F1000\nG92 E0.0\nG1 Y2.0 Z0.2 F1000\nG1 X65.0 E9.0 F1000\nG1 X105.0 E12.5 F1000\nG92 E0.0",
            machine_end_gcode="G1 E-1.0 F2100 ; retract\nG92 E0.0\nG1 X0{if max_layer_z < printable_height} Z{z_offset+min(max_layer_z+30, printable_height)}{endif} E-34.0 F{travel_speed*60} ; move print head up & retract filament\nG4 ; wait\nM104 S0 ; turn off temperature\nM140 S0 ; turn off heatbed\nM107 ; turn off fan\nG1 X0 Y105 F{travel_speed*60} ; park print head\nM84 ; disable motors",
            change_filament_gcode="M600",
            default_print_profile="0.20mm Standard @Anycubic Kobra",
            default_filament_profile=["Generic PLA @Anycubic"],
        ),
        "processes": [
            (0.15, "0.15mm Optimal @Anycubic Kobra"),
            (0.20, "0.20mm Standard @Anycubic Kobra"),
            (0.30, "0.30mm Draft @Anycubic Kobra"),
        ],
        "filaments": _generic_filaments(),
    },
    "Anycubic Kobra Plus 0.4 nozzle": {
        "label": "Anycubic Kobra Plus (300×300×350)",
        "slug": "kobra_plus",
        "group": "classic",
        "machine": _build_machine_spec(
            printer_model="Anycubic Kobra Plus",
            printer_structure="undefine",
            printable_area=_rect_area(300, 300),
            printable_height="350",
            gcode_flavor="marlin",
            nozzle_type=["undefine"],
            nozzle_volume=["0"],
            nozzle_height="2.5",
            machine_max_acceleration_extruding=["4000", "1250"],
            machine_max_acceleration_retracting=["1000", "1250"],
            machine_max_acceleration_travel=["4000", "1250"],
            machine_max_acceleration_x=["700", "960"],
            machine_max_acceleration_y=["600", "960"],
            machine_max_acceleration_z=["100", "200"],
            machine_max_acceleration_e=["3000", "5000"],
            machine_max_speed_x=["300", "100"],
            machine_max_speed_y=["300", "100"],
            machine_max_speed_z=["40", "12"],
            machine_max_speed_e=["60", "120"],
            machine_max_jerk_x=["20", "8"],
            machine_max_jerk_y=["20", "8"],
            machine_max_jerk_z=["0.3", "0.4"],
            machine_max_jerk_e=["5", "4.5"],
            retraction_length=["6"],
            retraction_speed=["40"],
            deretraction_speed=["40"],
            z_hop=["0.4"],
            z_hop_types=["Normal Lift"],
            enable_filament_ramming="1",
            purge_in_prime_tower="1",
            support_multi_bed_types="0",
            extruder_clearance_height_to_lid="140",
            extruder_clearance_height_to_rod="36",
            extruder_colour=["#018001"],
            before_layer_change_gcode=";BEFORE_LAYER_CHANGE\n;G92 E0.0\n;[layer_z]\n\n",
            layer_change_gcode=";AFTER_LAYER_CHANGE\n;[layer_z]",
            machine_pause_gcode="M601",
            machine_start_gcode="M104 S140;start the nozzle preheat and don't wait\nG21;metric values\nG90;absolute positioning\nM82;set extruder to absolute mode\nM107;start with the fan off\nG28;home all\nM190 S[bed_temperature_initial_layer_single] ; set wait for bed temp\nM355 S1;turn on the case light\nM109 S[nozzle_temperature_initial_layer]; wait for extruder temp\nG1 Z15.0 F1000 ;move the nozzle up 15mm\nG92 E0;zero the extruded length\nG1 F100 E60;extrude 60mm of feed stock\nG92 E0;zero the extruded length again",
            machine_end_gcode="M104 S0;extruder heater off\nM140 S0;heated bed heater off (if you have it)\nG91;relative positioning\nG1 Z+10 F3600 ;move Z up a bit\nG90;absolute positioning\nG1 X10 F3000; get the head off the bed\nG1 F3000 Y400 ;kick the bed out\nM84;steppers off\nM355 S0;turn off the case light",
            change_filament_gcode="M600",
            default_print_profile="0.20mm Standard @Anycubic KobraPlus",
            default_filament_profile=["Generic PLA @Anycubic"],
        ),
        "processes": [
            (0.15, "0.15mm Optimal @Anycubic KobraPlus"),
            (0.20, "0.20mm Standard @Anycubic KobraPlus"),
            (0.30, "0.30mm Draft @Anycubic KobraPlus"),
        ],
        "filaments": _generic_filaments(),
    },
    "Anycubic Kobra Max 0.4 nozzle": {
        "label": "Anycubic Kobra Max (400×400×450)",
        "slug": "kobra_max",
        "group": "classic",
        "machine": _build_machine_spec(
            printer_model="Anycubic Kobra Max",
            printer_structure="undefine",
            printable_area=_rect_area(400, 400),
            printable_height="450",
            gcode_flavor="marlin",
            nozzle_type=["undefine"],
            nozzle_volume=["0"],
            nozzle_height="2.5",
            machine_max_acceleration_extruding=["4000", "1250"],
            machine_max_acceleration_retracting=["1000", "1250"],
            machine_max_acceleration_travel=["4000", "1250"],
            machine_max_acceleration_x=["700", "960"],
            machine_max_acceleration_y=["600", "960"],
            machine_max_acceleration_z=["100", "200"],
            machine_max_acceleration_e=["3000", "5000"],
            machine_max_speed_x=["300", "100"],
            machine_max_speed_y=["300", "100"],
            machine_max_speed_z=["40", "12"],
            machine_max_speed_e=["60", "120"],
            machine_max_jerk_x=["20", "8"],
            machine_max_jerk_y=["20", "8"],
            machine_max_jerk_z=["0.3", "0.4"],
            machine_max_jerk_e=["5", "4.5"],
            retraction_length=["6"],
            retraction_speed=["40"],
            deretraction_speed=["40"],
            z_hop=["0.4"],
            z_hop_types=["Normal Lift"],
            enable_filament_ramming="1",
            purge_in_prime_tower="1",
            support_multi_bed_types="0",
            extruder_clearance_height_to_lid="140",
            extruder_clearance_height_to_rod="36",
            extruder_colour=["#018001"],
            before_layer_change_gcode=";BEFORE_LAYER_CHANGE\n;G92 E0.0\n;[layer_z]\n\n",
            layer_change_gcode=";AFTER_LAYER_CHANGE\n;[layer_z]",
            machine_pause_gcode="M601",
            machine_start_gcode="M104 S140;start the nozzle preheat and don't wait\nG21;metric values\nG90;absolute positioning\nM82;set extruder to absolute mode\nM107;start with the fan off\nG28;home all\nM190 S[bed_temperature_initial_layer_single] ; set wait for bed temp\nM355 S1;turn on the case light\nM109 S[nozzle_temperature_initial_layer]; wait for extruder temp\nG1 Z15.0 F1000 ;move the nozzle up 15mm\nG92 E0;zero the extruded length\nG1 F100 E60;extrude 60mm of feed stock\nG92 E0;zero the extruded length again",
            machine_end_gcode="M104 S0;extruder heater off\nM140 S0;heated bed heater off (if you have it)\nG91;relative positioning\nG1 Z+10 F3600 ;move Z up a bit\nG90;absolute positioning\nG1 X10 F3000; get the head off the bed\nG1 F3000 Y400 ;kick the bed out\nM84;steppers off\nM355 S0;turn off the case light",
            change_filament_gcode="M600",
            default_print_profile="0.20mm Standard @Anycubic KobraMax",
            default_filament_profile=["Generic PLA @Anycubic"],
        ),
        "processes": [
            (0.15, "0.15mm Optimal @Anycubic KobraMax"),
            (0.20, "0.20mm Standard @Anycubic KobraMax"),
            (0.30, "0.30mm Draft @Anycubic KobraMax"),
        ],
        "filaments": _generic_filaments(),
    },
    "Anycubic Vyper 0.4 nozzle": {
        "label": "Anycubic Vyper (250×255×265)",
        "slug": "vyper",
        "group": "classic",
        "machine": _build_machine_spec(
            printer_model="Anycubic Vyper",
            printer_structure="undefine",
            printable_area=["0x0", "250x0", "250x255", "0x255"],
            printable_height="265",
            gcode_flavor="marlin",
            nozzle_type=["undefine"],
            nozzle_volume=["0"],
            nozzle_height="2.5",
            machine_max_acceleration_extruding=["1250", "1250"],
            machine_max_acceleration_retracting=["1250", "1250"],
            machine_max_acceleration_travel=["1000", "1000"],
            machine_max_acceleration_x=["1000", "1000"],
            machine_max_acceleration_y=["1000", "1000"],
            machine_max_acceleration_z=["200", "200"],
            machine_max_acceleration_e=["5000", "5000"],
            machine_max_speed_x=["200", "200"],
            machine_max_speed_y=["200", "200"],
            machine_max_speed_z=["10", "10"],
            machine_max_speed_e=["60", "60"],
            machine_max_jerk_x=["8", "8"],
            machine_max_jerk_y=["8", "8"],
            machine_max_jerk_z=["0.4", "0.4"],
            machine_max_jerk_e=["5", "5"],
            retraction_length=["3"],
            retraction_speed=["40"],
            deretraction_speed=["40"],
            z_hop=["0.4"],
            z_hop_types=["Normal Lift"],
            enable_filament_ramming="1",
            purge_in_prime_tower="1",
            support_multi_bed_types="0",
            extruder_clearance_height_to_lid="140",
            extruder_clearance_height_to_rod="36",
            extruder_colour=["#018001"],
            before_layer_change_gcode=";BEFORE_LAYER_CHANGE\n;[layer_z]",
            layer_change_gcode=";AFTER_LAYER_CHANGE\n;[layer_z]",
            machine_pause_gcode="M601",
            machine_start_gcode="G21 ;metric values\nG90 ;absolute positioning\nM82 ;set extruder to absolute mode\nM107 ;start with the fan off\nG28 X0 Y0 ;move X/Y to min endstops\nG28 Z0 ;move Z to min endstops\nG0 Z0.2 F1800 ; move nozzle to print position\nG92 E0 ; specify current extruder position as zero\nM109 S[nozzle_temperature_initial_layer] ; wait for nozzle temp to stabilize\nG1 Y10 X180 E50 F1200 ; extrude a line in front of the printer\nG92 E0 ; specify current extruder position as zero\nG0 Z20 F6000 ; move head up\nG1 E-7 F2400 ; retract\nG04 S2 ; wait 2s\nG0 X0 F6000 ; wipe from oozed filament\nG1 E-1 F2400 ; undo some of the retraction to avoid oozing\nG1 F6000 ; set travel speed to move to start printing point\nM117",
            machine_end_gcode="G4 ; wait\nG92 E0\nG1{if max_layer_z < printable_height} Z{z_offset+min(max_layer_z+30, printable_height)}{endif} ; move print head up\nM104 S0 ; turn off temperature\nM140 S0 ; turn off heatbed\nM107 ; turn off fan\nG1 X0 Y200 F3000 ; home X axis\nM84 ; disable motors",
            change_filament_gcode="M600",
            default_print_profile="0.20mm Standard @Anycubic Vyper",
            default_filament_profile=["Generic PLA @Anycubic"],
        ),
        "processes": [
            (0.15, "0.15mm Optimal @Anycubic Vyper"),
            (0.20, "0.20mm Standard @Anycubic Vyper"),
            (0.30, "0.30mm Draft @Anycubic Vyper"),
        ],
        "filaments": _generic_filaments(),
    },
    "Anycubic Chiron 0.4 nozzle": {
        "label": "Anycubic Chiron (400×400×450)",
        "slug": "chiron",
        "group": "classic",
        "machine": _build_machine_spec(
            printer_model="Anycubic Chiron",
            printer_structure="undefine",
            printable_area=_rect_area(400, 400),
            printable_height="450",
            gcode_flavor="marlin",
            nozzle_type=["undefine"],
            nozzle_volume=["0"],
            nozzle_height="2.5",
            machine_max_acceleration_extruding=["1250", "1250"],
            machine_max_acceleration_retracting=["1250", "1250"],
            machine_max_acceleration_travel=["1500", "1250"],
            machine_max_acceleration_x=["1000", "960"],
            machine_max_acceleration_y=["1000", "960"],
            machine_max_acceleration_z=["200", "200"],
            machine_max_acceleration_e=["5000", "5000"],
            machine_max_speed_x=["300", "100"],
            machine_max_speed_y=["300", "100"],
            machine_max_speed_z=["12", "12"],
            machine_max_speed_e=["120", "120"],
            machine_max_jerk_x=["8", "8"],
            machine_max_jerk_y=["8", "8"],
            machine_max_jerk_z=["0.4", "0.4"],
            machine_max_jerk_e=["4.5", "4.5"],
            retraction_length=["2"],
            retraction_speed=["40"],
            deretraction_speed=["0"],
            z_hop=["0.4"],
            z_hop_types=["Normal Lift"],
            enable_filament_ramming="1",
            purge_in_prime_tower="1",
            support_multi_bed_types="0",
            extruder_clearance_height_to_lid="140",
            extruder_clearance_height_to_rod="36",
            extruder_colour=["#018001"],
            before_layer_change_gcode=";BEFORE_LAYER_CHANGE\nG92 E0.0\n;[layer_z]\n\n",
            layer_change_gcode=";AFTER_LAYER_CHANGE\n;[layer_z]",
            machine_pause_gcode="M601",
            machine_start_gcode="M104 S140;start the nozzle preheat and don't wait\nG21;metric values\nG90;absolute positioning\nM82;set extruder to absolute mode\nM107 ;start with the fan off\nG28;home all\nM190 S[bed_temperature_initial_layer_single]; set wait for bed temp\nM109 S[nozzle_temperature_initial_layer] ; wait for extruder temp\nG1 Z15.0 F3600 ;move the platform down 15mm\nG92 E0;zero the extruded length\nG1 F200 E40;extrude 40mm of feed stock\nG92 E0;zero the extruded length again\nG1 F3600",
            machine_end_gcode="M104 S0;extruder heater off\nM140 S0 ;heated bed heater off (if you have it)\nG91;relative positioning\nG1 E-4 F300;retract the filament a bit before lifting the nozzle\nG1 Z+10 F3600 ;move Z up a bit\nG90;absolute positioning\nG1 X-10 F3000; get the head off the bed\nG1 F3000 Y400;kick the bed out\nM84;steppers off",
            change_filament_gcode="M600",
            default_print_profile="0.20mm Standard @Anycubic Chiron",
            default_filament_profile=["Generic PLA @Anycubic"],
        ),
        "processes": [
            (0.15, "0.15mm Optimal @Anycubic Chiron"),
            (0.20, "0.20mm Standard @Anycubic Chiron"),
            (0.30, "0.30mm Draft @Anycubic Chiron"),
        ],
        "filaments": _generic_filaments(),
    },
    "Anycubic 4Max Pro 0.4 nozzle": {
        "label": "Anycubic 4Max Pro (270×205×200)",
        "slug": "4max_pro",
        "group": "classic",
        "machine": _build_machine_spec(
            printer_model="Anycubic 4Max Pro",
            printer_structure="undefine",
            printable_area=_rect_area(270, 205),
            printable_height="200",
            gcode_flavor="marlin",
            nozzle_type=["hardened_steel"],
            nozzle_volume=["0"],
            nozzle_height="2.5",
            machine_max_acceleration_extruding=["2000", "2000"],
            machine_max_acceleration_retracting=["5000", "5000"],
            machine_max_acceleration_travel=["3000", "3000"],
            machine_max_acceleration_x=["2000", "2000"],
            machine_max_acceleration_y=["2000", "2000"],
            machine_max_acceleration_z=["300", "200"],
            machine_max_acceleration_e=["5000", "5000"],
            machine_max_speed_x=["300", "200"],
            machine_max_speed_y=["300", "200"],
            machine_max_speed_z=["12", "12"],
            machine_max_speed_e=["25", "25"],
            machine_max_jerk_x=["9", "9"],
            machine_max_jerk_y=["9", "9"],
            machine_max_jerk_z=["0.2", "0.4"],
            machine_max_jerk_e=["2.5", "2.5"],
            retraction_length=["0.8"],
            retraction_speed=["30"],
            deretraction_speed=["30"],
            z_hop=["0.4"],
            z_hop_types=["Normal Lift"],
            enable_filament_ramming="1",
            purge_in_prime_tower="1",
            support_multi_bed_types="0",
            extruder_clearance_height_to_lid="140",
            extruder_clearance_height_to_rod="36",
            extruder_colour=["#018001"],
            before_layer_change_gcode=";BEFORE_LAYER_CHANGE\n;[layer_z]\nG92 E0\n",
            layer_change_gcode="",
            machine_pause_gcode="M400 U1\n",
            machine_start_gcode="M190 S[bed_temperature_initial_layer_single]\nM109 S[nozzle_temperature_initial_layer]\nPRINT_START EXTRUDER=[nozzle_temperature_initial_layer] BED=[bed_temperature_initial_layer_single]",
            machine_end_gcode="PRINT_END",
            change_filament_gcode="",
            default_print_profile="0.20mm Standard @Anycubic 4MaxPro",
            default_filament_profile=["Generic PLA @Anycubic"],
        ),
        "processes": [(0.20, "0.20mm Standard @Anycubic 4MaxPro")],
        "filaments": _generic_filaments(),
    },
    "Anycubic 4Max Pro 2 0.4 nozzle": {
        "label": "Anycubic 4Max Pro 2 (270×210×190)",
        "slug": "4max_pro_2",
        "group": "classic",
        "machine": _build_machine_spec(
            printer_model="Anycubic 4Max Pro 2",
            printer_structure="undefine",
            printable_area=_rect_area(270, 210),
            printable_height="190",
            gcode_flavor="marlin",
            nozzle_type=["undefine"],
            nozzle_volume=["0"],
            nozzle_height="2.5",
            machine_max_acceleration_extruding=["1250", "1250"],
            machine_max_acceleration_retracting=["1250", "1250"],
            machine_max_acceleration_travel=["1500", "1500"],
            machine_max_acceleration_x=["900", "900"],
            machine_max_acceleration_y=["900", "900"],
            machine_max_acceleration_z=["100", "100"],
            machine_max_acceleration_e=["5000", "5000"],
            machine_max_speed_x=["200", "200"],
            machine_max_speed_y=["200", "200"],
            machine_max_speed_z=["16", "16"],
            machine_max_speed_e=["120", "120"],
            machine_max_jerk_x=["6", "6"],
            machine_max_jerk_y=["6", "6"],
            machine_max_jerk_z=["0.2", "0.2"],
            machine_max_jerk_e=["5", "5"],
            retraction_length=["2.5"],
            retraction_speed=["35"],
            deretraction_speed=["25"],
            z_hop=["0.4"],
            z_hop_types=["Normal Lift"],
            enable_filament_ramming="1",
            purge_in_prime_tower="1",
            support_multi_bed_types="0",
            extruder_clearance_height_to_lid="140",
            extruder_clearance_height_to_rod="36",
            extruder_colour=["#018001"],
            before_layer_change_gcode=";BEFORE_LAYER_CHANGE\n;[layer_z]\nG92 E0\n",
            layer_change_gcode=";AFTER_LAYER_CHANGE\n;[layer_z]",
            machine_pause_gcode="M601",
            machine_start_gcode="G21 ; metric values\nG90 ; absolute positioning\nM82 ; set extruder to absolute mode\nM140 S[first_layer_bed_temperature] ; set bed temp\nG28 X0 Y0 ; home X and Y\nG28 Z0 ; home Z\nG1 Z30 F{machine_max_speed_z[0]*60} ; move Z a bit down\nG1 X10 F3900\nM190 S[bed_temperature_initial_layer_single] ; wait for bed temp\nM104 S[nozzle_temperature_initial_layer] ; set extruder temp\nM106 S80\nM109 S[nozzle_temperature_initial_layer] ; wait for extruder temp\nM107 ; fan off\nG28 X0\nG92 E0\nG1 Z0.2 F360\nG1 F180 E20\nG92 E0\nG1 X30 E5 F700\nG92 E0\nM117 Printing...",
            machine_end_gcode="M104 S0 ; turn off extruder heating\nM140 S0 ; turn off bed heating\nM107 ; turn off fans\nG91 ; relative positioning\nG0 Z+0.5\nG90 ; absolute positioning\nG0 X135 Y105 F{machine_max_speed_x[0]*60}\nG0 Z190.5 F{machine_max_speed_z[0]*60}\nM84 ; steppers off",
            change_filament_gcode="M600",
            default_print_profile="0.20mm Standard @Anycubic 4MaxPro2",
            default_filament_profile=["Generic PLA @Anycubic"],
        ),
        "processes": [
            (0.15, "0.15mm Optimal @Anycubic 4MaxPro2"),
            (0.20, "0.20mm Standard @Anycubic 4MaxPro2"),
            (0.30, "0.30mm Draft @Anycubic 4MaxPro2"),
        ],
        "filaments": _generic_filaments(),
    },
    "Anycubic i3 Mega S 0.4 nozzle": {
        "label": "Anycubic i3 Mega S (210×210×205)",
        "slug": "i3_mega_s",
        "group": "classic",
        "machine": _build_machine_spec(
            printer_model="Anycubic i3 Mega S",
            printer_structure="undefine",
            printable_area=_rect_area(210, 210),
            printable_height="205",
            gcode_flavor="marlin",
            nozzle_type=["undefine"],
            nozzle_volume=["0"],
            nozzle_height="2.5",
            machine_max_acceleration_extruding=["1250", "1250"],
            machine_max_acceleration_retracting=["1250", "1250"],
            machine_max_acceleration_travel=["1000", "1000"],
            machine_max_acceleration_x=["3000", "3000"],
            machine_max_acceleration_y=["2000", "2000"],
            machine_max_acceleration_z=["60", "60"],
            machine_max_acceleration_e=["10000", "10000"],
            machine_max_speed_x=["500", "500"],
            machine_max_speed_y=["500", "500"],
            machine_max_speed_z=["8", "8"],
            machine_max_speed_e=["30", "30"],
            machine_max_jerk_x=["10", "10"],
            machine_max_jerk_y=["10", "10"],
            machine_max_jerk_z=["0.4", "0.4"],
            machine_max_jerk_e=["5", "5"],
            retraction_length=["6"],
            retraction_speed=["40"],
            deretraction_speed=["50"],
            z_hop=["0.4"],
            z_hop_types=["Normal Lift"],
            enable_filament_ramming="1",
            purge_in_prime_tower="1",
            support_multi_bed_types="0",
            extruder_clearance_height_to_lid="140",
            extruder_clearance_height_to_rod="36",
            extruder_colour=["#018001"],
            before_layer_change_gcode=";BEFORE_LAYER_CHANGE\nG92 E0.0\n;[layer_z]\n\n",
            layer_change_gcode=";AFTER_LAYER_CHANGE\n;[layer_z]",
            machine_pause_gcode="M25",
            machine_start_gcode="G90 ; use absolute coordinates\nM83 ; extruder relative mode\nM204 P[machine_max_acceleration_extruding] R[machine_max_acceleration_retracting] T[machine_max_acceleration_travel]\nM104 S[nozzle_temperature_initial_layer] ; set extruder temp\nM140 S[bed_temperature_initial_layer_single] ; set bed temp\nG28 ; home all\nG1 Y1.0 Z0.3 F{travel_speed*60} ; move print head up\nM190 S[bed_temperature_initial_layer_single] ; wait for bed temp\nM109 S[nozzle_temperature_initial_layer] ; wait for extruder temp\nG92 E0.0\nG1 X205.0 E19 F1000\nG1 Y1.6\nG1 X5.0 E19 F1000\nG92 E0.0\nG1 Y2.0 Z0.2 F1000\nG1 X65.0 E9.0 F1000\nG1 X105.0 E12.5 F1000\nG92 E0.0",
            machine_end_gcode="G1 E-1.0 F2100 ; retract\nG92 E0.0\nG1 X0{if max_layer_z < printable_height} Z{z_offset+min(max_layer_z+30, printable_height)}{endif} E-34.0 F{travel_speed*60} ; move print head up & retract filament\nG4 ; wait\nM104 S0 ; turn off temperature\nM140 S0 ; turn off heatbed\nM107 ; turn off fan\nG1 X0 Y105 F{travel_speed*60} ; park print head\nM84 ; disable motors",
            change_filament_gcode="M600",
            default_print_profile="0.20mm Standard @Anycubic i3MegaS",
            default_filament_profile=["Generic PLA @Anycubic"],
        ),
        "processes": [
            (0.15, "0.15mm Optimal @Anycubic i3MegaS"),
            (0.20, "0.20mm Standard @Anycubic i3MegaS"),
            (0.30, "0.30mm Draft @Anycubic i3MegaS"),
        ],
        "filaments": _generic_filaments(),
    },
    "Anycubic Predator 0.4 nozzle": {
        "label": "Anycubic Predator (Ø370×455 · Delta)",
        "slug": "predator",
        "group": "classic",
        "machine": _build_machine_spec(
            printer_model="Anycubic Predator",
            printer_structure="undefine",
            printable_area=["184.296x16.1238", "182.189x32.1249", "178.696x47.8815", "173.843x63.2737", "167.667x78.1844", "160.215x92.5", "151.543x106.112", "141.718x118.916", "130.815x130.815", "118.916x141.718", "106.112x151.543", "92.5x160.215", "78.1844x167.667", "63.2737x173.843", "47.8815x178.696", "32.1249x182.189", "16.1238x184.296", "0x185", "-16.1238x184.296", "-32.1249x182.189", "-47.8815x178.696", "-63.2737x173.843", "-78.1844x167.667", "-92.5x160.215", "-106.112x151.543", "-118.916x141.718", "-130.815x130.815", "-141.718x118.916", "-151.543x106.112", "-160.215x92.5", "-167.667x78.1844", "-173.843x63.2737", "-178.696x47.8815", "-182.189x32.1249", "-184.296x16.1238", "-185x0", "-184.296x-16.1238", "-182.189x-32.1249", "-178.696x-47.8815", "-173.843x-63.2737", "-167.667x-78.1844", "-160.215x-92.5", "-151.543x-106.112", "-141.718x-118.916", "-130.815x-130.815", "-118.916x-141.718", "-106.112x-151.543", "-92.5x-160.215", "-78.1844x-167.667", "-63.2737x-173.843", "-47.8815x-178.696", "-32.1249x-182.189", "-16.1238x-184.296", "0x-185", "16.1238x-184.296", "32.1249x-182.189", "47.8815x-178.696", "63.2737x-173.843", "78.1844x-167.667", "92.5x-160.215", "106.112x-151.543", "118.916x-141.718", "130.815x-130.815", "141.718x-118.916", "151.543x-106.112", "160.215x-92.5", "167.667x-78.1844", "173.843x-63.2737", "178.696x-47.8815", "182.189x-32.1249", "184.296x-16.1238", "185x0"],
            printable_height="455",
            gcode_flavor="marlin",
            nozzle_type=["brass"],
            nozzle_volume=["0"],
            nozzle_height="2.5",
            machine_max_acceleration_extruding=["2000", "2000"],
            machine_max_acceleration_retracting=["5000", "5000"],
            machine_max_acceleration_travel=["3000", "3000"],
            machine_max_acceleration_x=["2000", "2000"],
            machine_max_acceleration_y=["2000", "2000"],
            machine_max_acceleration_z=["300", "200"],
            machine_max_acceleration_e=["5000", "5000"],
            machine_max_speed_x=["300", "200"],
            machine_max_speed_y=["300", "200"],
            machine_max_speed_z=["12", "12"],
            machine_max_speed_e=["25", "25"],
            machine_max_jerk_x=["9", "9"],
            machine_max_jerk_y=["9", "9"],
            machine_max_jerk_z=["0.2", "0.4"],
            machine_max_jerk_e=["2.5", "2.5"],
            retraction_length=["0.8"],
            retraction_speed=["30"],
            deretraction_speed=["30"],
            z_hop=["0.4"],
            z_hop_types=["Normal Lift"],
            enable_filament_ramming="1",
            purge_in_prime_tower="1",
            support_multi_bed_types="0",
            extruder_clearance_height_to_lid="140",
            extruder_clearance_height_to_rod="36",
            extruder_colour=["#018001"],
            before_layer_change_gcode=";BEFORE_LAYER_CHANGE\n;[layer_z]\nG92 E0\n",
            layer_change_gcode="",
            machine_pause_gcode="PAUSE",
            machine_start_gcode="G21 ; use millimeters\nG90 ; absolute positioning\nM82 ; absolute extrusion\nM107 T0 ; turn off part cooling fan\nM140 S[bed_temperature_initial_layer_single] ; set bed temp\nM104 S[nozzle_temperature_initial_layer] T0 ; set nozzle temp\nM190 S[bed_temperature_initial_layer_single] ; wait for bed\nM109 S[nozzle_temperature_initial_layer] T0 ; wait for nozzle\nG28 ; home all\nG1 X0 Y0 Z5.0 F4000 ; jump to center\nG1 X-180 Y0 Z0.4 F2000 ; move to near bed edge\nG92 E0 ; reset the extruder\nG1 E5 F300 ; initial prime\nG1 F1500 E4 ; retract 1mm\nG1 Z0.5 F3000 ; lift Z slightly\nG92 E0 ; reset the extruder",
            machine_end_gcode="M107 T0\nM104 S0\nM104 S0 T1\nM140 S0\nG92 E0\nG91\nG1 E-1 F300\nG1 Z+0.5 F6000\nG28\nG90 ;absolute positioning",
            change_filament_gcode="",
            default_print_profile="0.20mm Standard @Anycubic Predator",
            default_filament_profile=["Generic PLA @Anycubic"],
        ),
        "processes": [(0.20, "0.20mm Standard @Anycubic Predator")],
        "filaments": _generic_filaments(),
    },
}


ACTIVE_ORCA_SENTINEL = "__ACTIVE_ORCA__"


def _orca_config_roots():
    roots = []
    try:
        # Plugin lives at <OrcaSlicer>/orca_plugins/<plugin_dir>/<script>.py
        by_file = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        if os.path.isdir(by_file):
            roots.append(by_file)
    except Exception:
        pass
    appdata = os.environ.get("APPDATA")
    if appdata:
        roots.append(os.path.join(appdata, "OrcaSlicer"))
    home = os.path.expanduser("~")
    roots.append(os.path.join(home, "Library", "Application Support", "OrcaSlicer"))
    roots.append(os.path.join(home, ".config", "OrcaSlicer"))
    seen, out = set(), []
    for r in roots:
        if r and r not in seen and os.path.isdir(r):
            seen.add(r)
            out.append(r)
    return out


def _read_active_orca_profiles() -> dict:
    """Read currently selected machine, process, and filament profiles live from OrcaSlicer API (with OrcaSlicer.conf fallback)."""
    res = {
        "found": False,
        "machine": "",
        "inherits": "",
        "process": "",
        "filaments": [],
        "machine_overrides": {},
    }
    # 1. Preferred: live OrcaSlicer 2.5+ native host API (works inside sandbox, always up to date)
    try:
        host = getattr(orca, "host", None)
        if host is not None and hasattr(host, "preset_bundle"):
            bundle = host.preset_bundle()
            if bundle is not None:
                active_machine = str(bundle.printers.selected_preset_name() or "").strip()
                raw_proc = str(bundle.prints.selected_preset_name() or "").strip()
                proc_name = re.sub(r"(?:\([^)]*\.3mf\)\s*)+$", "", raw_proc, flags=re.IGNORECASE).strip()
                fils = [str(f).strip() for f in (bundle.current_filament_preset_names() or []) if str(f).strip()]
                if active_machine:
                    overrides = {}
                    for ok in (
                        "host_type", "print_host", "printhost_apikey",
                        "printable_area", "printable_height",
                        "printer_model", "printer_variant", "nozzle_diameter",
                    ):
                        try:
                            val = bundle.full_config_value(ok)
                            if val not in (None, ""):
                                overrides[ok] = val
                        except Exception:
                            pass
                    inherits = ""
                    try:
                        inh = bundle.full_config_value("inherits")
                        if inh:
                            inherits = str(inh).strip()
                    except Exception:
                        pass
                    values = {}
                    for key in sorted(PROCESS_KEYS | set(FILAMENT_KEYS)):
                        try:
                            val = bundle.full_config_value(key)
                            if val not in ("", None):
                                values[key] = val
                        except Exception:
                            continue
                    res["values"] = values
                    res["found"] = True
                    res["machine"] = active_machine
                    res["inherits"] = inherits
                    res["process"] = proc_name
                    res["filaments"] = fils
                    res["machine_overrides"] = overrides
                    return res
    except Exception:
        pass
    # 2. Fallback: read OrcaSlicer.conf + user machine JSON from disk
    try:
        for root in _orca_config_roots():
            conf_path = os.path.join(root, "OrcaSlicer.conf")
            if not os.path.isfile(conf_path):
                continue
            with open(conf_path, "r", encoding="utf-8", errors="ignore") as fh:
                raw = fh.read().lstrip()
            if not raw:
                continue
            cfg, _ = json.JSONDecoder().raw_decode(raw)
            if not isinstance(cfg, dict):
                continue
            presets = cfg.get("presets") if isinstance(cfg.get("presets"), dict) else {}
            active_machine = str(presets.get("machine") or "").strip()
            orca_presets = cfg.get("orca_presets") if isinstance(cfg.get("orca_presets"), list) else []

            # Match active machine in orca_presets (exact, then prefix, then last entry)
            matched = None
            if active_machine:
                for entry in orca_presets:
                    if isinstance(entry, dict) and str(entry.get("machine") or "").strip() == active_machine:
                        matched = entry
                        break
                if matched is None:
                    for entry in orca_presets:
                        if isinstance(entry, dict):
                            em = str(entry.get("machine") or "").strip()
                            if em and (active_machine.startswith(em) or em.startswith(active_machine)):
                                matched = entry
                                break
            if matched is None and orca_presets:
                for entry in reversed(orca_presets):
                    if isinstance(entry, dict) and entry.get("machine"):
                        matched = entry
                        if not active_machine:
                            active_machine = str(entry.get("machine") or "").strip()
                        break

            if not active_machine:
                continue

            proc_name = ""
            fils = []
            if isinstance(matched, dict):
                raw_proc = str(matched.get("process") or "").strip()
                # Strip one or more project-embedded suffixes like "(Cubo.3mf)(Cubo.3mf)"
                proc_name = re.sub(r"(?:\([^)]*\.3mf\)\s*)+$", "", raw_proc, flags=re.IGNORECASE).strip()
                f0 = str(matched.get("filament") or "").strip()
                if f0:
                    fils.append(f0)
                idx = 1
                while True:
                    fk = f"filament_{idx:02d}"
                    if fk not in matched:
                        break
                    fv = str(matched.get(fk) or "").strip()
                    if fv:
                        fils.append(fv)
                    idx += 1

            # Read user machine JSON if this is a custom/user preset
            inherits = ""
            overrides = {}
            machine_files = glob.glob(os.path.join(root, "user", "*", "machine", "*.json"))
            machine_files.sort(key=lambda x: (1 if os.sep + "default" + os.sep in x else 0, -os.path.getmtime(x)))
            for mf in machine_files:
                try:
                    with open(mf, "r", encoding="utf-8", errors="ignore") as mfh:
                        mcfg = json.load(mfh)
                    mname = str(mcfg.get("printer_settings_id") or mcfg.get("name") or "").strip()
                    if mname == active_machine:
                        inherits = str(mcfg.get("inherits") or "").strip()
                        for ok in (
                            "host_type", "print_host", "printhost_apikey",
                            "printable_area", "printable_height",
                            "printer_model", "printer_variant", "nozzle_diameter",
                        ):
                            if ok in mcfg and mcfg[ok] not in (None, ""):
                                overrides[ok] = mcfg[ok]
                        break
                except Exception:
                    continue

            res["found"] = True
            res["machine"] = active_machine
            res["inherits"] = inherits
            res["process"] = proc_name
            res["filaments"] = fils
            res["machine_overrides"] = overrides
            return res
    except Exception:
        pass
    return res


def _printer_options_html() -> str:
    groups = [
        ("ace", "ACE Pro Multi-Color (Klipper)", "grpAce"),
        ("kobra2", "Kobra 2 Series", "grpK2"),
        ("classic", "Classic Anycubic", "grpClassic"),
    ]
    out = [
        '<optgroup id="grpOrca" label="OrcaSlicer Active Profile">'
        f'<option id="optActiveOrca" value="{ACTIVE_ORCA_SENTINEL}" selected>★ Use Active OrcaSlicer Profiles (Auto)</option>'
        '</optgroup>'
    ]
    for gkey, glabel, gid in groups:
        opts = []
        for pid, info in ANYCUBIC_PRINTERS.items():
            if info["group"] == gkey:
                opts.append(f'<option value="{_html.escape(pid)}">{_html.escape(info["label"])}</option>')
        if opts:
            out.append(f'<optgroup id="{gid}" label="{_html.escape(glabel)}">' + "".join(opts) + "</optgroup>")
    return "".join(out)

# Process keys commonly customized by MakerWorld creators (preserved in diff array)
CREATOR_PROCESS_KEYS = [
    "layer_height", "initial_layer_print_height", "line_width", "initial_layer_line_width",
    "outer_wall_line_width", "inner_wall_line_width", "top_surface_line_width",
    "sparse_infill_line_width", "internal_solid_infill_line_width",
    "wall_loops", "wall_generator", "wall_sequence", "wall_infill_order",
    "top_shell_layers", "bottom_shell_layers", "top_surface_pattern", "bottom_surface_pattern",
    "sparse_infill_density", "sparse_infill_pattern", "infill_wall_overlap",
    "enable_support", "support_type", "support_style", "support_threshold_angle",
    "support_on_build_plate_only", "support_top_z_distance", "support_bottom_z_distance",
    "support_interface_top_layers", "support_interface_spacing",
    "brim_type", "brim_width", "brim_object_gap",
    "elefant_foot_compensation", "xy_hole_compensation", "xy_contour_compensation",
    "outer_wall_speed", "inner_wall_speed", "initial_layer_speed", "initial_layer_infill_speed",
    "top_surface_speed", "sparse_infill_speed", "internal_solid_infill_speed",
    "travel_speed", "outer_wall_acceleration", "inner_wall_acceleration",
    "seam_position", "seam_slope_type", "seam_gap",
    "enable_prime_tower", "prime_tower_width", "prime_tower_brim_width",
    "flush_into_infill", "flush_into_objects", "reduce_crossing_wall",
    "only_one_wall_top", "only_one_wall_first_layer", "ironing_type", "detect_thin_wall",
    "ensure_vertical_shell_thickness", "fuzzy_skin", "spiral_mode",
]

# Scalar string process keys in OrcaSlicer 2.5.2 (Bambu Studio 2.8+ may export them as 1-element lists)
ORCA_SCALAR_PROCESS_KEYS = {
    "outer_wall_speed", "inner_wall_speed", "initial_layer_speed", "initial_layer_infill_speed",
    "top_surface_speed", "sparse_infill_speed", "internal_solid_infill_speed",
    "bridge_speed", "gap_infill_speed", "travel_speed", "overhang_1_4_speed",
    "overhang_2_4_speed", "overhang_3_4_speed", "overhang_4_4_speed",
    "outer_wall_acceleration", "inner_wall_acceleration", "initial_layer_acceleration",
    "top_surface_acceleration", "default_acceleration", "travel_acceleration",
    "layer_height", "initial_layer_print_height", "line_width", "initial_layer_line_width",
    "outer_wall_line_width", "inner_wall_line_width", "top_surface_line_width",
    "sparse_infill_line_width", "internal_solid_infill_line_width",
    "wall_loops", "top_shell_layers", "bottom_shell_layers",
    "elefant_foot_compensation", "xy_hole_compensation", "xy_contour_compensation",
    "brim_width", "brim_object_gap", "prime_tower_width", "prime_tower_brim_width",
}


def _resolve_printer_entry(target_printer: str):
    key = str(target_printer or "").strip()
    if key in ANYCUBIC_PRINTERS:
        return key, ANYCUBIC_PRINTERS[key]
    return ORCA_MACHINE_SYSTEM, ANYCUBIC_PRINTERS[ORCA_MACHINE_SYSTEM]


def _pick_process_base(printer_entry: dict, layer_h: float) -> str:
    candidates = printer_entry.get("processes") or [(0.20, printer_entry["machine"]["default_print_profile"])]
    return min(candidates, key=lambda c: abs(c[0] - layer_h))[1]


def _stock_filament_for_type(printer_entry: dict, ftype: str) -> str:
    fmap = printer_entry.get("filaments") or STOCK_FILAMENT_MAP
    key = str(ftype or "PLA").strip().upper()
    if key in fmap:
        return fmap[key]
    if key.startswith("PLA"):
        return fmap.get("PLA", "Generic PLA @Anycubic")
    if key.startswith("PETG"):
        return fmap.get("PETG", "Generic PETG @Anycubic")
    if key.startswith("TPU") or key.startswith("PEBA"):
        return fmap.get("TPU", "Generic TPU @Anycubic")
    return fmap.get("PLA", "Generic PLA @Anycubic")


def _read_local_cloud_bridge(printer_id: str = ORCA_MACHINE_SYSTEM):
    """Read local preset_name, print_host, and printhost_apikey from user's Anycubic Cloud preset if accessible."""
    candidates = []
    fallback_host = "127.0.0.1:5766"
    try:
        roots = []
        appdata = os.environ.get("APPDATA")
        if appdata:
            roots.append(os.path.join(appdata, "OrcaSlicer"))
        home = os.path.expanduser("~")
        roots.append(os.path.join(home, "Library", "Application Support", "OrcaSlicer"))
        roots.append(os.path.join(home, ".config", "OrcaSlicer"))
        for root in roots:
            if not os.path.isdir(root):
                continue
            for p in glob.glob(os.path.join(root, "user", "*", "machine", "*Anycubic Cloud*.json")):
                candidates.append(p)
        candidates.sort(key=lambda x: (1 if os.sep + "default" + os.sep in x else 0, -os.path.getmtime(x)))
        for p in candidates:
            with open(p, "r", encoding="utf-8") as fh:
                cfg = json.load(fh)
            apikey = str(cfg.get("printhost_apikey") or "").strip()
            host = str(cfg.get("print_host") or "127.0.0.1:5766").strip()
            name = str(cfg.get("printer_settings_id") or cfg.get("name") or "").strip()
            inherits = str(cfg.get("inherits") or "").strip()
            if inherits == printer_id or name.startswith(printer_id):
                return (name or printer_id), host, apikey
    except Exception:
        pass
    return printer_id, fallback_host, ""


def _parse_printable_area_bounds(area):
    if not isinstance(area, list) or not area:
        return (0.0, 256.0, 0.0, 256.0)
    xs, ys = [], []
    for pt in area:
        if isinstance(pt, str) and "x" in pt.lower():
            try:
                x_s, y_s = pt.lower().split("x", 1)
                xs.append(float(x_s))
                ys.append(float(y_s))
            except ValueError:
                pass
    if len(xs) >= 2 and len(ys) >= 2:
        w = max(xs) - min(xs)
        h = max(ys) - min(ys)
        if w > 50 and h > 50:
            return (min(xs), max(xs), min(ys), max(ys))
    return (0.0, 256.0, 0.0, 256.0)


PLATE_GAP_FACTOR = 1.2


def _center_3dmodel_xml(model_xml: str, src_bounds, dst_bounds) -> str:
    smin_x, smax_x, smin_y, smax_y = src_bounds
    dmin_x, dmax_x, dmin_y, dmax_y = dst_bounds
    src_w = smax_x - smin_x
    src_h = smax_y - smin_y
    dst_w = dmax_x - dmin_x
    dst_h = dmax_y - dmin_y
    src_cx = (smin_x + smax_x) / 2.0
    src_cy = (smin_y + smax_y) / 2.0
    dst_cx = (dmin_x + dmax_x) / 2.0
    dst_cy = (dmin_y + dmax_y) / 2.0
    dx = dst_cx - src_cx
    dy = dst_cy - src_cy
    if abs(dx) < 0.5 and abs(dy) < 0.5 and abs(dst_w - src_w) < 0.5 and abs(dst_h - src_h) < 0.5:
        return model_xml
    pitch_x_src = src_w * PLATE_GAP_FACTOR
    pitch_x_dst = dst_w * PLATE_GAP_FACTOR
    pitch_y_src = src_h * PLATE_GAP_FACTOR
    pitch_y_dst = dst_h * PLATE_GAP_FACTOR

    def _shift_item(m):
        prefix, tf_str, suffix = m.group(1), m.group(2), m.group(3)
        parts = tf_str.split()
        if len(parts) != 12:
            return m.group(0)
        try:
            tx = float(parts[9])
            ty = float(parts[10])
        except ValueError:
            return m.group(0)
        col = 0 if (smin_x - 10.0) <= tx <= (smax_x + 10.0) else int(round((tx - src_cx) / pitch_x_src))
        row = 0 if (smin_y - 10.0) <= ty <= (smax_y + 10.0) else int(round((ty - src_cy) / pitch_y_src))
        tx += col * (pitch_x_dst - pitch_x_src) + dx
        ty += row * (pitch_y_dst - pitch_y_src) + dy
        parts[9] = f"{tx:.6f}".rstrip("0").rstrip(".") or "0"
        parts[10] = f"{ty:.6f}".rstrip("0").rstrip(".") or "0"
        return prefix + " ".join(parts) + suffix

    b_start = model_xml.find("<build")
    b_end = model_xml.find("</build>", b_start) if b_start >= 0 else -1
    if b_start < 0 or b_end < 0:
        return model_xml
    build_seg = model_xml[b_start:b_end + 8]
    build_seg = re.sub(r'(<item\b[^>]*\btransform=")([^"]+)(")', _shift_item, build_seg)
    return model_xml[:b_start] + build_seg + model_xml[b_end + 8:]


WIDTH_KEYS = (
    "line_width", "initial_layer_line_width", "outer_wall_line_width",
    "inner_wall_line_width", "top_surface_line_width", "sparse_infill_line_width",
    "internal_solid_infill_line_width", "support_line_width", "bridge_line_width",
    "skin_infill_line_width", "skeleton_infill_line_width",
)
PROCESS_KEYS = set(CREATOR_PROCESS_KEYS) | ORCA_SCALAR_PROCESS_KEYS | set(WIDTH_KEYS) | {
    "top_shell_thickness", "bottom_shell_thickness", "support_speed",
    "support_interface_speed", "support_object_xy_distance", "support_interface_pattern",
    "support_base_pattern", "support_base_pattern_spacing", "support_interface_bottom_layers",
    "sparse_infill_acceleration", "internal_solid_infill_acceleration", "bridge_acceleration",
    "small_perimeter_speed", "small_perimeter_threshold", "enable_overhang_speed",
    "accel_to_decel_enable", "accel_to_decel_factor", "initial_layer_travel_acceleration",
    "infill_direction", "infill_combination", "ironing_speed", "ironing_flow",
    "ironing_spacing", "fuzzy_skin_thickness", "fuzzy_skin_point_distance",
    "skirt_loops", "skirt_height", "skirt_distance", "raft_layers", "print_sequence",
}
FILAMENT_KEYS = (
    "filament_type", "filament_colour", "filament_max_volumetric_speed",
    "filament_flow_ratio", "filament_density", "filament_cost", "filament_vendor",
    "nozzle_temperature", "nozzle_temperature_initial_layer", "hot_plate_temp",
    "hot_plate_temp_initial_layer", "textured_plate_temp", "textured_plate_temp_initial_layer",
    "fan_min_speed", "fan_max_speed", "enable_pressure_advance", "pressure_advance",
    "filament_z_hop", "filament_retraction_length", "filament_retraction_speed",
    "slow_down_layer_time", "slow_down_min_speed",
)


def _slots(value):
    if isinstance(value, (list, tuple)):
        return list(value)
    if not value:
        return []
    return [v.strip() for v in re.split(r"[,;]", str(value))]


def _number(value, default=0):
    try:
        value = float(_slots(value)[0])
        return value if math.isfinite(value) and value > 0 else default
    except (IndexError, ValueError, TypeError):
        return default


def _family(value):
    match = re.search(r"(?<![A-Z])(?:PETG|PCTG|PLA|ABS|ASA|TPU|PVA|PA(?:6|12|66)?|PC|PET|PEBA|HIPS|PP)(?![A-Z])", str(value).upper())
    return match.group() if match else str(value).strip().upper()


def _rgb(value):
    if re.fullmatch(r"#[a-fA-F0-9]{6}(?:[a-fA-F0-9]{2})?", str(value)):
        return tuple(int(value[i:i+2], 16) for i in (1, 3, 5))
    return None


def _match_filaments(proj, active, printer, types, colours, choices):
    live = (active or {}).get("values", {})
    names = (active or {}).get("filaments", [])
    material = _slots(live.get("filament_type"))
    palette = _slots(live.get("filament_colour"))
    families = [_family(material[i] if i < len(material) else name) for i, name in enumerate(names)]
    mapping, result, used = [], [], set()
    for i, kind in enumerate(types):
        family = _family(kind)
        candidates = [j for j, value in enumerate(families) if value == family]
        rgb = _rgb(colours[i])
        def rank(j):
            color = _rgb(palette[j]) if j < len(palette) else None
            distance = sum((a-b)**2 for a, b in zip(rgb, color)) if color and rgb else 200000
            return distance, j in used, j != i, j
        available = [j for j in candidates if j not in used]
        selected = min(available, key=rank) if available else -1
        if str(i) in choices:
            selected = int(choices[str(i)])
            if selected != -1 and selected not in candidates:
                raise ValueError("Invalid filament selection / Filamento incompatível")
        stock = _stock_filament_for_type(printer, kind)
        if _family(stock.split("@")[0]) != family:
            stock = "Generic " + kind
        profile = names[selected] if selected >= 0 else stock
        if selected >= 0:
            used.add(selected)
        mapping.append(selected)
        result.append(dict(type=kind, color=colours[i], profile=profile, slot=selected,
                           missing=bool(active and selected < 0), stock=stock,
                           options=[dict(slot=j, name=names[j], color=palette[j] if j < len(palette) else "") for j in candidates]))
    for key in FILAMENT_KEYS:
        if key in ("filament_type", "filament_colour"):
            continue
        values = _slots(live.get(key))
        source = proj.get(key)
        if not values:
            continue
        if not isinstance(source, list) or len(source) != len(types):
            if any(slot < 0 or slot >= len(values) for slot in mapping):
                continue
            source = [""] * len(types)
            proj[key] = source
        for i, slot in enumerate(mapping):
            if 0 <= slot < len(values) and values[slot] not in ("", None):
                source[i] = str(values[slot])
    return result


def _adapt(proj, original, target, adapt, values):
    changes = []
    def change(key, value):
        before = proj.get(key, "")
        if str(before) != str(value):
            changes.append([key, str(before), str(value)])
            proj[key] = str(value)
    mismatch = bool(original and abs(original-target) > 0.001)
    height = _number(proj.get("layer_height"), 0.2)
    wide = any(_number(proj.get(k)) > target*1.5 for k in WIDTH_KEYS)
    review = mismatch or wide or height > target*0.8
    if not adapt or not review:
        return review, changes
    old_width = _number(proj.get("line_width"), original)
    for key in ("layer_height", "initial_layer_print_height"):
        if _number(proj.get(key)) > target*0.8:
            change(key, round(target*0.65, 3))
    height = _number(proj.get("layer_height"), 0.2)
    width = round(target*1.25, 3)
    for key in WIDTH_KEYS:
        old = _number(proj.get(key))
        if old and (old > target*1.5 or (mismatch and (old > target*1.35 or old < target*0.85))):
            reference = _number(values.get(key))
            if not target*0.85 <= reference <= target*1.5:
                reference = width
            change(key, reference)
    walls = int(_number(proj.get("wall_loops"), 2))
    if mismatch and original > target and walls == 2 and old_width > width and not values:
        change("wall_loops", 3)
    limits = [_number(v) for v in _slots(proj.get("filament_max_volumetric_speed"))]
    limit = min([v for v in limits if v] or [10])
    for key, maximum in (("outer_wall_speed", 85), ("inner_wall_speed", 110),
                          ("gap_infill_speed", 90), ("top_surface_speed", 75),
                          ("internal_solid_infill_speed", 110), ("sparse_infill_speed", 100)):
        speed = _number(proj.get(key))
        if speed:
            line = _number(proj.get(key.replace("_speed", "_line_width")), width)
            safe = max(1, int(limit / (line * height)))
            if speed > min(maximum, safe):
                change(key, min(maximum, safe))
    return review, changes


def _plate_info(xml):
    if not xml:
        return []
    root = ET.fromstring(xml)
    objects = {}
    for obj in root.findall("object"):
        settings = {v.get("key"): v.get("value") for v in obj.findall("metadata")}
        ids = {int(v.get("value")) for v in obj.iter("metadata")
               if v.get("key") == "extruder" and v.get("value", "").isdigit() and int(v.get("value"))}
        objects[obj.get("id")] = dict(name=settings.get("name", ""), slots=sorted(ids or {1}),
            overrides=sorted(k for k in settings if k in PROCESS_KEYS))
    plates = []
    for idx, plate in enumerate(root.findall("plate"), 1):
        items = []
        for instance in plate.findall("model_instance"):
            ref = instance.find("metadata[@key='object_id']")
            if ref is not None:
                oid = ref.get("value")
                items.append(dict(id=oid, **objects.get(oid, dict(name="", slots=[], overrides=[]))))
        if items:
            plates.append(dict(id=idx, items=items))
    return plates


def _strip_connection(data):
    for key in list(data):
        if key.lower().startswith(("printhost_", "print_host", "host_type", "api_key", "apikey", "access_code", "password", "authorization", "auth_token")):
            data.pop(key)
        elif isinstance(data[key], dict):
            _strip_connection(data[key])
        elif isinstance(data[key], list):
            for item in data[key]:
                if isinstance(item, dict):
                    _strip_connection(item)


def convert_3mf_bytes(raw_bytes: bytes, filename: str = "project.3mf", use_cloud_preset: bool = False, flush_mode: str = "keep", target_printer: str = ORCA_MACHINE_SYSTEM,
                      process_mode="creator", adapt=True, share=False, choices=None):
    """Convert a MakerWorld/Bambu .3mf payload to a stock Anycubic printer for OrcaSlicer 2.5.2.

    Returns ``(converted_bytes, summary_dict)``.
    """
    if process_mode not in ("creator", "active"):
        raise ValueError("Invalid process / Processo inválido")
    if not raw_bytes:
        raise ValueError("Empty .3mf file.")

    active_orca = None
    if str(target_printer or "").strip() == ACTIVE_ORCA_SENTINEL:
        active_orca = _read_active_orca_profiles()
        if not active_orca.get("found") or not active_orca.get("machine"):
            raise ValueError("Could not detect active OrcaSlicer profiles in OrcaSlicer.conf. Please select a target printer manually.")
        # Resolve the selected Anycubic model before applying any overrides.
        base_candidate = active_orca.get("inherits") or active_orca.get("machine")
        matched_key = None
        for cand in (base_candidate, active_orca.get("machine")):
            if cand in ANYCUBIC_PRINTERS:
                matched_key = cand
                break
        if not matched_key:
            low_cand = (base_candidate + " " + active_orca.get("machine")).lower()
            for pid in sorted(ANYCUBIC_PRINTERS, key=len, reverse=True):
                if pid.lower() in low_cand or pid.replace(" 0.4 nozzle", "").lower() in low_cand:
                    matched_key = pid
                    break
        if not matched_key:
            raise ValueError("Select the Anycubic printer manually / Selecione a impressora Anycubic manualmente")
        printer_id, printer_entry = _resolve_printer_entry(matched_key)
        machine_spec = copy.deepcopy(printer_entry["machine"])
        for ok, ov in (active_orca.get("machine_overrides") or {}).items():
            machine_spec[ok] = copy.deepcopy(ov)
        printer_slug = re.sub(r"[^a-z0-9]+", "_", active_orca["machine"].lower()).strip("_")[:40] or printer_entry["slug"]
    else:
        printer_id, printer_entry = _resolve_printer_entry(target_printer)
        machine_spec = copy.deepcopy(printer_entry["machine"])
        printer_slug = printer_entry["slug"]

    files = {}
    with zipfile.ZipFile(io.BytesIO(raw_bytes), "r") as zf:
        for name in zf.namelist():
            files[name] = zf.read(name)

    if "Metadata/project_settings.config" not in files:
        raise ValueError("Metadata/project_settings.config not found. This .3mf may contain only raw 3D geometry without slicer settings.")

    proj = json.loads(files["Metadata/project_settings.config"].decode("utf-8"))
    source_nozzle = _number(proj.get("nozzle_diameter"), _number(proj.get("printer_variant")))
    if not source_nozzle:
        match = re.search(r"(0[.]\d+)\s*(?:mm|nozzle)", str(proj.get("printer_settings_id", "")), re.I)
        if match:
            source_nozzle = float(match[1])
    nozzle = _number(machine_spec.get("nozzle_diameter"), _number(machine_spec.get("printer_variant"), 0.4))
    values = (active_orca or {}).get("values", {})
    if process_mode == "active":
        if not active_orca or not active_orca.get("process") or not all(
            key in values for key in ("layer_height", "wall_loops", "sparse_infill_density", "outer_wall_speed")
        ):
            raise ValueError("Live process unavailable / Processo ativo indisponível")
        for key in PROCESS_KEYS:
            if key in values:
                proj[key] = copy.deepcopy(values[key])
    original_printer = str(proj.get("printer_model") or proj.get("printer_settings_id") or "Unknown")
    src_bounds = _parse_printable_area_bounds(proj.get("printable_area"))
    dst_bounds = _parse_printable_area_bounds(machine_spec.get("printable_area"))

    # 1. Update 3D/3dmodel.model metadata to OrcaSlicer 2.5.2 and center plates onto target bed
    if "3D/3dmodel.model" in files:
        model_xml = files["3D/3dmodel.model"].decode("utf-8", errors="ignore")
        model_xml = re.sub(r"BambuStudio-[\d\.]+", f"BambuStudio-{ORCA_CLIENT_VERSION}", model_xml)
        if 'name="OrcaSlicer"' not in model_xml:
            model_xml = model_xml.replace(
                f'<metadata name="Application">BambuStudio-{ORCA_CLIENT_VERSION}</metadata>',
                f'<metadata name="Application">BambuStudio-{ORCA_CLIENT_VERSION}</metadata>\n <metadata name="OrcaSlicer">{ORCA_VERSION}</metadata>',
                1,
            )
        model_xml = _center_3dmodel_xml(model_xml, src_bounds, dst_bounds)
        files["3D/3dmodel.model"] = model_xml.encode("utf-8")

    # 2. Update Metadata/slice_info.config to OrcaSlicer 2.5.2
    files["Metadata/slice_info.config"] = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<config>\n'
        '  <header>\n'
        '    <header_item key="X-BBL-Client-Type" value="slicer"/>\n'
        f'    <header_item key="X-BBL-Client-Version" value="{ORCA_CLIENT_VERSION}"/>\n'
        f'    <header_item key="OrcaSlicer-Version" value="{ORCA_VERSION}"/>\n'
        '  </header>\n'
        '</config>\n'
    ).encode("utf-8")

    # 3. Detect filament count
    num_filaments = 1
    for key in ("filament_colour", "filament_type", "filament_settings_id"):
        val = proj.get(key)
        if isinstance(val, list) and len(val) > num_filaments:
            num_filaments = len(val)

    # 4. Determine closest stock process base from creator's layer_height
    layer_h_raw = proj.get("layer_height", 0.20)
    if isinstance(layer_h_raw, list):
        layer_h_raw = layer_h_raw[0] if layer_h_raw else 0.20
    try:
        layer_h = float(layer_h_raw)
    except (ValueError, TypeError):
        layer_h = 0.20
    if active_orca and active_orca.get("process"):
        base_proc_name = active_orca["process"]
    else:
        base_proc_name = _pick_process_base(printer_entry, layer_h)

    # 5. Apply target Anycubic machine specs (keep creator print settings intact)
    proj["version"] = ORCA_CLIENT_VERSION
    for k, v in machine_spec.items():
        proj[k] = copy.deepcopy(v)

    proj["printer_model"] = machine_spec.get("printer_model", printer_id.replace(" 0.4 nozzle", ""))
    proj["printer_settings_id"] = active_orca["machine"] if active_orca else printer_id
    proj["printer_technology"] = "FFF"
    proj["printer_variant"] = str(machine_spec.get("printer_variant") or "0.4")
    proj["curr_bed_type"] = proj.get("curr_bed_type", "Textured PEI Plate")
    if use_cloud_preset and not share:
        connection = (active_orca or {}).get("machine_overrides", {})
        if connection.get("print_host") and connection.get("printhost_apikey"):
            cloud_name = active_orca["machine"]
            cloud_host = connection["print_host"]
            cloud_apikey = connection["printhost_apikey"]
        else:
            cloud_name, cloud_host, cloud_apikey = _read_local_cloud_bridge(printer_id)
        if not active_orca:
            proj["printer_settings_id"] = cloud_name
        proj["host_type"] = "octoprint"
        proj["print_host"] = cloud_host
        if cloud_apikey:
            proj["printhost_apikey"] = cloud_apikey
        else:
            proj.pop("printhost_apikey", None)
    elif not share and active_orca and active_orca.get("machine_overrides", {}).get("print_host"):
        # Never reuse a key embedded in the source project.
        if not active_orca["machine_overrides"].get("printhost_apikey"):
            proj.pop("printhost_apikey", None)
    else:
        proj.pop("host_type", None)
        proj.pop("printhost_apikey", None)
        proj.pop("print_host", None)

    if share:
        _strip_connection(proj)
        if active_orca:
            proj["printer_settings_id"] = printer_id
    # 6. Normalize Bambu Studio 2.8+ scalar fields & model overrides
    for k in ORCA_SCALAR_PROCESS_KEYS:
        if k in proj and isinstance(proj[k], list):
            proj[k] = str(proj[k][0]) if proj[k] else ""

    # Safety clamp only if creator travel speed exceeds target hardware ceiling
    try:
        sx_list = machine_spec.get("machine_max_speed_x") or ["450"]
        sy_list = machine_spec.get("machine_max_speed_y") or ["450"]
        max_spd = min(float(sx_list[0]), float(sy_list[0]))
        if float(proj.get("travel_speed", max_spd)) > max_spd:
            proj["travel_speed"] = str(int(max_spd))
    except (ValueError, TypeError):
        pass

    if proj.get("ensure_vertical_shell_thickness") == "enabled":
        proj["ensure_vertical_shell_thickness"] = "ensure_all"

    if "Metadata/model_settings.config" in files:
        ms_xml = files["Metadata/model_settings.config"].decode("utf-8", errors="ignore")
        if "ensure_vertical_shell_thickness" in ms_xml:
            ms_xml = re.sub(
                r'(<metadata\s+key="ensure_vertical_shell_thickness"\s+value=")enabled(")',
                r"\1ensure_all\2",
                ms_xml,
            )
            files["Metadata/model_settings.config"] = ms_xml.encode("utf-8")

    # 7. Preserve original filament colors & types, mapped to target Anycubic filament presets
    for ac_only in (
        "nozzle_temperature_BRASS", "nozzle_temperature_HS",
        "nozzle_temperature_initial_layer_BRASS", "nozzle_temperature_initial_layer_HS",
    ):
        proj.pop(ac_only, None)

    orig_colours = proj.get("filament_colour") if isinstance(proj.get("filament_colour"), list) else []
    orig_types = proj.get("filament_type") if isinstance(proj.get("filament_type"), list) else []
    colours = (orig_colours + ["#A7A9AA"] * num_filaments)[:num_filaments]
    types = (orig_types + ["PLA"] * num_filaments)[:num_filaments]
    mapping = _match_filaments(proj, active_orca, printer_entry, types, colours, choices or {})
    stock_fil_ids = [item["profile"] for item in mapping]

    for k, v in list(proj.items()):
        if k.startswith("filament_") and isinstance(v, list) and len(v) != num_filaments and k not in ("filament_colour", "filament_type", "filament_settings_id"):
            base_item = v[0] if v else ""
            proj[k] = [base_item] * num_filaments

    proj["filament_colour"] = colours
    proj["filament_type"] = types
    proj["filament_settings_id"] = stock_fil_ids
    if not active_orca:
        proj["filament_vendor"] = ["Anycubic"] * num_filaments
    proj["nozzle_diameter"] = [str(nozzle)]
    proj["printer_variant"] = str(nozzle)
    review, changes = _adapt(proj, source_nozzle, nozzle, adapt, values if process_mode == "active" else {})
    layer_h = _number(proj.get("layer_height"), layer_h)
    if not active_orca or not active_orca.get("process"):
        base_proc_name = _pick_process_base(printer_entry, layer_h)

    # Slope Lift compatibility: never leave filament_z_hop = "0" when machine uses Slope Lift
    zhop_type = (machine_spec.get("z_hop_types") or ["Auto Lift"])[0]
    if "slope" in str(zhop_type).lower():
        if isinstance(proj.get("filament_z_hop"), list):
            proj["filament_z_hop"] = ["0.2" if str(v) == "0" else str(v) for v in proj["filament_z_hop"]]
        else:
            proj["filament_z_hop"] = ["0.2"] * num_filaments

    if num_filaments > 1:
        fvm = proj.get("flush_volumes_matrix")
        if not isinstance(fvm, list) or len(fvm) != num_filaments * num_filaments:
            proj["flush_volumes_matrix"] = [
                "0" if r == c else "350"
                for r in range(num_filaments)
                for c in range(num_filaments)
            ]
        proj["flush_volumes_vector"] = ["140"] * (num_filaments * 2)
        if flush_mode == "1.0":
            proj["flush_multiplier"] = ["1.0"]
        elif flush_mode == "1.15":
            proj["flush_multiplier"] = ["1.15"]
        elif "flush_multiplier" not in proj:
            proj["flush_multiplier"] = ["1.0"]

    # 8. Process identification & system inheritance
    proj["print_settings_id"] = base_proc_name
    proj["print_compatible_printers"] = [printer_id]

    proc_diff_keys = sorted(k for k in PROCESS_KEYS if k in proj)
    proj["inherits_group"] = [base_proc_name] + stock_fil_ids + [printer_id]
    fil_diff_tag = "filament_z_hop" if ("slope" in str(zhop_type).lower()) else ""
    proj["different_settings_to_system"] = (
        [";".join(proc_diff_keys)]
        + [fil_diff_tag] * num_filaments
        + [""]
    )

    files["Metadata/project_settings.config"] = json.dumps(proj, indent=4, ensure_ascii=False).encode("utf-8")

    # Remove Bambu Studio / Anycubic Slicer Next per-plate setting overrides that conflict in OrcaSlicer
    for extra in list(files.keys()):
        if re.match(r"^Metadata/(process|machine|filament)_settings_\d+\.config$", extra) or re.match(r"^Metadata/plate_\d+\.json$", extra):
            del files[extra]

    if share:
        for name in list(files):
            if name.startswith("Metadata/") and name.endswith((".config", ".json")) and name != "Metadata/project_settings.config":
                if re.search(rb"(?i)printhost_|print_host|api_?key|access_code|password|auth_token", files[name]):
                    raise ValueError("Review credentials in " + name + " / Confira as credenciais")
    out_buf = io.BytesIO()
    with zipfile.ZipFile(out_buf, "w", compression=zipfile.ZIP_DEFLATED) as zw:
        for name, data in files.items():
            zw.writestr(name, data)

    base_name = os.path.basename(str(filename or "project.3mf"))
    stem, ext = os.path.splitext(base_name)
    if not ext.lower().endswith(".3mf"):
        ext = ".3mf"
    suffix = f"_{printer_slug}"
    out_name = f"{stem}{suffix}{ext}" if not stem.lower().endswith(suffix) else base_name

    if share:
        out_name = os.path.splitext(out_name)[0] + "_share.3mf"
    summary = {
        "nozzle": nozzle, "source_nozzle": source_nozzle, "review": review, "changes": changes,
        "plates": _plate_info(files.get("Metadata/model_settings.config")),
        "share": share, "has_key": bool(proj.get("printhost_apikey")), "cloud": use_cloud_preset,
        "bounds": dst_bounds, "height": _number(machine_spec.get("printable_height")),
        "capacity": 4 if "Kobra X" in printer_id else None,
        "source_printer": original_printer,
        "target_printer": proj["printer_settings_id"],
        "process_base": base_proc_name,
        "layer_height": f"{layer_h:.2f} mm",
        "infill_density": str(proj.get("sparse_infill_density") or "-"),
        "supports_enabled": str(proj.get("enable_support") or "0") in ("1", "true", "True"),
        "num_filaments": num_filaments,
        "filaments": mapping,
        "output_filename": out_name,
    }
    return out_buf.getvalue(), summary


PROCESS_LABELS = {
    "accel_to_decel_enable": ('decel',),
    "accel_to_decel_factor": ('decel', 'factor'),
    "bottom_shell_layers": ('bottom', 'layers'),
    "bottom_shell_thickness": ('bottom', 'thick'),
    "bottom_surface_pattern": ('bottom', 'pattern'),
    "bridge_acceleration": ('bridge', 'accel'),
    "bridge_line_width": ('bridge', 'width'),
    "bridge_speed": ('bridge', 'speed'),
    "brim_object_gap": ('brim', 'gapSize'),
    "brim_type": ('brim', 'kind'),
    "brim_width": ('brim', 'width'),
    "default_acceleration": ('default', 'accel'),
    "detect_thin_wall": ('thin',),
    "elefant_foot_compensation": ('foot',),
    "enable_overhang_speed": ('overhang', 'speed'),
    "enable_prime_tower": ('tower',),
    "enable_support": ('kSup',),
    "ensure_vertical_shell_thickness": ('vertical',),
    "flush_into_infill": ('flushIn',),
    "flush_into_objects": ('flushObj',),
    "fuzzy_skin": ('fuzzy',),
    "fuzzy_skin_point_distance": ('fuzzy', 'points'),
    "fuzzy_skin_thickness": ('fuzzy', 'thick'),
    "gap_infill_speed": ('gap', 'speed'),
    "infill_combination": ('combine',),
    "infill_direction": ('infill', 'direction'),
    "infill_wall_overlap": ('infill', 'overlap'),
    "initial_layer_acceleration": ('first', 'accel'),
    "initial_layer_infill_speed": ('first', 'infill', 'speed'),
    "initial_layer_line_width": ('first', 'width'),
    "initial_layer_print_height": ('first', 'height'),
    "initial_layer_speed": ('first', 'speed'),
    "initial_layer_travel_acceleration": ('first', 'travel', 'accel'),
    "inner_wall_acceleration": ('inner', 'accel'),
    "inner_wall_line_width": ('inner', 'width'),
    "inner_wall_speed": ('inner', 'speed'),
    "internal_solid_infill_acceleration": ('solid', 'accel'),
    "internal_solid_infill_line_width": ('solid', 'width'),
    "internal_solid_infill_speed": ('solid', 'speed'),
    "ironing_flow": ('iron', 'flow'),
    "ironing_spacing": ('iron', 'spacing'),
    "ironing_speed": ('iron', 'speed'),
    "ironing_type": ('iron', 'kind'),
    "layer_height": ('height',),
    "line_width": ('width',),
    "only_one_wall_first_layer": ('first', 'one'),
    "only_one_wall_top": ('top', 'one'),
    "outer_wall_acceleration": ('outer', 'accel'),
    "outer_wall_line_width": ('outer', 'width'),
    "outer_wall_speed": ('outer', 'speed'),
    "overhang_1_4_speed": ('overhang', '25%', 'speed'),
    "overhang_2_4_speed": ('overhang', '50%', 'speed'),
    "overhang_3_4_speed": ('overhang', '75%', 'speed'),
    "overhang_4_4_speed": ('overhang', '100%', 'speed'),
    "prime_tower_brim_width": ('tower', 'brim', 'width'),
    "prime_tower_width": ('tower', 'width'),
    "print_sequence": ('sequence',),
    "raft_layers": ('raft', 'layers'),
    "reduce_crossing_wall": ('crossing',),
    "seam_gap": ('seam', 'gapSize'),
    "seam_position": ('seam',),
    "seam_slope_type": ('seam', 'slope'),
    "skeleton_infill_line_width": ('skeleton', 'width'),
    "skin_infill_line_width": ('skin', 'width'),
    "skirt_distance": ('skirt', 'distance'),
    "skirt_height": ('skirt', 'height'),
    "skirt_loops": ('skirt', 'loops'),
    "small_perimeter_speed": ('small', 'speed'),
    "small_perimeter_threshold": ('small', 'threshold'),
    "sparse_infill_acceleration": ('infill', 'accel'),
    "sparse_infill_density": ('infill', 'density'),
    "sparse_infill_line_width": ('infill', 'width'),
    "sparse_infill_pattern": ('infill', 'pattern'),
    "sparse_infill_speed": ('infill', 'speed'),
    "spiral_mode": ('spiral',),
    "support_base_pattern": ('kSup', 'base', 'pattern'),
    "support_base_pattern_spacing": ('kSup', 'base', 'spacing'),
    "support_bottom_z_distance": ('kSup', 'bottom', 'distance'),
    "support_interface_bottom_layers": ('kSup', 'interface', 'bottom', 'layers'),
    "support_interface_pattern": ('kSup', 'interface', 'pattern'),
    "support_interface_spacing": ('kSup', 'interface', 'spacing'),
    "support_interface_speed": ('kSup', 'interface', 'speed'),
    "support_interface_top_layers": ('kSup', 'interface', 'top', 'layers'),
    "support_line_width": ('kSup', 'width'),
    "support_object_xy_distance": ('kSup', 'XY', 'distance'),
    "support_on_build_plate_only": ('kSup', 'bed'),
    "support_speed": ('kSup', 'speed'),
    "support_style": ('kSup', 'style'),
    "support_threshold_angle": ('kSup', 'angle'),
    "support_top_z_distance": ('kSup', 'top', 'distance'),
    "support_type": ('kSup', 'kind'),
    "top_shell_layers": ('top', 'layers'),
    "top_shell_thickness": ('top', 'thick'),
    "top_surface_acceleration": ('top', 'accel'),
    "top_surface_line_width": ('top', 'width'),
    "top_surface_pattern": ('top', 'pattern'),
    "top_surface_speed": ('top', 'speed'),
    "travel_acceleration": ('travel', 'accel'),
    "travel_speed": ('travel', 'speed'),
    "wall_generator": ('walls', 'generator'),
    "wall_infill_order": ('walls', 'infill', 'order'),
    "wall_loops": ('walls',),
    "wall_sequence": ('walls', 'order'),
    "xy_contour_compensation": ('XY', 'contour'),
    "xy_hole_compensation": ('XY', 'hole'),
}


def verify_process_translations():
    """Check all supported process settings without an active OrcaSlicer session."""
    catalog = json.loads(PAGE_HTML.split("  const TEXTS = ", 1)[1].split(";\n  const tr=", 1)[0])
    missing = []
    for language in ("en", "pt", "es", "de", "fr", "it", "zh", "ru", "ja"):
        texts = catalog.get(language, {})
        for parameter in sorted(PROCESS_KEYS):
            terms = PROCESS_LABELS.get(parameter)
            if not terms:
                missing.append(f"{language}: {parameter}")
                continue
            for term in terms:
                if term != "XY" and not term.endswith("%") and not texts.get(term, "").strip():
                    missing.append(f"{language}: {parameter} ({term})")
    if missing:
        raise ValueError("Missing translations:\n" + "\n".join(missing))


PAGE_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<style>
  :root {
    --bg: #1e1e21;
    --surface: #27272b;
    --surface-2: #2f2f35;
    --border: #3a3a42;
    --fg: #f1f5f9;
    --fg-muted: #94a3b8;
    --accent: #009688;
    --accent-hover: #00796b;
    --accent-soft: rgba(0, 150, 136, 0.14);
    --err: #f87171;
  }
  @media (prefers-color-scheme: light) {
    :root {
      --bg: #f5f5f7;
      --surface: #ffffff;
      --surface-2: #f1f3f5;
      --border: #d4d4d8;
      --fg: #18181b;
      --fg-muted: #52525b;
      --accent: #009688;
      --accent-hover: #00796b;
      --accent-soft: rgba(0, 150, 136, 0.10);
      --err: #dc2626;
    }
    .dropzone { background: #fafafa; }
    button:hover { border-color: #a1a1aa; }
    .error-box { color: #991b1b; }
  }
  * { box-sizing: border-box; }
  html, body {
    margin: 0; padding: 0;
    background: var(--bg); color: var(--fg);
    font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
    font-size: 13px;
  }
  .wrap {
    max-width: 760px;
    margin: 26px auto;
    padding: 0 20px;
  }
  .header {
    display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between;
    gap: 12px; margin-bottom: 18px;
  }
  .title-box h1 {
    margin: 0; font-size: 19px; font-weight: 700;
  }
  .title-box p {
    margin: 4px 0 0; font-size: 12.5px; color: var(--fg-muted);
  }
  .header-right { display: flex; align-items: center; gap: 8px; }
  .pill {
    font-size: 11px; padding: 4px 8px; border-radius: 999px;
    background: var(--surface-2); border: 1px solid var(--border); color: var(--fg-muted);
  }
  button, select {
    font-family: inherit; font-size: 12.5px; border-radius: 6px;
    border: 1px solid var(--border); background: var(--surface-2); color: var(--fg);
    padding: 6px 12px; cursor: pointer;
  }
  button:hover { border-color: #52525b; }
  button.primary {
    background: var(--accent); border-color: var(--accent); color: #fff; font-weight: 600;
  }
  button.primary:hover { background: var(--accent-hover); }
  .card {
    background: var(--surface); border: 1px solid var(--border);
    border-radius: 10px; padding: 16px; margin-bottom: 14px;
  }
  .opts-grid {
    display: grid; grid-template-columns: 1fr 1fr; gap: 12px;
  }
  .field label {
    display: block; font-size: 11.5px; color: var(--fg-muted); margin-bottom: 5px; font-weight: 600;
  }
  .field select { width: 100%; padding: 7px 10px; }
  .dropzone {
    border: 2px dashed var(--border); border-radius: 10px;
    padding: 36px 20px; text-align: center;
    background: rgba(255,255,255,0.02);
    transition: border-color 0.15s ease, background 0.15s ease;
    cursor: pointer;
  }
  .dropzone.drag {
    border-color: var(--accent);
    background: var(--accent-soft);
  }
  .dropzone h2 { margin: 8px 0 6px; font-size: 15px; }
  .dropzone p { margin: 0 0 14px; font-size: 12px; color: var(--fg-muted); }
  .error-box {
    display: none; padding: 10px 12px; border-radius: 8px;
    background: rgba(248, 113, 113, 0.14); border: 1px solid rgba(248, 113, 113, 0.45);
    color: #fecaca; margin-bottom: 14px; font-size: 12.5px;
  }
  .error-box.show { display: block; }
  .result-card { display: none; }
  .result-card.show { display: block; }
  .kv-grid {
    display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; margin: 12px 0;
  }
  .kv {
    background: var(--bg); border: 1px solid var(--border);
    border-radius: 7px; padding: 8px 10px;
  }
  .kv .k { font-size: 11px; color: var(--fg-muted); }
  .kv .v { font-size: 13px; font-weight: 600; margin-top: 2px; word-break: break-word; }
  #review { line-height: 1.55; font-size: 13px; overflow-wrap: anywhere; }
  #review details { padding: 10px 0; border-top: 1px solid var(--border); }
  #review summary { font-weight: 600; cursor: pointer; padding: 5px 0; }
  .review-heading { font-weight: 600; margin: 12px 0; }
  .plate-row, .mapping { display: grid; gap: 5px; padding: 8px 0; min-width: 0; }
  .mapping { width: 100%; grid-template-columns: minmax(95px, 1fr) minmax(0, 4fr); align-items: center; }
  .mapping select { width: 100%; min-width: 0; }
  .mapping small { grid-column: 1 / -1; }
  .plate-row small, #exportHint { color: var(--fg-muted); line-height: 1.5; }
  .warn, .plate-row small.warn { color: var(--err); }
  .fil-dot { display: inline-block; margin-right: 6px; }
  @media(max-width: 560px){ .opts-grid, .mapping { grid-template-columns: 1fr; } }
  .fil-row { display: flex; flex-wrap: wrap; gap: 6px; margin: 8px 0 14px; }
  .fil-chip {
    display: inline-flex; align-items: center; gap: 6px;
    padding: 4px 9px; border-radius: 999px; font-size: 11.5px; font-weight: 600;
    background: var(--bg); border: 1px solid var(--border);
  }
  .fil-dot {
    width: 11px; height: 11px; border-radius: 50%; border: 1px solid rgba(255,255,255,0.35);
  }
  #outName { overflow-wrap: anywhere; max-width: 100%; }
  .result-actions {
    display: flex; align-items: center; justify-content: space-between; gap: 10px;
    padding-top: 12px; border-top: 1px solid var(--border);
  }
</style>
</head>
<body>
<div class="wrap">
  <div class="header">
    <div class="title-box">
      <h1 id="tTitle">MakerWorld → Anycubic Printers</h1>
      <p id="tSub">Convert Bambu Lab / MakerWorld .3mf files to any Anycubic printer while preserving creator print settings.</p>
    </div>
    <div class="header-right">
      <span class="pill">v__PLUGIN_VERSION__</span>
      <select id="btnLang" aria-label="Language"><option value="en">English</option><option value="pt">Português</option><option value="es">Español</option><option value="de">Deutsch</option><option value="fr">Français</option><option value="it">Italiano</option><option value="zh">中文</option><option value="ru">Русский</option><option value="ja">日本語</option></select>
    </div>
  </div>

  <div class="card">
    <div class="opts-grid">
      <div class="field" style="grid-column: 1 / -1;">
        <label id="lblPrinter" for="selPrinter">Target Anycubic Printer</label>
        <select id="selPrinter">
          __PRINTER_OPTIONS__
        </select>
        <div id="activeProfileInfo" style="display:none; margin-top:6px; padding:7px 10px; border-radius:8px; background:rgba(20,184,166,0.10); border:1px solid rgba(20,184,166,0.35); font-size:11.5px; color:var(--fg); align-items:center; justify-content:space-between; gap:8px;">
          <span id="activeProfileText" style="line-height:1.4;">Detecting active OrcaSlicer profiles...</span>
          <button id="btnRefreshActive" type="button" style="padding:3px 8px; font-size:11px; flex-shrink:0;">↻</button>
        </div>
      </div>
      <div class="field">
        <label id="lblProcess" for="selProcess">Process</label>
        <select id="selProcess">
          <option id="optCreator" value="creator">Keep creator settings</option>
          <option id="optProcess" value="active">Use my active process</option>
        </select>
      </div>
      <div class="field">
        <label id="lblExport" for="selExport">Export</label>
        <select id="selExport">
          <option id="optLocal" value="local">For my computer</option>
          <option id="optShare" value="share">For sharing</option>
        </select>
      </div>
      <div class="field">
        <label id="lblTarget" for="selTarget">Profile Mode</label>
        <select id="selTarget">
          <option value="stock" id="optStock">Stock Factory Preset (USB / LAN)</option>
          <option value="cloud" id="optCloud">Anycubic Cloud Workbench (Auto API Key)</option>
        </select>
      </div>
      <div class="field">
        <label id="lblFlush" for="selFlush">Multi-Color Flush Multiplier</label>
        <select id="selFlush">
          <option value="keep" id="optKeep">Keep project original (Recommended)</option>
          <option id="optStandard" value="1.0">1.00 (Standard)</option>
          <option id="optLight" value="1.15">1.15 (Anti-bleed for light colors)</option>
        </select>
      </div>
      <div style="grid-column:1/-1">
        <label><input type="checkbox" id="adaptNozzle" checked> <span id="lblAdapt">Adapt to nozzle</span></label>
        <p id="exportHint"></p>
      </div>
    </div>
  </div>

  <div id="errBox" class="error-box"></div>

  <div class="card">
    <div id="dropZone" class="dropzone">
      <svg width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="#14b8a6" stroke-width="1.7" aria-hidden="true">
        <path d="M12 16V4m0 0l-4 4m4-4l4 4"/><path d="M20 16v2a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2v-2"/>
      </svg>
      <h2 id="dzTitle">Select a .3mf file from MakerWorld or Bambu Studio</h2>
      <p id="dzHint">Preserves layer height, walls, infill, supports, and multi-color painting.</p>
      <button id="btnPick" type="button" class="primary">Choose .3mf file</button>
      <input id="fileInput" type="file" accept=".3mf" style="display:none;">
    </div>
  </div>

  <div id="resultCard" class="card result-card">
    <strong id="resHead" style="font-size:14px;">Conversion complete!</strong>
    <div class="kv-grid">
      <div class="kv"><div class="k" id="kSrc">Original Printer</div><div class="v" id="vSrc">-</div></div>
      <div class="kv"><div class="k" id="kDst">Target Preset</div><div class="v" id="vDst">-</div></div>
      <div class="kv"><div class="k" id="kLayer">Layer Height / Infill</div><div class="v" id="vLayer">-</div></div>
      <div class="kv"><div class="k" id="kSup">Supports</div><div class="v" id="vSup">-</div></div>
    </div>
    <div style="font-size:11.5px; color:var(--fg-muted); font-weight:600;" id="kFils">Detected Filaments</div>
    <div id="filChips" class="fil-row"></div>
    <div id="review" aria-live="polite"></div>
    <div class="result-actions" style="flex-wrap:wrap">
      <span id="outName" style="font-size:12px; color:var(--fg-muted);"></span>
      <button id="btnSave" type="button">Save to Downloads</button>
      <button id="btnDownload" type="button" class="primary">Download .3mf</button>
    </div>
    <p id="saveStatus" role="status" style="overflow-wrap:anywhere"></p>
  </div>
</div>

<script>
(function () {
  var B = window.orca || { onMessage: function () {}, postMessage: function () {} };
  var lang = "en";
  try {
    var saved = localStorage.getItem("mw_kx_lang");
    if (["en","pt","es","de","fr","it","zh","ru","ja"].includes(saved)) lang = saved;
  } catch (e) {}

  var lastBlobUrl = null;
  var lastOutName = "converted_kobra_x.3mf";

  const TEXTS = {
  "en": {
    "tSub": "Convert MakerWorld and Bambu Studio projects for Anycubic printers.",
    "lblPrinter": "Target Anycubic printer",
    "optActiveOrca": "★ Use active OrcaSlicer profiles (Auto)",
    "lblProcess": "Process",
    "optCreator": "Keep creator settings",
    "optProcess": "Use my active process",
    "lblExport": "Export",
    "optLocal": "For my computer",
    "optShare": "For sharing",
    "lblTarget": "Connection",
    "optStock": "Factory preset (USB / LAN)",
    "optCloud": "Anycubic Cloud Workbench (Auto API Key)",
    "lblFlush": "Flush multiplier",
    "optKeep": "Keep original (recommended)",
    "optStandard": "1.00 (Standard)",
    "optLight": "1.15 (Light colors)",
    "lblAdapt": "Adapt line widths, layer heights and speeds to the nozzle",
    "dzTitle": "Select a .3mf file from MakerWorld or Bambu Studio",
    "dzHint": "Review the process, colors and plates before printing.",
    "btnPick": "Choose .3mf file",
    "resHead": "Review conversion",
    "kSrc": "Original printer",
    "kDst": "Target preset",
    "kLayer": "Layer height / Infill",
    "kSup": "Supports",
    "kFils": "Filament mapping",
    "btnDownload": "Download .3mf",
    "btnSave": "Save to Downloads",
    "supYes": "Enabled",
    "supNo": "Off globally",
    "converting": "Converting…",
    "saving": "Saving…",
    "saved": "Saved to",
    "denied": "Allow write access to Downloads in OrcaSlicer and your system settings.",
    "saveError": "Could not save. Check the Downloads folder and free space.",
    "language": "Language",
    "refresh": "Refresh active profiles",
    "reading": "Reading active profiles…",
    "missing": "Select an Anycubic printer manually.",
    "printer": "Printer",
    "filaments": "Filaments",
    "classic": "Classic Anycubic",
    "series": "Kobra 2 series",
    "multi": "Multicolor",
    "shareHint": "The copy removes the printer connection and API key.",
    "localHint": "Local files may contain an API key. Use sharing for other people.",
    "nozzle": "Nozzle",
    "shareCopy": "Sharing copy",
    "keyIncluded": "Local use · API key included",
    "changes": "Proposed changes",
    "checkNozzle": "Check nozzle settings",
    "disabled": "Adaptation disabled. Check widths, heights and speeds.",
    "noKey": "API key unavailable. Check the OrcaSlicer connection.",
    "noMatch": "No matching active profile. Check the suggested preset.",
    "noPlates": "No plate data. Check placement in OrcaSlicer.",
    "plate": "Plate",
    "plates": "Plates",
    "parts": "Parts",
    "colors": "Assigned colors",
    "painted": "Check painted colors in preview.",
    "channels": "More than 4 channels. Review this plate.",
    "overflow": "Possible build volume overflow.",
    "edge": "Near edge",
    "unknown": "Check bounds in OrcaSlicer.",
    "overrides": "Per-object settings",
    "invalid": "Select a valid .3mf project with slicer settings.",
    "readError": "Could not read the file.",
    "credentials": "Check credentials in",
    "position": "Could not reposition the plates. Check the source file.",
    "processError": "Active process unavailable. Use creator settings.",
    "conversionError": "Conversion failed. Check the file and profiles.",
    "width": "Line width",
    "speed": "Speed",
    "height": "Layer height",
    "first": "First layer",
    "outer": "Outer wall",
    "inner": "Inner wall",
    "top": "Top surface",
    "infill": "Infill",
    "solid": "Solid infill",
    "skeleton": "Skeleton",
    "skin": "Skin",
    "bridge": "Bridge",
    "gap": "Gap infill",
    "walls": "Walls",
    "active": "Active profiles",
    "brim": "Brim",
    "kind": "Type",
    "distance": "Distance",
    "density": "Density",
    "pattern": "Pattern",
    "seam": "Seam position",
    "settings": "Settings",
    "accel": "Acceleration",
    "travel": "Travel",
    "bottom": "Bottom surface",
    "layers": "Layers",
    "thick": "Thickness",
    "interface": "Interface",
    "base": "Base",
    "spacing": "Spacing",
    "style": "Style",
    "angle": "Threshold angle",
    "tower": "Prime tower",
    "skirt": "Skirt",
    "iron": "Ironing",
    "flow": "Flow",
    "fuzzy": "Fuzzy skin",
    "small": "Small perimeters",
    "threshold": "Threshold",
    "overhang": "Overhang",
    "default": "Default",
    "factor": "Factor",
    "decel": "Acceleration to deceleration",
    "thin": "Detect thin walls",
    "foot": "Elephant foot compensation",
    "vertical": "Ensure vertical shell thickness",
    "flushIn": "Flush into infill",
    "flushObj": "Flush into objects",
    "combine": "Combine infill",
    "direction": "Direction",
    "overlap": "Wall overlap",
    "one": "Single wall",
    "sequence": "Print sequence",
    "raft": "Raft",
    "crossing": "Reduce wall crossings",
    "gapSize": "Gap",
    "slope": "Slope type",
    "spiral": "Spiral vase",
    "bed": "Build plate only",
    "generator": "Generator",
    "order": "Order",
    "hole": "Hole compensation",
    "contour": "Contour compensation",
    "points": "Point distance",
    "loops": "Loops"
  },
  "pt": {
    "tSub": "Converta projetos do MakerWorld e do Bambu Studio para impressoras Anycubic.",
    "lblPrinter": "Impressora Anycubic de destino",
    "optActiveOrca": "★ Usar perfis ativos no OrcaSlicer (Automático)",
    "lblProcess": "Processo",
    "optCreator": "Manter ajustes do criador",
    "optProcess": "Usar meu processo ativo",
    "lblExport": "Exportação",
    "optLocal": "Para meu computador",
    "optShare": "Para compartilhar",
    "lblTarget": "Conexão",
    "optStock": "Perfil de fábrica (USB / LAN)",
    "optCloud": "Anycubic Cloud Workbench (chave API automática)",
    "lblFlush": "Multiplicador de purga",
    "optKeep": "Manter original (recomendado)",
    "optStandard": "1,00 (Padrão)",
    "optLight": "1,15 (Cores claras)",
    "lblAdapt": "Adaptar larguras de linha, camadas e velocidades ao bico",
    "dzTitle": "Selecione um arquivo .3mf do MakerWorld ou do Bambu Studio",
    "dzHint": "Confira o processo, as cores e as placas antes de imprimir.",
    "btnPick": "Selecionar arquivo .3mf",
    "resHead": "Conferir conversão",
    "kSrc": "Impressora original",
    "kDst": "Perfil de destino",
    "kLayer": "Camada / Preenchimento",
    "kSup": "Suportes",
    "kFils": "Mapeamento de filamentos",
    "btnDownload": "Baixar .3mf",
    "btnSave": "Salvar em Downloads",
    "supYes": "Ativado",
    "supNo": "Desativado no processo geral",
    "converting": "Convertendo…",
    "saving": "Salvando…",
    "saved": "Salvo em",
    "denied": "Permita a gravação em Downloads no OrcaSlicer e nas configurações do sistema.",
    "saveError": "Falha ao salvar. Confira a pasta Downloads e o espaço livre.",
    "language": "Idioma",
    "refresh": "Atualizar perfis ativos",
    "reading": "Lendo perfis ativos…",
    "missing": "Selecione uma impressora Anycubic manualmente.",
    "printer": "Impressora",
    "filaments": "Filamentos",
    "classic": "Anycubic clássicas",
    "series": "Série Kobra 2",
    "multi": "Multicor",
    "shareHint": "A cópia remove a conexão e a chave da impressora.",
    "localHint": "O arquivo local pode conter a chave API. Use a opção de compartilhamento para enviar a terceiros.",
    "nozzle": "Bico",
    "shareCopy": "Cópia para compartilhar",
    "keyIncluded": "Uso local · chave API incluída",
    "changes": "Ajustes propostos",
    "checkNozzle": "Confira o perfil do bico",
    "disabled": "Adaptação desativada. Confira larguras, alturas e velocidades.",
    "noKey": "Chave API indisponível. Confira a conexão no OrcaSlicer.",
    "noMatch": "Sem perfil ativo compatível. Confira o perfil sugerido.",
    "noPlates": "Sem dados das placas. Confira a posição no OrcaSlicer.",
    "plate": "Placa",
    "plates": "Placas",
    "parts": "Peças",
    "colors": "Cores atribuídas",
    "painted": "Confira as cores pintadas na prévia.",
    "channels": "Mais de 4 canais. Revise esta placa.",
    "overflow": "Possível excesso dos limites da mesa.",
    "edge": "Próxima da borda",
    "unknown": "Confira os limites no OrcaSlicer.",
    "overrides": "Ajustes por peça",
    "invalid": "Selecione um projeto .3mf válido com configurações de fatiamento.",
    "readError": "Falha ao ler o arquivo.",
    "credentials": "Confira as credenciais em",
    "position": "Falha ao reposicionar as placas. Confira o arquivo original.",
    "processError": "Processo ativo indisponível. Use os ajustes do criador.",
    "conversionError": "Falha na conversão. Confira o arquivo e os perfis.",
    "width": "Largura de linha",
    "speed": "Velocidade",
    "height": "Altura de camada",
    "first": "Primeira camada",
    "outer": "Parede externa",
    "inner": "Parede interna",
    "top": "Superfície superior",
    "infill": "Preenchimento",
    "solid": "Preenchimento sólido",
    "skeleton": "Esqueleto",
    "skin": "Pele",
    "bridge": "Ponte",
    "gap": "Preenchimento de lacunas",
    "walls": "Paredes",
    "active": "Perfis ativos",
    "brim": "Borda de adesão",
    "kind": "Tipo",
    "distance": "Distância",
    "density": "Densidade",
    "pattern": "Padrão",
    "seam": "Posição da costura",
    "settings": "Ajustes",
    "accel": "Aceleração",
    "travel": "Deslocamento",
    "bottom": "Superfície inferior",
    "layers": "Camadas",
    "thick": "Espessura",
    "interface": "Interface",
    "base": "Base",
    "spacing": "Espaçamento",
    "style": "Estilo",
    "angle": "Ângulo limite",
    "tower": "Torre de purga",
    "skirt": "Saia",
    "iron": "Alisamento",
    "flow": "Fluxo",
    "fuzzy": "Textura irregular",
    "small": "Perímetros pequenos",
    "threshold": "Limite",
    "overhang": "Saliência",
    "default": "Padrão",
    "factor": "Fator",
    "decel": "Aceleração até desaceleração",
    "thin": "Detectar paredes finas",
    "foot": "Compensação do pé de elefante",
    "vertical": "Garantir espessura vertical da casca",
    "flushIn": "Purgar no preenchimento",
    "flushObj": "Purgar nos objetos",
    "combine": "Combinar preenchimento",
    "direction": "Direção",
    "overlap": "Sobreposição com paredes",
    "one": "Parede única",
    "sequence": "Sequência de impressão",
    "raft": "Jangada",
    "crossing": "Reduzir cruzamentos de paredes",
    "gapSize": "Folga",
    "slope": "Tipo de inclinação",
    "spiral": "Vaso espiral",
    "bed": "Somente na mesa",
    "generator": "Gerador",
    "order": "Ordem",
    "hole": "Compensação de furos",
    "contour": "Compensação de contorno",
    "points": "Distância entre pontos",
    "loops": "Voltas"
  },
  "es": {
    "tSub": "Convierte proyectos de MakerWorld y Bambu Studio para impresoras Anycubic.",
    "lblPrinter": "Impresora Anycubic de destino",
    "optActiveOrca": "★ Usar perfiles activos de OrcaSlicer (Auto)",
    "lblProcess": "Proceso",
    "optCreator": "Conservar ajustes del autor",
    "optProcess": "Usar mi proceso activo",
    "lblExport": "Exportación",
    "optLocal": "Para mi equipo",
    "optShare": "Para compartir",
    "lblTarget": "Conexión",
    "optStock": "Perfil de fábrica (USB / LAN)",
    "optCloud": "Anycubic Cloud Workbench (clave API automática)",
    "lblFlush": "Multiplicador de purga",
    "optKeep": "Mantener original (recomendado)",
    "optStandard": "1,00 (Estándar)",
    "optLight": "1,15 (Colores claros)",
    "lblAdapt": "Adaptar anchos de línea, capas y velocidades a la boquilla",
    "dzTitle": "Selecciona un archivo .3mf de MakerWorld o Bambu Studio",
    "dzHint": "Revisa el proceso, los colores y las placas antes de imprimir.",
    "btnPick": "Seleccionar archivo .3mf",
    "resHead": "Revisar conversión",
    "kSrc": "Impresora original",
    "kDst": "Perfil de destino",
    "kLayer": "Capa / Relleno",
    "kSup": "Soportes",
    "kFils": "Asignación de filamentos",
    "btnDownload": "Descargar .3mf",
    "btnSave": "Guardar en Descargas",
    "supYes": "Activado",
    "supNo": "Desactivado globalmente",
    "converting": "Convirtiendo…",
    "saving": "Guardando…",
    "saved": "Guardado en",
    "denied": "Permite escribir en Descargas en OrcaSlicer y en el sistema.",
    "saveError": "No se pudo guardar. Revisa Descargas y el espacio libre.",
    "language": "Idioma",
    "refresh": "Actualizar perfiles activos",
    "reading": "Leyendo perfiles activos…",
    "missing": "Selecciona una impresora Anycubic manualmente.",
    "printer": "Impresora",
    "filaments": "Filamentos",
    "classic": "Anycubic clásicas",
    "series": "Serie Kobra 2",
    "multi": "Multicolor",
    "shareHint": "La copia elimina la conexión y la clave API.",
    "localHint": "El archivo local puede incluir la clave API. Usa la opción de compartir para enviarlo.",
    "nozzle": "Boquilla",
    "shareCopy": "Copia para compartir",
    "keyIncluded": "Uso local · clave API incluida",
    "changes": "Cambios propuestos",
    "checkNozzle": "Revisa la boquilla",
    "disabled": "Adaptación desactivada. Revisa anchos, alturas y velocidades.",
    "noKey": "Clave API no disponible. Revisa la conexión en OrcaSlicer.",
    "noMatch": "Sin perfil activo compatible. Revisa el perfil sugerido.",
    "noPlates": "Sin datos de placas. Revisa la posición en OrcaSlicer.",
    "plate": "Placa",
    "plates": "Placas",
    "parts": "Piezas",
    "colors": "Colores asignados",
    "painted": "Revisa los colores pintados en la vista previa.",
    "channels": "Más de 4 canales. Revisa esta placa.",
    "overflow": "Posible exceso del volumen de impresión.",
    "edge": "Cerca del borde",
    "unknown": "Revisa los límites en OrcaSlicer.",
    "overrides": "Ajustes por objeto",
    "invalid": "Selecciona un proyecto .3mf válido con ajustes de laminado.",
    "readError": "No se pudo leer el archivo.",
    "credentials": "Revisa las credenciales en",
    "position": "No se pudieron recolocar las placas. Revisa el archivo.",
    "processError": "Proceso activo no disponible. Usa los ajustes del autor.",
    "conversionError": "Error de conversión. Revisa el archivo y los perfiles.",
    "width": "Ancho de línea",
    "speed": "Velocidad",
    "height": "Altura de capa",
    "first": "Primera capa",
    "outer": "Pared exterior",
    "inner": "Pared interior",
    "top": "Superficie superior",
    "infill": "Relleno",
    "solid": "Relleno sólido",
    "skeleton": "Esqueleto",
    "skin": "Piel",
    "bridge": "Puente",
    "gap": "Relleno de huecos",
    "walls": "Paredes",
    "active": "Perfiles activos",
    "brim": "Borde de adhesión",
    "kind": "Tipo",
    "distance": "Distancia",
    "density": "Densidad",
    "pattern": "Patrón",
    "seam": "Posición de la costura",
    "settings": "Ajustes",
    "accel": "Aceleración",
    "travel": "Desplazamiento",
    "bottom": "Superficie inferior",
    "layers": "Capas",
    "thick": "Grosor",
    "interface": "Interfaz",
    "base": "Base",
    "spacing": "Separación",
    "style": "Estilo",
    "angle": "Ángulo umbral",
    "tower": "Torre de purga",
    "skirt": "Falda",
    "iron": "Alisado",
    "flow": "Flujo",
    "fuzzy": "Textura rugosa",
    "small": "Perímetros pequeños",
    "threshold": "Umbral",
    "overhang": "Voladizo",
    "default": "Predeterminado",
    "factor": "Factor",
    "decel": "Aceleración hasta desaceleración",
    "thin": "Detectar paredes finas",
    "foot": "Compensación del pie de elefante",
    "vertical": "Garantizar grosor vertical de la carcasa",
    "flushIn": "Purgar en el relleno",
    "flushObj": "Purgar en los objetos",
    "combine": "Combinar relleno",
    "direction": "Dirección",
    "overlap": "Solapamiento con paredes",
    "one": "Pared única",
    "sequence": "Secuencia de impresión",
    "raft": "Balsa",
    "crossing": "Reducir cruces de paredes",
    "gapSize": "Holgura",
    "slope": "Tipo de pendiente",
    "spiral": "Jarrón espiral",
    "bed": "Solo en la base",
    "generator": "Generador",
    "order": "Orden",
    "hole": "Compensación de agujeros",
    "contour": "Compensación de contorno",
    "points": "Distancia entre puntos",
    "loops": "Vueltas"
  },
  "de": {
    "tSub": "MakerWorld- und Bambu-Studio-Projekte für Anycubic-Drucker konvertieren.",
    "lblPrinter": "Anycubic-Zieldrucker",
    "optActiveOrca": "★ Aktive OrcaSlicer-Profile verwenden (Auto)",
    "lblProcess": "Prozess",
    "optCreator": "Einstellungen des Erstellers behalten",
    "optProcess": "Aktiven Prozess verwenden",
    "lblExport": "Export",
    "optLocal": "Für meinen Computer",
    "optShare": "Zum Teilen",
    "lblTarget": "Verbindung",
    "optStock": "Werksprofil (USB / LAN)",
    "optCloud": "Anycubic Cloud Workbench (API-Schlüssel automatisch)",
    "lblFlush": "Spülfaktor",
    "optKeep": "Original beibehalten (empfohlen)",
    "optStandard": "1,00 (Standard)",
    "optLight": "1,15 (Helle Farben)",
    "lblAdapt": "Linienbreiten, Schichthöhen und Geschwindigkeiten an die Düse anpassen",
    "dzTitle": "Eine .3mf-Datei aus MakerWorld oder Bambu Studio auswählen",
    "dzHint": "Prozess, Farben und Platten vor dem Druck prüfen.",
    "btnPick": ".3mf-Datei auswählen",
    "resHead": "Konvertierung prüfen",
    "kSrc": "Ursprünglicher Drucker",
    "kDst": "Zielprofil",
    "kLayer": "Schichthöhe / Füllung",
    "kSup": "Stützen",
    "kFils": "Filamentzuordnung",
    "btnDownload": ".3mf herunterladen",
    "btnSave": "In Downloads speichern",
    "supYes": "Aktiviert",
    "supNo": "Global deaktiviert",
    "converting": "Konvertierung läuft…",
    "saving": "Speichern…",
    "saved": "Gespeichert unter",
    "denied": "Schreibzugriff auf Downloads in OrcaSlicer und im System erlauben.",
    "saveError": "Speichern fehlgeschlagen. Downloads und freien Speicher prüfen.",
    "language": "Sprache",
    "refresh": "Aktive Profile aktualisieren",
    "reading": "Aktive Profile werden gelesen…",
    "missing": "Anycubic-Drucker manuell auswählen.",
    "printer": "Drucker",
    "filaments": "Filamente",
    "classic": "Klassische Anycubic",
    "series": "Kobra 2-Serie",
    "multi": "Mehrfarbig",
    "shareHint": "Die Kopie entfernt Verbindung und API-Schlüssel.",
    "localHint": "Lokale Dateien können einen API-Schlüssel enthalten. Zum Versenden die Freigabe wählen.",
    "nozzle": "Düse",
    "shareCopy": "Kopie zum Teilen",
    "keyIncluded": "Lokal · API-Schlüssel enthalten",
    "changes": "Vorgeschlagene Änderungen",
    "checkNozzle": "Düseneinstellungen prüfen",
    "disabled": "Anpassung aus. Breiten, Höhen und Geschwindigkeiten prüfen.",
    "noKey": "API-Schlüssel fehlt. Verbindung in OrcaSlicer prüfen.",
    "noMatch": "Kein passendes aktives Profil. Vorschlag prüfen.",
    "noPlates": "Keine Plattendaten. Position in OrcaSlicer prüfen.",
    "plate": "Platte",
    "plates": "Platten",
    "parts": "Teile",
    "colors": "Zugewiesene Farben",
    "painted": "Bemalung in der Vorschau prüfen.",
    "channels": "Mehr als 4 Kanäle. Platte prüfen.",
    "overflow": "Bauraum möglicherweise überschritten.",
    "edge": "Nahe am Rand",
    "unknown": "Grenzen in OrcaSlicer prüfen.",
    "overrides": "Objekteinstellungen",
    "invalid": "Gültiges .3mf-Projekt mit Slicer-Einstellungen auswählen.",
    "readError": "Datei konnte nicht gelesen werden.",
    "credentials": "Zugangsdaten prüfen in",
    "position": "Platten konnten nicht verschoben werden. Quelldatei prüfen.",
    "processError": "Aktiver Prozess fehlt. Erstellereinstellungen verwenden.",
    "conversionError": "Konvertierung fehlgeschlagen. Datei und Profile prüfen.",
    "width": "Linienbreite",
    "speed": "Geschwindigkeit",
    "height": "Schichthöhe",
    "first": "Erste Schicht",
    "outer": "Außenwand",
    "inner": "Innenwand",
    "top": "Oberseite",
    "infill": "Füllung",
    "solid": "Massive Füllung",
    "skeleton": "Skelett",
    "skin": "Haut",
    "bridge": "Brücke",
    "gap": "Lückenfüllung",
    "walls": "Wände",
    "active": "Aktive Profile",
    "brim": "Rand",
    "kind": "Typ",
    "distance": "Abstand",
    "density": "Dichte",
    "pattern": "Muster",
    "seam": "Nahtposition",
    "settings": "Einstellungen",
    "accel": "Beschleunigung",
    "travel": "Leerfahrt",
    "bottom": "Unterseite",
    "layers": "Schichten",
    "thick": "Dicke",
    "interface": "Kontaktfläche",
    "base": "Basis",
    "spacing": "Abstand",
    "style": "Stil",
    "angle": "Schwellenwinkel",
    "tower": "Reinigungsturm",
    "skirt": "Schürze",
    "iron": "Glätten",
    "flow": "Fluss",
    "fuzzy": "Fuzzy Skin",
    "small": "Kleine Perimeter",
    "threshold": "Schwelle",
    "overhang": "Überhang",
    "default": "Standard",
    "factor": "Faktor",
    "decel": "Beschleunigung bis Verzögerung",
    "thin": "Dünne Wände erkennen",
    "foot": "Elefantenfußkompensation",
    "vertical": "Vertikale Schalendicke sicherstellen",
    "flushIn": "In Füllung spülen",
    "flushObj": "In Objekte spülen",
    "combine": "Füllung kombinieren",
    "direction": "Richtung",
    "overlap": "Wandüberlappung",
    "one": "Einzelwand",
    "sequence": "Druckreihenfolge",
    "raft": "Raft",
    "crossing": "Wandkreuzungen reduzieren",
    "gapSize": "Lücke",
    "slope": "Neigungstyp",
    "spiral": "Spiralvase",
    "bed": "Nur auf Druckplatte",
    "generator": "Generator",
    "order": "Reihenfolge",
    "hole": "Lochkompensation",
    "contour": "Konturkompensation",
    "points": "Punktabstand",
    "loops": "Schleifen"
  },
  "fr": {
    "tSub": "Convertissez les projets MakerWorld et Bambu Studio pour les imprimantes Anycubic.",
    "lblPrinter": "Imprimante Anycubic cible",
    "optActiveOrca": "★ Utiliser les profils actifs d’OrcaSlicer (Auto)",
    "lblProcess": "Processus",
    "optCreator": "Conserver les réglages du créateur",
    "optProcess": "Utiliser mon processus actif",
    "lblExport": "Exportation",
    "optLocal": "Pour mon ordinateur",
    "optShare": "Pour le partage",
    "lblTarget": "Connexion",
    "optStock": "Profil d’usine (USB / LAN)",
    "optCloud": "Anycubic Cloud Workbench (clé API automatique)",
    "lblFlush": "Facteur de purge",
    "optKeep": "Conserver l’original (recommandé)",
    "optStandard": "1,00 (Standard)",
    "optLight": "1,15 (Couleurs claires)",
    "lblAdapt": "Adapter les largeurs de ligne, les hauteurs de couche et les vitesses à la buse",
    "dzTitle": "Sélectionnez un fichier .3mf de MakerWorld ou Bambu Studio",
    "dzHint": "Vérifiez le processus, les couleurs et les plateaux avant l’impression.",
    "btnPick": "Choisir un fichier .3mf",
    "resHead": "Vérifier la conversion",
    "kSrc": "Imprimante d’origine",
    "kDst": "Profil cible",
    "kLayer": "Couche / Remplissage",
    "kSup": "Supports",
    "kFils": "Affectation des filaments",
    "btnDownload": "Télécharger le .3mf",
    "btnSave": "Enregistrer dans Téléchargements",
    "supYes": "Activés",
    "supNo": "Désactivés globalement",
    "converting": "Conversion…",
    "saving": "Enregistrement…",
    "saved": "Enregistré dans",
    "denied": "Autorisez l’écriture dans Téléchargements dans OrcaSlicer et le système.",
    "saveError": "Échec de l’enregistrement. Vérifiez le dossier Téléchargements et l’espace disponible.",
    "language": "Langue",
    "refresh": "Actualiser les profils actifs",
    "reading": "Lecture des profils actifs…",
    "missing": "Sélectionnez une imprimante Anycubic manuellement.",
    "printer": "Imprimante",
    "filaments": "Filaments",
    "classic": "Anycubic classiques",
    "series": "Série Kobra 2",
    "multi": "Multicolore",
    "shareHint": "La copie retire la connexion et la clé API.",
    "localHint": "Le fichier local peut contenir une clé API. Choisissez le partage pour l’envoyer.",
    "nozzle": "Buse",
    "shareCopy": "Copie à partager",
    "keyIncluded": "Usage local · clé API incluse",
    "changes": "Modifications proposées",
    "checkNozzle": "Vérifiez la buse",
    "disabled": "Adaptation désactivée. Vérifiez largeurs, hauteurs et vitesses.",
    "noKey": "Clé API indisponible. Vérifiez la connexion dans OrcaSlicer.",
    "noMatch": "Aucun profil actif compatible. Vérifiez le profil suggéré.",
    "noPlates": "Plateaux inconnus. Vérifiez le placement dans OrcaSlicer.",
    "plate": "Plateau",
    "plates": "Plateaux",
    "parts": "Pièces",
    "colors": "Couleurs attribuées",
    "painted": "Vérifiez les couleurs peintes dans l’aperçu.",
    "channels": "Plus de 4 canaux. Vérifiez ce plateau.",
    "overflow": "Volume d’impression potentiellement dépassé.",
    "edge": "Près du bord",
    "unknown": "Vérifiez les limites dans OrcaSlicer.",
    "overrides": "Réglages par objet",
    "invalid": "Choisissez un projet .3mf valide avec réglages de tranchage.",
    "readError": "Lecture du fichier impossible.",
    "credentials": "Vérifiez les identifiants dans",
    "position": "Impossible de repositionner les plateaux. Vérifiez le fichier.",
    "processError": "Processus actif indisponible. Utilisez les réglages du créateur.",
    "conversionError": "Échec de conversion. Vérifiez le fichier et les profils.",
    "width": "Largeur de ligne",
    "speed": "Vitesse",
    "height": "Hauteur de couche",
    "first": "Première couche",
    "outer": "Paroi externe",
    "inner": "Paroi interne",
    "top": "Surface supérieure",
    "infill": "Remplissage",
    "solid": "Remplissage plein",
    "skeleton": "Squelette",
    "skin": "Peau",
    "bridge": "Pont",
    "gap": "Remplissage des espaces",
    "walls": "Parois",
    "active": "Profils actifs",
    "brim": "Bordure",
    "kind": "Type",
    "distance": "Distance",
    "density": "Densité",
    "pattern": "Motif",
    "seam": "Position de la couture",
    "settings": "Réglages",
    "accel": "Accélération",
    "travel": "Déplacement",
    "bottom": "Surface inférieure",
    "layers": "Couches",
    "thick": "Épaisseur",
    "interface": "Interface",
    "base": "Base",
    "spacing": "Espacement",
    "style": "Style",
    "angle": "Angle seuil",
    "tower": "Tour de purge",
    "skirt": "Jupe",
    "iron": "Lissage",
    "flow": "Débit",
    "fuzzy": "Texture irrégulière",
    "small": "Petits périmètres",
    "threshold": "Seuil",
    "overhang": "Surplomb",
    "default": "Par défaut",
    "factor": "Facteur",
    "decel": "Accélération avant décélération",
    "thin": "Détecter les parois fines",
    "foot": "Compensation du pied d’éléphant",
    "vertical": "Garantir l’épaisseur verticale de la coque",
    "flushIn": "Purger dans le remplissage",
    "flushObj": "Purger dans les objets",
    "combine": "Combiner le remplissage",
    "direction": "Direction",
    "overlap": "Chevauchement des parois",
    "one": "Paroi unique",
    "sequence": "Séquence d’impression",
    "raft": "Radeau",
    "crossing": "Réduire les traversées de parois",
    "gapSize": "Écart",
    "slope": "Type de pente",
    "spiral": "Vase spiralé",
    "bed": "Sur le plateau uniquement",
    "generator": "Générateur",
    "order": "Ordre",
    "hole": "Compensation des trous",
    "contour": "Compensation du contour",
    "points": "Distance entre points",
    "loops": "Boucles"
  },
  "it": {
    "tSub": "Converti i progetti MakerWorld e Bambu Studio per stampanti Anycubic.",
    "lblPrinter": "Stampante Anycubic di destinazione",
    "optActiveOrca": "★ Usa i profili attivi di OrcaSlicer (Auto)",
    "lblProcess": "Processo",
    "optCreator": "Mantieni le impostazioni dell’autore",
    "optProcess": "Usa il processo attivo",
    "lblExport": "Esportazione",
    "optLocal": "Per il mio computer",
    "optShare": "Per la condivisione",
    "lblTarget": "Connessione",
    "optStock": "Profilo di fabbrica (USB / LAN)",
    "optCloud": "Anycubic Cloud Workbench (chiave API automatica)",
    "lblFlush": "Moltiplicatore di spurgo",
    "optKeep": "Mantieni originale (consigliato)",
    "optStandard": "1,00 (Standard)",
    "optLight": "1,15 (Colori chiari)",
    "lblAdapt": "Adatta larghezze, altezze degli strati e velocità all’ugello",
    "dzTitle": "Seleziona un file .3mf di MakerWorld o Bambu Studio",
    "dzHint": "Controlla processo, colori e piatti prima di stampare.",
    "btnPick": "Scegli file .3mf",
    "resHead": "Verifica conversione",
    "kSrc": "Stampante originale",
    "kDst": "Profilo di destinazione",
    "kLayer": "Strato / Riempimento",
    "kSup": "Supporti",
    "kFils": "Assegnazione filamenti",
    "btnDownload": "Scarica .3mf",
    "btnSave": "Salva in Download",
    "supYes": "Attivi",
    "supNo": "Disattivati globalmente",
    "converting": "Conversione…",
    "saving": "Salvataggio…",
    "saved": "Salvato in",
    "denied": "Consenti la scrittura in Download in OrcaSlicer e nel sistema.",
    "saveError": "Salvataggio fallito. Controlla Download e lo spazio libero.",
    "language": "Lingua",
    "refresh": "Aggiorna profili attivi",
    "reading": "Lettura dei profili attivi…",
    "missing": "Seleziona manualmente una stampante Anycubic.",
    "printer": "Stampante",
    "filaments": "Filamenti",
    "classic": "Anycubic classiche",
    "series": "Serie Kobra 2",
    "multi": "Multicolore",
    "shareHint": "La copia rimuove connessione e chiave API.",
    "localHint": "Il file locale può contenere una chiave API. Per inviarlo scegli la condivisione.",
    "nozzle": "Ugello",
    "shareCopy": "Copia da condividere",
    "keyIncluded": "Uso locale · chiave API inclusa",
    "changes": "Modifiche proposte",
    "checkNozzle": "Controlla l’ugello",
    "disabled": "Adattamento disattivato. Controlla larghezze, altezze e velocità.",
    "noKey": "Chiave API assente. Controlla la connessione in OrcaSlicer.",
    "noMatch": "Nessun profilo attivo compatibile. Controlla il profilo suggerito.",
    "noPlates": "Dati dei piatti assenti. Controlla la posizione in OrcaSlicer.",
    "plate": "Piatto",
    "plates": "Piatti",
    "parts": "Pezzi",
    "colors": "Colori assegnati",
    "painted": "Verifica i colori dipinti nell’anteprima.",
    "channels": "Più di 4 canali. Controlla il piatto.",
    "overflow": "Possibile superamento del volume di stampa.",
    "edge": "Vicino al bordo",
    "unknown": "Controlla i limiti in OrcaSlicer.",
    "overrides": "Impostazioni per oggetto",
    "invalid": "Scegli un progetto .3mf valido con impostazioni di slicing.",
    "readError": "Impossibile leggere il file.",
    "credentials": "Controlla le credenziali in",
    "position": "Impossibile riposizionare i piatti. Controlla il file.",
    "processError": "Processo attivo assente. Usa le impostazioni dell’autore.",
    "conversionError": "Conversione fallita. Controlla file e profili.",
    "width": "Larghezza linea",
    "speed": "Velocità",
    "height": "Altezza strato",
    "first": "Primo strato",
    "outer": "Parete esterna",
    "inner": "Parete interna",
    "top": "Superficie superiore",
    "infill": "Riempimento",
    "solid": "Riempimento solido",
    "skeleton": "Scheletro",
    "skin": "Pelle",
    "bridge": "Ponte",
    "gap": "Riempimento spazi",
    "walls": "Pareti",
    "active": "Profili attivi",
    "brim": "Bordo",
    "kind": "Tipo",
    "distance": "Distanza",
    "density": "Densità",
    "pattern": "Motivo",
    "seam": "Posizione giunzione",
    "settings": "Impostazioni",
    "accel": "Accelerazione",
    "travel": "Spostamento",
    "bottom": "Superficie inferiore",
    "layers": "Strati",
    "thick": "Spessore",
    "interface": "Interfaccia",
    "base": "Base",
    "spacing": "Spaziatura",
    "style": "Stile",
    "angle": "Angolo soglia",
    "tower": "Torre di spurgo",
    "skirt": "Gonna",
    "iron": "Stiratura",
    "flow": "Flusso",
    "fuzzy": "Superficie irregolare",
    "small": "Perimetri piccoli",
    "threshold": "Soglia",
    "overhang": "Sbalzo",
    "default": "Predefinito",
    "factor": "Fattore",
    "decel": "Accelerazione fino alla decelerazione",
    "thin": "Rileva pareti sottili",
    "foot": "Compensazione piede d’elefante",
    "vertical": "Garantisci spessore verticale del guscio",
    "flushIn": "Spurgo nel riempimento",
    "flushObj": "Spurgo negli oggetti",
    "combine": "Combina riempimento",
    "direction": "Direzione",
    "overlap": "Sovrapposizione pareti",
    "one": "Parete singola",
    "sequence": "Sequenza di stampa",
    "raft": "Zattera",
    "crossing": "Riduci attraversamenti pareti",
    "gapSize": "Distanza",
    "slope": "Tipo di pendenza",
    "spiral": "Vaso a spirale",
    "bed": "Solo sul piatto",
    "generator": "Generatore",
    "order": "Ordine",
    "hole": "Compensazione fori",
    "contour": "Compensazione contorno",
    "points": "Distanza tra punti",
    "loops": "Giri"
  },
  "zh": {
    "tSub": "将 MakerWorld 和 Bambu Studio 项目转换为适用于 Anycubic 打印机的文件。",
    "lblPrinter": "目标 Anycubic 打印机",
    "optActiveOrca": "★ 使用 OrcaSlicer 当前配置（自动）",
    "lblProcess": "工艺",
    "optCreator": "保留作者设置",
    "optProcess": "使用当前工艺",
    "lblExport": "导出",
    "optLocal": "本机使用",
    "optShare": "用于分享",
    "lblTarget": "连接",
    "optStock": "出厂配置（USB / LAN）",
    "optCloud": "Anycubic Cloud Workbench（自动 API 密钥）",
    "lblFlush": "冲刷倍率",
    "optKeep": "保留原值（推荐）",
    "optStandard": "1.00（标准）",
    "optLight": "1.15（浅色）",
    "lblAdapt": "根据喷嘴调整线宽、层高和速度",
    "dzTitle": "选择 MakerWorld 或 Bambu Studio 的 .3mf 文件",
    "dzHint": "打印前请检查工艺、颜色和打印板。",
    "btnPick": "选择 .3mf 文件",
    "resHead": "检查转换结果",
    "kSrc": "原始打印机",
    "kDst": "目标配置",
    "kLayer": "层高 / 填充",
    "kSup": "支撑",
    "kFils": "耗材映射",
    "btnDownload": "下载 .3mf",
    "btnSave": "保存到下载文件夹",
    "supYes": "已启用",
    "supNo": "全局关闭",
    "converting": "正在转换…",
    "saving": "正在保存…",
    "saved": "已保存到",
    "denied": "请在 OrcaSlicer 和系统设置中允许写入下载文件夹。",
    "saveError": "保存失败。请检查下载文件夹和可用空间。",
    "language": "语言",
    "refresh": "刷新当前配置",
    "reading": "正在读取当前配置…",
    "missing": "请手动选择 Anycubic 打印机。",
    "printer": "打印机",
    "filaments": "耗材",
    "classic": "经典 Anycubic",
    "series": "Kobra 2 系列",
    "multi": "多色",
    "shareHint": "副本会移除打印机连接和 API 密钥。",
    "localHint": "本地文件可能包含 API 密钥。发送给他人时请选择分享。",
    "nozzle": "喷嘴",
    "shareCopy": "分享副本",
    "keyIncluded": "本地使用 · 包含 API 密钥",
    "changes": "建议调整",
    "checkNozzle": "检查喷嘴设置",
    "disabled": "调整已关闭。请检查线宽、层高和速度。",
    "noKey": "缺少 API 密钥。请检查 OrcaSlicer 连接。",
    "noMatch": "没有匹配的当前配置。请检查建议配置。",
    "noPlates": "无打印板数据。请在 OrcaSlicer 中检查位置。",
    "plate": "打印板",
    "plates": "打印板",
    "parts": "零件",
    "colors": "已分配颜色",
    "painted": "请在预览中检查涂色。",
    "channels": "超过 4 个通道。请检查此打印板。",
    "overflow": "可能超出打印范围。",
    "edge": "靠近边缘",
    "unknown": "请在 OrcaSlicer 中检查范围。",
    "overrides": "对象设置",
    "invalid": "请选择包含切片设置的有效 .3mf 项目。",
    "readError": "无法读取文件。",
    "credentials": "请检查凭据",
    "position": "无法重新定位打印板。请检查源文件。",
    "processError": "当前工艺不可用。请使用作者设置。",
    "conversionError": "转换失败。请检查文件和配置。",
    "width": "线宽",
    "speed": "速度",
    "height": "层高",
    "first": "首层",
    "outer": "外墙",
    "inner": "内墙",
    "top": "顶面",
    "infill": "填充",
    "solid": "实心填充",
    "skeleton": "骨架",
    "skin": "表皮",
    "bridge": "桥接",
    "gap": "缝隙填充",
    "walls": "墙数",
    "active": "当前配置",
    "brim": "裙边",
    "kind": "类型",
    "distance": "距离",
    "density": "密度",
    "pattern": "图案",
    "seam": "接缝位置",
    "settings": "设置",
    "accel": "加速度",
    "travel": "空驶",
    "bottom": "底面",
    "layers": "层数",
    "thick": "厚度",
    "interface": "接口",
    "base": "底座",
    "spacing": "间距",
    "style": "样式",
    "angle": "阈值角度",
    "tower": "擦料塔",
    "skirt": "裙边",
    "iron": "熨烫",
    "flow": "流量",
    "fuzzy": "绒毛表面",
    "small": "小轮廓",
    "threshold": "阈值",
    "overhang": "悬垂",
    "default": "默认",
    "factor": "系数",
    "decel": "加速至减速",
    "thin": "检测薄壁",
    "foot": "象脚补偿",
    "vertical": "确保垂直外壳厚度",
    "flushIn": "冲刷到填充",
    "flushObj": "冲刷到对象",
    "combine": "合并填充",
    "direction": "方向",
    "overlap": "墙重叠",
    "one": "单墙",
    "sequence": "打印顺序",
    "raft": "筏层",
    "crossing": "减少跨墙",
    "gapSize": "间隙",
    "slope": "斜坡类型",
    "spiral": "螺旋花瓶",
    "bed": "仅在打印板上",
    "generator": "生成器",
    "order": "顺序",
    "hole": "孔补偿",
    "contour": "轮廓补偿",
    "points": "点间距",
    "loops": "圈数"
  },
  "ru": {
    "tSub": "Конвертация проектов MakerWorld и Bambu Studio для принтеров Anycubic.",
    "lblPrinter": "Целевой принтер Anycubic",
    "optActiveOrca": "★ Активные профили OrcaSlicer (авто)",
    "lblProcess": "Процесс",
    "optCreator": "Сохранить настройки автора",
    "optProcess": "Использовать активный процесс",
    "lblExport": "Экспорт",
    "optLocal": "Для моего компьютера",
    "optShare": "Для отправки другим",
    "lblTarget": "Подключение",
    "optStock": "Заводской профиль (USB / LAN)",
    "optCloud": "Anycubic Cloud Workbench (автоключ API)",
    "lblFlush": "Множитель продувки",
    "optKeep": "Сохранить исходный (рекомендуется)",
    "optStandard": "1,00 (Стандарт)",
    "optLight": "1,15 (Светлые цвета)",
    "lblAdapt": "Адаптировать ширину линий, высоту слоя и скорость к соплу",
    "dzTitle": "Выберите файл .3mf из MakerWorld или Bambu Studio",
    "dzHint": "Перед печатью проверьте процесс, цвета и пластины.",
    "btnPick": "Выбрать файл .3mf",
    "resHead": "Проверить результат",
    "kSrc": "Исходный принтер",
    "kDst": "Целевой профиль",
    "kLayer": "Слой / Заполнение",
    "kSup": "Поддержки",
    "kFils": "Назначение филаментов",
    "btnDownload": "Скачать .3mf",
    "btnSave": "Сохранить в Загрузки",
    "supYes": "Включены",
    "supNo": "Отключены глобально",
    "converting": "Преобразование…",
    "saving": "Сохранение…",
    "saved": "Сохранено в",
    "denied": "Разрешите запись в Загрузки в OrcaSlicer и настройках системы.",
    "saveError": "Ошибка сохранения. Проверьте папку Загрузки и свободное место.",
    "language": "Язык",
    "refresh": "Обновить активные профили",
    "reading": "Чтение активных профилей…",
    "missing": "Выберите принтер Anycubic вручную.",
    "printer": "Принтер",
    "filaments": "Филаменты",
    "classic": "Классические Anycubic",
    "series": "Серия Kobra 2",
    "multi": "Многоцветная печать",
    "shareHint": "Копия исключает подключение и ключ API.",
    "localHint": "Локальный файл может содержать ключ API. Для отправки выберите режим обмена.",
    "nozzle": "Сопло",
    "shareCopy": "Копия для отправки",
    "keyIncluded": "Локально · ключ API включён",
    "changes": "Предлагаемые изменения",
    "checkNozzle": "Проверьте настройки сопла",
    "disabled": "Адаптация отключена. Проверьте ширину, высоту и скорость.",
    "noKey": "Нет ключа API. Проверьте подключение в OrcaSlicer.",
    "noMatch": "Нет подходящего профиля. Проверьте предложенный профиль.",
    "noPlates": "Нет данных пластин. Проверьте размещение в OrcaSlicer.",
    "plate": "Пластина",
    "plates": "Пластины",
    "parts": "Детали",
    "colors": "Назначенные цвета",
    "painted": "Проверьте окраску в предпросмотре.",
    "channels": "Более 4 каналов. Проверьте пластину.",
    "overflow": "Возможен выход за пределы печати.",
    "edge": "У края",
    "unknown": "Проверьте границы в OrcaSlicer.",
    "overrides": "Настройки объектов",
    "invalid": "Выберите проект .3mf с настройками слайсера.",
    "readError": "Не удалось прочитать файл.",
    "credentials": "Проверьте данные доступа в",
    "position": "Не удалось разместить пластины. Проверьте файл.",
    "processError": "Активный процесс недоступен. Используйте настройки автора.",
    "conversionError": "Ошибка конвертации. Проверьте файл и профили.",
    "width": "Ширина линии",
    "speed": "Скорость",
    "height": "Высота слоя",
    "first": "Первый слой",
    "outer": "Внешняя стенка",
    "inner": "Внутренняя стенка",
    "top": "Верхняя поверхность",
    "infill": "Заполнение",
    "solid": "Сплошное заполнение",
    "skeleton": "Каркас",
    "skin": "Оболочка",
    "bridge": "Мост",
    "gap": "Заполнение зазоров",
    "walls": "Стенки",
    "active": "Активные профили",
    "brim": "Кайма",
    "kind": "Тип",
    "distance": "Расстояние",
    "density": "Плотность",
    "pattern": "Узор",
    "seam": "Положение шва",
    "settings": "Настройки",
    "accel": "Ускорение",
    "travel": "Перемещение",
    "bottom": "Нижняя поверхность",
    "layers": "Слои",
    "thick": "Толщина",
    "interface": "Интерфейс",
    "base": "Основание",
    "spacing": "Шаг",
    "style": "Стиль",
    "angle": "Пороговый угол",
    "tower": "Башня очистки",
    "skirt": "Юбка",
    "iron": "Разглаживание",
    "flow": "Поток",
    "fuzzy": "Неровная поверхность",
    "small": "Малые периметры",
    "threshold": "Порог",
    "overhang": "Свес",
    "default": "По умолчанию",
    "factor": "Коэффициент",
    "decel": "Разгон до торможения",
    "thin": "Обнаружение тонких стенок",
    "foot": "Компенсация слоновьей ноги",
    "vertical": "Обеспечить вертикальную толщину оболочки",
    "flushIn": "Промывка в заполнение",
    "flushObj": "Промывка в объекты",
    "combine": "Объединение заполнения",
    "direction": "Направление",
    "overlap": "Перекрытие стенок",
    "one": "Одна стенка",
    "sequence": "Порядок печати",
    "raft": "Подложка",
    "crossing": "Сокращение пересечений стенок",
    "gapSize": "Зазор",
    "slope": "Тип наклона",
    "spiral": "Спиральная ваза",
    "bed": "Только на столе",
    "generator": "Генератор",
    "order": "Порядок",
    "hole": "Компенсация отверстий",
    "contour": "Компенсация контура",
    "points": "Расстояние между точками",
    "loops": "Петли"
  },
  "ja": {
    "tSub": "MakerWorld と Bambu Studio のプロジェクトを Anycubic プリンター用に変換します。",
    "lblPrinter": "使用する Anycubic プリンター",
    "optActiveOrca": "★ OrcaSlicer の現在のプロファイルを使用（自動）",
    "lblProcess": "プロセス",
    "optCreator": "作者の設定を維持",
    "optProcess": "現在のプロセスを使用",
    "lblExport": "エクスポート",
    "optLocal": "このコンピューター用",
    "optShare": "共有用",
    "lblTarget": "接続",
    "optStock": "標準プロファイル（USB / LAN）",
    "optCloud": "Anycubic Cloud Workbench（API キー自動設定）",
    "lblFlush": "フラッシュ倍率",
    "optKeep": "元の値を維持（推奨）",
    "optStandard": "1.00（標準）",
    "optLight": "1.15（明るい色）",
    "lblAdapt": "ノズルに合わせて線幅、積層ピッチ、速度を調整",
    "dzTitle": "MakerWorld または Bambu Studio の .3mf ファイルを選択",
    "dzHint": "印刷前にプロセス、色、プレートを確認してください。",
    "btnPick": ".3mf ファイルを選択",
    "resHead": "変換結果を確認",
    "kSrc": "元のプリンター",
    "kDst": "変換先プロファイル",
    "kLayer": "積層ピッチ / 充填",
    "kSup": "サポート",
    "kFils": "フィラメントの割り当て",
    "btnDownload": ".3mf をダウンロード",
    "btnSave": "ダウンロードに保存",
    "supYes": "有効",
    "supNo": "全体設定で無効",
    "converting": "変換中…",
    "saving": "保存中…",
    "saved": "保存先",
    "denied": "OrcaSlicer とシステム設定でダウンロードへの書き込みを許可してください。",
    "saveError": "保存できません。ダウンロードフォルダーと空き容量を確認してください。",
    "language": "言語",
    "refresh": "現在のプロファイルを更新",
    "reading": "プロファイルを読み込み中…",
    "missing": "Anycubic プリンターを手動で選択してください。",
    "printer": "プリンター",
    "filaments": "フィラメント",
    "classic": "Anycubic 従来モデル",
    "series": "Kobra 2 シリーズ",
    "multi": "多色",
    "shareHint": "コピーから接続情報と API キーを削除します。",
    "localHint": "ローカルファイルに API キーが含まれる場合があります。送信時は共有用を選択してください。",
    "nozzle": "ノズル",
    "shareCopy": "共有用コピー",
    "keyIncluded": "ローカル用 · API キーを含む",
    "changes": "推奨変更",
    "checkNozzle": "ノズル設定を確認",
    "disabled": "調整は無効です。線幅、高さ、速度を確認してください。",
    "noKey": "API キーがありません。OrcaSlicer の接続を確認してください。",
    "noMatch": "一致するプロファイルがありません。候補を確認してください。",
    "noPlates": "プレート情報がありません。OrcaSlicer で配置を確認してください。",
    "plate": "プレート",
    "plates": "プレート",
    "parts": "パーツ",
    "colors": "割り当て色",
    "painted": "プレビューで塗装色を確認してください。",
    "channels": "4 チャンネルを超えています。プレートを確認してください。",
    "overflow": "造形範囲を超えている可能性があります。",
    "edge": "端に近い",
    "unknown": "OrcaSlicer で範囲を確認してください。",
    "overrides": "オブジェクト別設定",
    "invalid": "スライス設定を含む有効な .3mf を選択してください。",
    "readError": "ファイルを読み込めません。",
    "credentials": "認証情報を確認",
    "position": "プレートを再配置できません。元のファイルを確認してください。",
    "processError": "現在のプロセスを取得できません。作者の設定を使用してください。",
    "conversionError": "変換できません。ファイルとプロファイルを確認してください。",
    "width": "線幅",
    "speed": "速度",
    "height": "積層ピッチ",
    "first": "初層",
    "outer": "外壁",
    "inner": "内壁",
    "top": "上面",
    "infill": "充填",
    "solid": "ソリッド充填",
    "skeleton": "骨格",
    "skin": "表皮",
    "bridge": "ブリッジ",
    "gap": "隙間充填",
    "walls": "壁数",
    "active": "使用中のプロファイル",
    "brim": "ブリム",
    "kind": "種類",
    "distance": "距離",
    "density": "密度",
    "pattern": "パターン",
    "seam": "シーム位置",
    "settings": "設定",
    "accel": "加速度",
    "travel": "移動",
    "bottom": "底面",
    "layers": "層数",
    "thick": "厚さ",
    "interface": "インターフェース",
    "base": "ベース",
    "spacing": "間隔",
    "style": "スタイル",
    "angle": "しきい値角度",
    "tower": "プライムタワー",
    "skirt": "スカート",
    "iron": "アイロニング",
    "flow": "フロー",
    "fuzzy": "ファジースキン",
    "small": "小さい外周",
    "threshold": "しきい値",
    "overhang": "オーバーハング",
    "default": "デフォルト",
    "factor": "係数",
    "decel": "加速から減速まで",
    "thin": "薄壁の検出",
    "foot": "象の足補正",
    "vertical": "垂直シェル厚の確保",
    "flushIn": "充填へのフラッシュ",
    "flushObj": "オブジェクトへのフラッシュ",
    "combine": "充填の結合",
    "direction": "方向",
    "overlap": "壁との重なり",
    "one": "単一壁",
    "sequence": "印刷順序",
    "raft": "ラフト",
    "crossing": "壁の横断を減らす",
    "gapSize": "隙間",
    "slope": "傾斜タイプ",
    "spiral": "スパイラル花瓶",
    "bed": "ビルドプレートのみ",
    "generator": "生成方式",
    "order": "順序",
    "hole": "穴補正",
    "contour": "輪郭補正",
    "points": "点間距離",
    "loops": "周回数"
  }
};
  const tr=key=>TEXTS[lang][key];
  const processLabels=__PROCESS_LABELS__;
  function processLabel(key){
    const terms=processLabels[key];
    return terms ? terms.map(term=>tr(term)||term).join(" · ") : tr("settings");
  }
  function restoreSelections() {
    try {
      var sp = localStorage.getItem("mw_ac_printer");
      var selP = document.getElementById("selPrinter");
      if (sp && selP && selP.querySelector('option[value="' + sp.replace(/"/g, '\\"') + '"]')) selP.value = sp;
      var sm = localStorage.getItem("mw_ac_mode");
      var selT = document.getElementById("selTarget");
      if ((sm === "stock" || sm === "cloud") && selT) selT.value = sm;
      var sf = localStorage.getItem("mw_ac_flush");
      var selF = document.getElementById("selFlush");
      if ((sf === "keep" || sf === "1.0" || sf === "1.15") && selF) selF.value = sf;
    } catch (e) {}
  }

  var cachedActiveProfiles = null;

  function renderActiveProfileBanner() {
    var selP = document.getElementById("selPrinter");
    var box = document.getElementById("activeProfileInfo");
    var txt = document.getElementById("activeProfileText");
    if (!selP || !box || !txt) return;
    if (selP.value !== "__ACTIVE_ORCA__") {
      box.style.display = "none";
      return;
    }
    box.style.display = "flex";
    if (!cachedActiveProfiles) {
      txt.textContent = tr("reading");
      return;
    }
    if (!cachedActiveProfiles.found) {
      txt.textContent = tr("missing");
      return;
    }
    var parts = [];
    parts.push(tr("printer")+": " + cachedActiveProfiles.machine);
    if (cachedActiveProfiles.process) {
      parts.push(tr("lblProcess")+": " + cachedActiveProfiles.process);
    }
    if (cachedActiveProfiles.filaments && cachedActiveProfiles.filaments.length) {
      parts.push(tr("filaments")+": " + cachedActiveProfiles.filaments.length);
    }
    txt.textContent = parts.join("  ·  ");
  }

  function requestActiveProfiles() {
    try { B.postMessage({ type: "get_active_profiles" }); } catch (e) {}
  }

  document.getElementById("selPrinter").onchange = function () {
    try { localStorage.setItem("mw_ac_printer", this.value); } catch (e) {}
    choices={};
    renderActiveProfileBanner();
    if (this.value === "__ACTIVE_ORCA__") requestActiveProfiles();
    reprocess();
  };
  document.getElementById("btnRefreshActive").onclick = function () {
    cachedActiveProfiles = null;
    choices={};
    renderActiveProfileBanner();
    requestActiveProfiles();
    reprocess();
  };
  document.getElementById("selTarget").onchange = function () {
    try { localStorage.setItem("mw_ac_mode", this.value); } catch (e) {}
    reprocess();
  };
  document.getElementById("selFlush").onchange = function () {
    try { localStorage.setItem("mw_ac_flush", this.value); } catch (e) {}
    reprocess();
  };

  function applyLang() {
    var t = TEXTS[lang] || TEXTS.en;
    Object.keys(t).forEach(function (id) {
      var el = document.getElementById(id);
      if (el) el.textContent = t[id];
    });
    var gA = document.getElementById("grpAce");
    var g2 = document.getElementById("grpK2");
    var gC = document.getElementById("grpClassic");
    refreshOptions();
    if(lastSummary&&!busy){
      element("vSup").textContent=lastSummary.supports_enabled?t.supYes:t.supNo;
      reviewResult(lastSummary);
    }
    element("grpOrca").label=t.active+" · OrcaSlicer";
    if(gA)gA.label=t.multi;
    if(g2)g2.label=t.series;
    if(gC)gC.label=t.classic;
    document.documentElement.lang=lang==="pt"?"pt-BR":lang;
    element("btnLang").value=lang;
    element("btnLang").setAttribute("aria-label",t.language);
    element("btnRefreshActive").title=t.refresh;
    renderActiveProfileBanner();
    updateStatus();
    if(errorKey)showError(errorKey,errorDetail);
  }

  document.getElementById("btnLang").onchange = function () {
    lang = this.value;
    try { localStorage.setItem("mw_kx_lang", lang); } catch (e) {}
    applyLang();
  };

  let errorKey="",errorDetail="";
  function showError(key,detail="") {
    errorKey=key;
    errorDetail=detail;
    const msg=key?tr(key)+detail:"";
    var box = document.getElementById("errBox");
    if (!msg) { box.classList.remove("show"); box.textContent = ""; return; }
    box.textContent = msg;
    box.classList.add("show");
  }

  function setBusy(isBusy, label) {
    busy=isBusy;
    for(const id of ["btnLang","btnDownload","btnSave"])element(id).disabled=busy;
    for(const id of ["selPrinter","selProcess","selFlush","selExport","adaptNozzle","btnRefreshActive"])
      element(id).disabled=busy;
    refreshOptions();
    var btnPick = document.getElementById("btnPick");
    btnPick.disabled = !!busy;
    btnPick.textContent = label || TEXTS[lang].btnPick;
  }

  var CRC_TABLE = (function () {
    var t = new Uint32Array(256);
    for (var i = 0; i < 256; i++) {
      var c = i;
      for (var k = 0; k < 8; k++) c = (c & 1) ? (0xEDB88320 ^ (c >>> 1)) : (c >>> 1);
      t[i] = c >>> 0;
    }
    return t;
  })();

  function crc32Update(c, u8) {
    for (var i = 0; i < u8.length; i++) c = CRC_TABLE[(c ^ u8[i]) & 0xFF] ^ (c >>> 8);
    return c;
  }

  function crc32(u8) {
    return (crc32Update(0xFFFFFFFF, u8) ^ 0xFFFFFFFF) >>> 0;
  }

  function parseZipEntries(u8) {
    var dv = new DataView(u8.buffer, u8.byteOffset, u8.byteLength);
    var eocd = -1;
    var minOff = Math.max(0, u8.length - 65557);
    for (var i = u8.length - 22; i >= minOff; i--) {
      if (dv.getUint32(i, true) === 0x06054B50) { eocd = i; break; }
    }
    if (eocd < 0) throw new Error("Invalid .3mf archive (EOCD not found).");
    var cdCount = dv.getUint16(eocd + 10, true);
    var cdOffset = dv.getUint32(eocd + 16, true);
    var dec = new TextDecoder("utf-8");
    var entries = [];
    var pos = cdOffset;
    for (var n = 0; n < cdCount; n++) {
      if (dv.getUint32(pos, true) !== 0x02014B50) throw new Error("Invalid .3mf central directory.");
      var flags = dv.getUint16(pos + 8, true);
      var method = dv.getUint16(pos + 10, true);
      var dosTime = dv.getUint16(pos + 12, true);
      var dosDate = dv.getUint16(pos + 14, true);
      var crc = dv.getUint32(pos + 16, true);
      var compSize = dv.getUint32(pos + 20, true);
      var uncompSize = dv.getUint32(pos + 24, true);
      var nameLen = dv.getUint16(pos + 28, true);
      var extraLen = dv.getUint16(pos + 30, true);
      var commentLen = dv.getUint16(pos + 32, true);
      var lhOffset = dv.getUint32(pos + 42, true);
      var nameBytes = u8.subarray(pos + 46, pos + 46 + nameLen);
      var name = dec.decode(nameBytes);
      pos += 46 + nameLen + extraLen + commentLen;
      if (dv.getUint32(lhOffset, true) !== 0x04034B50) throw new Error("Invalid .3mf local header for " + name);
      var lhNameLen = dv.getUint16(lhOffset + 26, true);
      var lhExtraLen = dv.getUint16(lhOffset + 28, true);
      var dataStart = lhOffset + 30 + lhNameLen + lhExtraLen;
      entries.push({
        name: name,
        nameBytes: nameBytes,
        flags: flags & ~0x0008,
        method: method,
        dosTime: dosTime,
        dosDate: dosDate,
        crc: crc,
        compSize: compSize,
        uncompSize: uncompSize,
        compData: u8.subarray(dataStart, dataStart + compSize)
      });
    }
    return entries;
  }

  async function unzipEntryText(entry) {
    if (entry.method === 0) return new TextDecoder("utf-8").decode(entry.compData);
    if (entry.method === 8) {
      var ds = new DecompressionStream("deflate-raw");
      var stream = new Blob([entry.compData]).stream().pipeThrough(ds);
      return await new Response(stream).text();
    }
    throw new Error("Unsupported ZIP method " + entry.method + " for " + entry.name);
  }

  async function compressUtf8(text) {
    var raw = new TextEncoder().encode(text);
    var crc = crc32(raw);
    if (typeof CompressionStream !== "undefined") {
      var cs = new CompressionStream("deflate-raw");
      var ab = await new Response(new Blob([raw]).stream().pipeThrough(cs)).arrayBuffer();
      return { method: 8, crc: crc, uncompSize: raw.length, compData: new Uint8Array(ab) };
    }
    return { method: 0, crc: crc, uncompSize: raw.length, compData: raw };
  }

  function concatU8(chunks, totalLen) {
    if (chunks.length === 1) return chunks[0];
    var out = new Uint8Array(totalLen);
    var off = 0;
    for (var i = 0; i < chunks.length; i++) {
      out.set(chunks[i], off);
      off += chunks[i].length;
    }
    return out;
  }

  function indexOfBytes(hay, needle, fromIdx) {
    var start = fromIdx || 0;
    var nLen = needle.length;
    var limit = hay.length - nLen;
    var first = needle[0];
    for (var i = start; i <= limit; i++) {
      if (hay[i] !== first) continue;
      var ok = true;
      for (var j = 1; j < nLen; j++) {
        if (hay[i + j] !== needle[j]) { ok = false; break; }
      }
      if (ok) return i;
    }
    return -1;
  }

  function isBuildTagBoundary(b) {
    return b === 0x3E || b === 0x20 || b === 0x09 || b === 0x0D || b === 0x0A;
  }

  function patchModelHeaderText(headText, pt) {
    var ver = String((pt && pt.orca_client_version) || "02.08.01.55");
    var orcaVer = String((pt && pt.orca_version) || "2.5.2");
    var out = headText.replace(/BambuStudio-[\\d\\.]+/g, "BambuStudio-" + ver);
    if (out.indexOf('name="OrcaSlicer"') < 0) {
      var target = '<metadata name="Application">BambuStudio-' + ver + "</metadata>";
      if (out.indexOf(target) >= 0) {
        out = out.replace(target, target + '\\n <metadata name="OrcaSlicer">' + orcaVer + "</metadata>");
      }
    }
    return out;
  }

  function centerBuildSegmentText(buildText, pt) {
    if (!pt || !pt.src_bounds || !pt.dst_bounds) return buildText;
    var sminX = pt.src_bounds[0], smaxX = pt.src_bounds[1], sminY = pt.src_bounds[2], smaxY = pt.src_bounds[3];
    var dminX = pt.dst_bounds[0], dmaxX = pt.dst_bounds[1], dminY = pt.dst_bounds[2], dmaxY = pt.dst_bounds[3];
    var srcW = smaxX - sminX, srcH = smaxY - sminY;
    var dstW = dmaxX - dminX, dstH = dmaxY - dminY;
    var srcCx = (sminX + smaxX) / 2.0, srcCy = (sminY + smaxY) / 2.0;
    var dstCx = (dminX + dmaxX) / 2.0, dstCy = (dminY + dmaxY) / 2.0;
    var dx = dstCx - srcCx, dy = dstCy - srcCy;
    if (Math.abs(dx) < 0.5 && Math.abs(dy) < 0.5 && Math.abs(dstW - srcW) < 0.5 && Math.abs(dstH - srcH) < 0.5) {
      return buildText;
    }
    var gap = (typeof pt.gap_factor === "number" && pt.gap_factor > 1.0) ? pt.gap_factor : 1.2;
    var pitchXSrc = srcW * gap, pitchXDst = dstW * gap;
    var pitchYSrc = srcH * gap, pitchYDst = dstH * gap;
    function fmtNum(v) {
      var s = v.toFixed(6).replace(/0+$/, "").replace(/\\.$/, "");
      return (s === "-0" || !s) ? "0" : s;
    }
    return buildText.replace(/(<item\\b[^>]*\\btransform=")([^"]+)(")/g, function (full, prefix, tfStr, suffix) {
      var parts = tfStr.trim().split(/\\s+/);
      if (parts.length !== 12) return full;
      var tx = parseFloat(parts[9]);
      var ty = parseFloat(parts[10]);
      if (!isFinite(tx) || !isFinite(ty)) return full;
      var col = (tx >= sminX - 10.0 && tx <= smaxX + 10.0) ? 0 : Math.round((tx - srcCx) / pitchXSrc);
      var row = (ty >= sminY - 10.0 && ty <= smaxY + 10.0) ? 0 : Math.round((ty - srcCy) / pitchYSrc);
      tx += col * (pitchXDst - pitchXSrc) + dx;
      ty += row * (pitchYDst - pitchYSrc) + dy;
      parts[9] = fmtNum(tx);
      parts[10] = fmtNum(ty);
      return prefix + parts.join(" ") + suffix;
    });
  }

  async function patchLargeModelEntry(entry, pt) {
    var enc = new TextEncoder();
    var dec = new TextDecoder("utf-8");
    var TOK_RESOURCES = enc.encode("<resources");
    var TOK_BUILD = enc.encode("<build");
    var TOK_BUILD_END = enc.encode("</build>");

    var inStream;
    if (entry.method === 0) {
      inStream = new Blob([entry.compData]).stream();
    } else if (entry.method === 8) {
      inStream = new Blob([entry.compData]).stream().pipeThrough(new DecompressionStream("deflate-raw"));
    } else {
      throw new Error("Unsupported ZIP method " + entry.method + " for " + entry.name);
    }

    var cs = new CompressionStream("deflate-raw");
    var writer = cs.writable.getWriter();
    var compReader = cs.readable.getReader();
    var outChunks = [];
    var outTotal = 0;
    var drainPromise = (async function () {
      while (true) {
        var r = await compReader.read();
        if (r.done) break;
        outChunks.push(r.value);
        outTotal += r.value.length;
      }
    })();

    var crcState = 0xFFFFFFFF;
    var uncompSize = 0;
    async function emit(u8) {
      if (!u8 || u8.length === 0) return;
      crcState = crc32Update(crcState, u8);
      uncompSize += u8.length;
      await writer.write(u8);
    }

    var phase = "head";
    var headChunks = [];
    var headLen = 0;
    var bodyCarry = new Uint8Array(0);
    var buildChunks = [];
    var buildLen = 0;
    var HEAD_CAP = 262144;
    var TAIL_CARRY = 8;

    async function processBodyBytes(buf, isFinal) {
      var data = buf;
      while (data.length > 0 || isFinal) {
        if (phase === "tail") {
          if (data.length > 0) await emit(data);
          break;
        }
        if (phase === "body") {
          var combined = bodyCarry.length ? concatU8([bodyCarry, data], bodyCarry.length + data.length) : data;
          data = new Uint8Array(0);
          var searchFrom = 0;
          var foundIdx = -1;
          while (true) {
            var idx = indexOfBytes(combined, TOK_BUILD, searchFrom);
            if (idx < 0) break;
            if (idx + TOK_BUILD.length >= combined.length) {
              if (!isFinal) {
                foundIdx = -2;
                break;
              }
              break;
            }
            if (isBuildTagBoundary(combined[idx + TOK_BUILD.length])) {
              foundIdx = idx;
              break;
            }
            searchFrom = idx + 1;
          }
          if (foundIdx >= 0) {
            await emit(combined.subarray(0, foundIdx));
            bodyCarry = new Uint8Array(0);
            phase = "in_build";
            data = combined.subarray(foundIdx);
            continue;
          }
          if (isFinal) {
            await emit(combined);
            bodyCarry = new Uint8Array(0);
            phase = "tail";
            break;
          }
          var keep = (foundIdx === -2) ? Math.min(combined.length, TAIL_CARRY + 1) : Math.min(combined.length, TAIL_CARRY);
          if (combined.length > keep) {
            await emit(combined.subarray(0, combined.length - keep));
            bodyCarry = combined.slice(combined.length - keep);
          } else {
            bodyCarry = combined.slice();
          }
          break;
        }
        if (phase === "in_build") {
          var endIdx = indexOfBytes(data, TOK_BUILD_END, 0);
          var lookBuf = data;
          if (endIdx < 0 && buildChunks.length > 0) {
            var prev = buildChunks[buildChunks.length - 1];
            var ovLen = Math.min(prev.length, TOK_BUILD_END.length - 1);
            var overlap = concatU8([prev.subarray(prev.length - ovLen), data.subarray(0, Math.min(data.length, TOK_BUILD_END.length))], ovLen + Math.min(data.length, TOK_BUILD_END.length));
            var ovIdx = indexOfBytes(overlap, TOK_BUILD_END, 0);
            if (ovIdx >= 0 && ovIdx < ovLen) {
              var extraFromData = (ovIdx + TOK_BUILD_END.length) - ovLen;
              var fullBuild = concatU8(buildChunks.concat([data.subarray(0, extraFromData)]), buildLen + extraFromData);
              buildChunks = [];
              buildLen = 0;
              var patchedCross = enc.encode(centerBuildSegmentText(dec.decode(fullBuild), pt));
              await emit(patchedCross);
              phase = "tail";
              data = data.subarray(extraFromData);
              continue;
            }
          }
          if (endIdx >= 0) {
            var cut = endIdx + TOK_BUILD_END.length;
            buildChunks.push(lookBuf.subarray(0, cut));
            buildLen += cut;
            var allBuild = concatU8(buildChunks, buildLen);
            buildChunks = [];
            buildLen = 0;
            var patched = enc.encode(centerBuildSegmentText(dec.decode(allBuild), pt));
            await emit(patched);
            phase = "tail";
            data = lookBuf.subarray(cut);
            continue;
          }
          if (data.length > 0) {
            buildChunks.push(data.slice());
            buildLen += data.length;
          }
          if (isFinal) {
            var rawRest = concatU8(buildChunks, buildLen);
            buildChunks = [];
            buildLen = 0;
            await emit(rawRest);
            phase = "tail";
          }
          break;
        }
      }
    }

    var inReader = inStream.getReader();
    try {
      while (true) {
        var step = await inReader.read();
        if (step.done) break;
        var chunk = step.value;
        if (!chunk || chunk.length === 0) continue;
        if (phase === "head") {
          headChunks.push(chunk);
          headLen += chunk.length;
          var hBuf = concatU8(headChunks, headLen);
          var rIdx = indexOfBytes(hBuf, TOK_RESOURCES, 0);
          var bIdx = indexOfBytes(hBuf, TOK_BUILD, 0);
          var splitIdx = -1;
          if (rIdx >= 0 && bIdx >= 0) splitIdx = Math.min(rIdx, bIdx);
          else if (rIdx >= 0) splitIdx = rIdx;
          else if (bIdx >= 0) splitIdx = bIdx;
          if (splitIdx >= 0 || headLen >= HEAD_CAP) {
            var cutAt = splitIdx >= 0 ? splitIdx : hBuf.length;
            var headPatched = enc.encode(patchModelHeaderText(dec.decode(hBuf.subarray(0, cutAt)), pt));
            await emit(headPatched);
            headChunks = [];
            headLen = 0;
            phase = "body";
            if (cutAt < hBuf.length) await processBodyBytes(hBuf.subarray(cutAt), false);
          }
        } else {
          await processBodyBytes(chunk, false);
        }
      }
      if (phase === "head") {
        var hFinal = concatU8(headChunks, headLen);
        headChunks = [];
        headLen = 0;
        var rIdxF = indexOfBytes(hFinal, TOK_RESOURCES, 0);
        var bIdxF = indexOfBytes(hFinal, TOK_BUILD, 0);
        var splitF = -1;
        if (rIdxF >= 0 && bIdxF >= 0) splitF = Math.min(rIdxF, bIdxF);
        else if (rIdxF >= 0) splitF = rIdxF;
        else if (bIdxF >= 0) splitF = bIdxF;
        if (splitF >= 0) {
          await emit(enc.encode(patchModelHeaderText(dec.decode(hFinal.subarray(0, splitF)), pt)));
          phase = "body";
          await processBodyBytes(hFinal.subarray(splitF), true);
        } else {
          await emit(enc.encode(patchModelHeaderText(dec.decode(hFinal), pt)));
        }
      } else {
        await processBodyBytes(new Uint8Array(0), true);
      }
      if(phase!=="tail")throw Error(tr("position"));
      await writer.close();
      await drainPromise;
    } catch (err) {
      try { await writer.abort(err); } catch (e) {}
      try { await drainPromise; } catch (e) {}
      throw err;
    }

    return {
      __precompressed: true,
      method: 8,
      crc: (crcState ^ 0xFFFFFFFF) >>> 0,
      uncompSize: uncompSize,
      compData: concatU8(outChunks, outTotal)
    };
  }

  async function buildRepackedZip(entries, replacements) {
    var parts = [];
    var cdRecords = [];
    var offset = 0;
    var enc = new TextEncoder();
    var seen = {};

    async function pushEntry(nameBytes, flags, method, dosTime, dosDate, crc, uncompSize, compData) {
      var lfh = new Uint8Array(30 + nameBytes.length);
      var dv = new DataView(lfh.buffer);
      dv.setUint32(0, 0x04034B50, true);
      dv.setUint16(4, 20, true);
      dv.setUint16(6, flags, true);
      dv.setUint16(8, method, true);
      dv.setUint16(10, dosTime, true);
      dv.setUint16(12, dosDate, true);
      dv.setUint32(14, crc, true);
      dv.setUint32(18, compData.length, true);
      dv.setUint32(22, uncompSize, true);
      dv.setUint16(26, nameBytes.length, true);
      dv.setUint16(28, 0, true);
      lfh.set(nameBytes, 30);
      parts.push(lfh, compData);

      var cd = new Uint8Array(46 + nameBytes.length);
      var cdv = new DataView(cd.buffer);
      cdv.setUint32(0, 0x02014B50, true);
      cdv.setUint16(4, 20, true);
      cdv.setUint16(6, 20, true);
      cdv.setUint16(8, flags, true);
      cdv.setUint16(10, method, true);
      cdv.setUint16(12, dosTime, true);
      cdv.setUint16(14, dosDate, true);
      cdv.setUint32(16, crc, true);
      cdv.setUint32(20, compData.length, true);
      cdv.setUint32(24, uncompSize, true);
      cdv.setUint16(28, nameBytes.length, true);
      cdv.setUint16(30, 0, true);
      cdv.setUint16(32, 0, true);
      cdv.setUint16(34, 0, true);
      cdv.setUint16(36, 0, true);
      cdv.setUint32(38, 0, true);
      cdv.setUint32(42, offset, true);
      cd.set(nameBytes, 46);
      cdRecords.push(cd);
      offset += lfh.length + compData.length;
    }

    for (var i = 0; i < entries.length; i++) {
      var e = entries[i];
      if (/^Metadata\\/(process|machine|filament)_settings_\\d+\\.config$/.test(e.name) || /^Metadata\\/plate_\\d+\\.json$/.test(e.name)) {
        continue;
      }
      if (Object.prototype.hasOwnProperty.call(replacements, e.name)) {
        seen[e.name] = true;
        var rv = replacements[e.name];
        var rep = (rv && rv.__precompressed) ? rv : await compressUtf8(rv);
        await pushEntry(e.nameBytes, 0x0800, rep.method, e.dosTime, e.dosDate, rep.crc, rep.uncompSize, rep.compData);
      } else {
        await pushEntry(e.nameBytes, e.flags, e.method, e.dosTime, e.dosDate, e.crc, e.uncompSize, e.compData);
      }
    }
    var extraKeys = Object.keys(replacements);
    for (var j = 0; j < extraKeys.length; j++) {
      var k = extraKeys[j];
      if (!seen[k]) {
        var repNew = await compressUtf8(replacements[k]);
        await pushEntry(enc.encode(k), 0x0800, repNew.method, 0, 0x5421, repNew.crc, repNew.uncompSize, repNew.compData);
      }
    }

    var cdOffset = offset;
    var cdSize = 0;
    for (var c = 0; c < cdRecords.length; c++) {
      parts.push(cdRecords[c]);
      cdSize += cdRecords[c].length;
    }
    var eocd = new Uint8Array(22);
    var edv = new DataView(eocd.buffer);
    edv.setUint32(0, 0x06054B50, true);
    edv.setUint16(8, cdRecords.length, true);
    edv.setUint16(10, cdRecords.length, true);
    edv.setUint32(12, cdSize, true);
    edv.setUint32(16, cdOffset, true);
    parts.push(eocd);
    return new Blob(parts, { type: "application/vnd.ms-package.3dmanufacturing-3dmodel+xml" });
  }

  // Read only mesh bounds and component transforms, keeping large files streamed.
  async function inspectGeometry(entries) {
    const objects = new Map(), builds = new Map();
    const identity = [1,0,0,0,1,0,0,0,1,0,0,0];
    const model = "3D/3dmodel.model";
    const attr = (tag, key) => {
      const match = tag.match(new RegExp('(?:^|\\\\s)' + key + '="([^"]*)"'));
      return match && match[1];
    };
    const transform = tag => {
      const raw = attr(tag, 'transform');
      return raw ? raw.trim().split(/\\s+/).map(Number) : identity;
    };
    for (const entry of entries.filter(e => /\\.model$/i.test(e.name))) {
      let stream = new Blob([entry.compData]).stream();
      if (entry.method === 8) stream = stream.pipeThrough(new DecompressionStream("deflate-raw"));
      else if (entry.method !== 0) throw Error(tr("invalid"));
      const reader = stream.getReader(), decoder = new TextDecoder();
      let carry = "", object;
      while (true) {
        const part = await reader.read();
        const chunk = carry + decoder.decode(part.value, {stream: !part.done});
        const end = chunk.lastIndexOf(">");
        carry = chunk.slice(end + 1);
        const tags = /<(object|component|vertex|item|triangle|model)\\b[^>]*>/g;
        let match;
        const complete = chunk.slice(0, end + 1);
        while ((match = tags.exec(complete))) {
          const tag = match[0], kind = match[1];
          if (kind === 'model' && ![null,'millimeter'].includes(attr(tag,'unit'))) return null;
          if (kind === "object") {
            object = {lo:[Infinity,Infinity,Infinity], hi:[-Infinity,-Infinity,-Infinity], children:[], painted:false};
            objects.set(entry.name + ":" + attr(tag,"id"), object);
          } else if (kind === "item" && entry.name === model) {
            const id = attr(tag,"objectid");
            if (!builds.has(id)) builds.set(id,[]);
            builds.get(id).push(transform(tag));
          } else if (object && kind === "component") {
            const path = (attr(tag,"p:path") || entry.name).replace(/^\\//,"");
            object.children.push([path + ":" + attr(tag,"objectid"), transform(tag)]);
          } else if (object && kind === "vertex") {
            const xyz = ["x","y","z"].map(k=>Number(attr(tag,k)));
            for (let i=0;i<3;i++) {
              object.lo[i]=Math.min(object.lo[i], xyz[i]);
              object.hi[i]=Math.max(object.hi[i], xyz[i]);
            }
          } else if (object && kind === "triangle" && /(?:paint_color|mmu_segmentation|painted_facets)=/.test(tag)) {
            object.painted=true;
          }
        }
        if (part.done) break;
      }
    }
    function bounds(key, matrix, depth=0) {
      const obj=objects.get(key);
      if(!obj || depth>16 || matrix.length!==12 || !matrix.every(Number.isFinite))return null;
      const box={lo:[Infinity,Infinity,Infinity],hi:[-Infinity,-Infinity,-Infinity],painted:obj.painted};
      function merge(lo,hi){
        for(let i=0;i<3;i++){
          let min=matrix[9+i],max=min;
          for(let j=0;j<3;j++){
            const v=matrix[j*3+i];
            min+=Math.min(lo[j]*v,hi[j]*v);
            max+=Math.max(lo[j]*v,hi[j]*v);
          }
          box.lo[i]=Math.min(box.lo[i],min);
          box.hi[i]=Math.max(box.hi[i],max);
        }
      }
      if(obj.lo.every(Number.isFinite))merge(obj.lo,obj.hi);
      for(const [ref,tf] of obj.children){
        const sub=bounds(ref,tf,depth+1);
        if(!sub)return null;
        merge(sub.lo,sub.hi);
        box.painted ||= sub.painted;
      }
      return box.lo.every(Number.isFinite) ? box : null;
    }
    const boxes=new Map();
    for(const [id,transforms] of builds)boxes.set(id,transforms.map(tf=>bounds(model+":"+id,tf)));
    return boxes;
  }

  function checkPlates(summary, geometry, transform) {
    const [xmin,xmax,ymin,ymax]=summary.bounds;
    const [sx,ex,sy,ey]=transform.src_bounds;
    const pitchX=(ex-sx)*transform.gap_factor, pitchY=(ey-sy)*transform.gap_factor;
    const cx=(sx+ex)/2,cy=(sy+ey)/2;
    const counts=new Map();
    for(const plate of summary.plates){
      const slots=new Set();
      let margin=Infinity,unknown=false,painted=false,high=false;
      for(const item of plate.items){
        item.slots.forEach(slot=>slots.add(slot));
        const index=counts.get(item.id)||0;
        counts.set(item.id,index+1);
        const box=geometry?.get(item.id)?.[index];
        if(!box){unknown=true;continue;}
        const x=(box.lo[0]+box.hi[0])/2, y=(box.lo[1]+box.hi[1])/2;
        const dx=(xmin+xmax)/2-cx-Math.round((x-cx)/pitchX)*pitchX;
        const dy=(ymin+ymax)/2-cy-Math.round((y-cy)/pitchY)*pitchY;
        margin=Math.min(margin,box.lo[0]+dx-xmin,xmax-box.hi[0]-dx,box.lo[1]+dy-ymin,ymax-box.hi[1]-dy);
        painted ||= box.painted;
        high ||= summary.height>0 && box.hi[2]>summary.height;
      }
      plate.slots=[...slots].sort((a,b)=>a-b);
      plate.painted=painted;
      plate.margin=Number.isFinite(margin)?margin:null;
      plate.unknown=unknown;
      plate.high=high;
    }
  }

  var currentFile=null, lastSummary=null, busy=false, choices={}, geometryCache=null, choicesChanged=false;
  const element=id=>document.getElementById(id);

  const make=(parent,tag,text)=>{
    const el=document.createElement(tag);
    if(text!=null)el.textContent=text;
    parent.appendChild(el);
    return el;
  };
  function refreshOptions(){
    const active=element("selPrinter").value==="__ACTIVE_ORCA__";
    element("optProcess").disabled=!active;
    if(!active)element("selProcess").value="creator";
    element("selTarget").disabled=busy||element("selExport").value==="share";
    element("exportHint").textContent=element("selExport").value==="share"
      ?tr("shareHint")
      :tr("localHint");
  }
  function reviewResult(s){
    const review=element("review");
    review.replaceChildren();
    const count=s.plates.reduce((sum,p)=>sum+p.items.length,0);
    const heading=make(review,"div",tr("nozzle")+" · "+(s.source_nozzle||"?")+" → "+s.nozzle+" mm");
    heading.className="review-heading";
    if(s.share) make(review,"small",tr("shareCopy"));
    else if(s.has_key) make(review,"small",tr("keyIncluded")).className="warn";
    if(s.review){
      const change=make(review,"details");
      change.open=true;
      make(change,"summary",s.changes.length?tr("changes"):tr("checkNozzle"));
      for(const [key,old,next] of s.changes){
        const unit=key.endsWith("speed")?" mm/s":key==="wall_loops"?"":" mm";
        make(change,"div",processLabel(key)+" · "+old+" → "+next+unit);
      }
      if(!element("adaptNozzle").checked)make(change,"p",tr("disabled"));
    }
    if(s.cloud&&!s.share&&!s.has_key)make(review,"p",tr("noKey")).className="warn";
    const list=element("filChips");
    list.replaceChildren();
    s.filaments.forEach((fil,i)=>{
      const row=make(list,"label");
      row.className="mapping";
      const chip=make(row,"span","#"+(i+1)+" · "+fil.type);
      const dot=document.createElement("span");
      dot.className="fil-dot";
      if(/^#[0-9a-f]{6,8}$/i.test(fil.color))dot.style.backgroundColor=fil.color;
      chip.prepend(dot);
      const select=make(row,"select");
      for(const opt of fil.options){
        make(select,"option","#"+(opt.slot+1)+" · "+opt.name+(opt.color?" · "+opt.color:"")).value=opt.slot;
      }
      make(select,"option",fil.stock).value="-1";
      select.value=String(fil.slot);
      select.disabled=!fil.options.length;
      select.onchange=()=>{choicesChanged=true;choices[i]=Number(select.value);processFile(currentFile);};
      if(fil.missing)make(row,"small",tr("noMatch")).className="warn";
    });
    if(!s.plates.length){
      make(review,"p",tr("noPlates"));
      return;
    }
    const details=make(review,"details");
    details.open=true;
    make(details,"summary",tr("plates")+": "+s.plates.length+" · "+tr("parts")+": "+count);
    for(const plate of s.plates){
      const row=make(details,"div");
      row.className="plate-row";
      const slots=plate.slots||[];
      const info=tr("plate")+" "+plate.id+" · "+tr("parts")+": "+plate.items.length+" · "+tr("colors")+": "+slots.length;
      if(slots.length)make(row,"small",slots.map(n=>"#"+n+" "+(s.filaments[n-1]?.type||"?")).join(" · "));
      make(row,"strong",info);
      if(plate.painted)make(row,"small",tr("painted"));
      if(s.capacity&&slots.length>s.capacity)make(row,"small",tr("channels")).className="warn";
      if(plate.high||plate.margin!=null&&plate.margin<0)make(row,"small",tr("overflow")).className="warn";
      else if(plate.margin!=null&&plate.margin<5)make(row,"small",tr("edge")+" · "+plate.margin.toFixed(1)+" mm").className="warn";
      if(plate.unknown||plate.margin==null)make(row,"small",tr("unknown"));
      const overrides=plate.items.filter(item=>item.overrides.length);
      if(overrides.length){
        make(row,"small",tr("overrides"));
        for(const item of overrides){
          const names=item.overrides.map(processLabel);
          make(row,"small",item.name+" · "+names.join(", "));
        }
      }
    }
  }

  function selectFile(file){
    if(busy||!file)return;
    choices={};geometryCache=null;choicesChanged=false;
    processFile(file);
  }
  function reprocess(){
    refreshOptions();
    if(currentFile&&!busy){choicesChanged=true;processFile(currentFile);}
  }

  var pendingFastState = null;

  function renderSummaryAndDownload(s, outName, blob) {
    if (lastBlobUrl) URL.revokeObjectURL(lastBlobUrl);
    lastBlob=blob;
    lastBlobUrl = URL.createObjectURL(blob);
    lastOutName = outName || "converted_kobra_x.3mf";
    document.getElementById("vSrc").textContent = s.source_printer || "-";
    document.getElementById("vDst").textContent = s.target_printer || "-";
    document.getElementById("vLayer").textContent = (s.layer_height || "-") + " · " + (s.infill_density || "-");
    document.getElementById("vSup").textContent = s.supports_enabled ? TEXTS[lang].supYes : TEXTS[lang].supNo;
    document.getElementById("outName").textContent = lastOutName;

    lastSummary=s;
    reviewResult(s);
    element("resultCard").classList.add("show");
    const reviewNeeded=s.review||s.share||s.filaments.some(f=>f.missing)||!s.plates.length||
      s.plates.some(p=>p.painted||p.unknown||p.high||p.margin==null||p.margin<5||(s.capacity&&p.slots.length>s.capacity));
    if(!/Mac/.test(navigator.platform) && !reviewNeeded && !(s.cloud&&!s.has_key) && !choicesChanged)triggerDownload();
  }

  function processFile(file) {
    if (!file||busy) return;
    showError("");
    if (!file.name.toLowerCase().endsWith(".3mf")) {
      showError("invalid");
      return;
    }
    currentFile=file;
    lastSummary=null;
    element("resultCard").classList.remove("show");
    if(lastBlobUrl)URL.revokeObjectURL(lastBlobUrl);
    lastBlobUrl=null;
    lastBlob=null;
    saveKey=savePath="";
    updateStatus();
    setBusy(true, TEXTS[lang].converting);

    var reader = new FileReader();
    reader.onerror = function () {
      setBusy(false);
      showError("readError");
    };
    reader.onload = async function () {
      try {
        var bytes = new Uint8Array(reader.result);
        if (typeof DecompressionStream !== "undefined") {
          var entries = parseZipEntries(bytes);
          var projEntry = null;
          var msEntry = null;
          var modelEntry = null;
          for (var i = 0; i < entries.length; i++) {
            if (entries[i].name === "Metadata/project_settings.config") {
              if(projEntry)throw Error(tr("invalid"));
              projEntry = entries[i];
            }
            else if (entries[i].name === "Metadata/model_settings.config") msEntry = entries[i];
            else if (entries[i].name === "3D/3dmodel.model") modelEntry = entries[i];
          }
          if (!projEntry) {
            throw new Error("Metadata/project_settings.config not found. This .3mf may contain only raw 3D geometry without slicer settings.");
          }
          var projText = await unzipEntryText(projEntry);
          var isLargeModel = !!(modelEntry && modelEntry.uncompSize >= 5 * 1024 * 1024);
          var modelText = (modelEntry && !isLargeModel) ? await unzipEntryText(modelEntry) : "";
          if (!modelEntry || (isLargeModel && typeof CompressionStream === "undefined"))
            throw Error(tr("position"));
          const settings=msEntry?await unzipEntryText(msEntry):"";
          if(!geometryCache)geometryCache=await inspectGeometry(entries);
          if(element("selExport").value==="share"){
            for(const entry of entries){
              if(entry!==projEntry && /^Metadata\\/.*\\.(?:json|config|xml)$/i.test(entry.name) &&
                /printhost_|print_host|api_?key|access_code|password|auth_token/i.test(await unzipEntryText(entry)))
                throw Error(tr("credentials")+entry.name);
            }
          }
          if(!isLargeModel && !/<build\\b[\\s\\S]*?<item\\b[^>]*\\btransform="[^"]+"[\\s\\S]*?<\\/build>/.test(modelText))
            throw Error(tr("position"));
          var extraReps={};
          pendingFastState = { entries: entries, extraReps: extraReps, largeModelEntry: isLargeModel ? modelEntry : null };
          B.postMessage({
            type: "convert_metadata",
            filename: file.name,
            settings_xml: settings,
            project_settings_text: projText,
            model_xml: modelText,
            target_printer: document.getElementById("selPrinter").value,
            process_mode: element("selProcess").value,
            adapt: element("adaptNozzle").checked,
            share: element("selExport").value==="share",
            choices: choices,
            use_cloud_preset: element("selTarget").value === "cloud",
            flush_mode: document.getElementById("selFlush").value
          });
          return;
        }
        var bin = "";
        var chunk = 0x8000;
        for (var j = 0; j < bytes.length; j += chunk) {
          bin += String.fromCharCode.apply(null, bytes.subarray(j, j + chunk));
        }
        pendingFastState = null;
        B.postMessage({
          type: "convert_3mf",
          filename: file.name,
          b64: btoa(bin),
          target_printer: document.getElementById("selPrinter").value,
          process_mode: element("selProcess").value,
            adapt: element("adaptNozzle").checked,
            share: element("selExport").value==="share",
            choices: choices,
            use_cloud_preset: element("selTarget").value === "cloud",
          flush_mode: document.getElementById("selFlush").value
        });
      } catch (err) {
        pendingFastState = null;
        setBusy(false);
        const key=["credentials","position","invalid"].find(k=>err.message.startsWith(tr(k)));
        showError(key||"conversionError",key?err.message.slice(tr(key).length):"");
      } finally {
        try { document.getElementById("fileInput").value = ""; } catch (e) {}
      }
    };
    reader.readAsArrayBuffer(file);
  }

  function triggerDownload() {
    if (!lastBlobUrl||busy) return;
    var a = document.createElement("a");
    a.href = lastBlobUrl;
    a.download = lastOutName;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
  }

  let lastBlob=null,saveKey="",savePath="",pendingSave=null;
  function updateStatus(){
    element("saveStatus").textContent=saveKey?tr(saveKey)+(savePath?" "+savePath:""):"";
  }
  function sendChunk(payload){
    return new Promise((resolve,reject)=>{
      const timer=setTimeout(()=>{pendingSave=null;reject()},30000);
      pendingSave={request:payload.request,offset:payload.offset,resolve,reject,timer};
      B.postMessage(payload);
    });
  }
  element("btnSave").onclick=async function(){
    if(!lastBlob||busy)return;
    setBusy(true);
    saveKey="saving";
    savePath="";
    updateStatus();
    const request=Date.now().toString(36)+Math.random().toString(36).slice(2);
    try{
      for(let offset=0;offset<lastBlob.size;offset+=196608){
        const bytes=new Uint8Array(await lastBlob.slice(offset,offset+196608).arrayBuffer());
        let binary="";
        for(let i=0;i<bytes.length;i+=16384)
          binary+=String.fromCharCode.apply(null,bytes.subarray(i,i+16384));
        const result=await sendChunk({type:"save_chunk",request,offset,total:lastBlob.size,
          filename:lastOutName,data:btoa(binary)});
        if(!result.ok)throw result.error;
        if(offset+bytes.length===lastBlob.size){
          if(!result.path)throw "saveError";
          saveKey="saved";
          savePath=result.path;
        }
      }
    }catch(error){
      saveKey=error==="denied"?"denied":"saveError";
      B.postMessage({type:"cancel_save",request});
    }finally{
      setBusy(false);
      updateStatus();
    }
  };

  B.onMessage(async function (msg) {
    if (typeof msg === "string") {
      try { msg = JSON.parse(msg); } catch (e) { return; }
    }
    if(msg&&msg.type==="save_result"){
      if(pendingSave&&pendingSave.request===msg.request&&pendingSave.offset===msg.offset){
        clearTimeout(pendingSave.timer);
        pendingSave.resolve(msg);
        pendingSave=null;
      }
      return;
    }
    if (msg && msg.type === "active_profiles") {
      cachedActiveProfiles = msg.data || { found: false };
      renderActiveProfileBanner();
      return;
    }
    if (!msg || (msg.type !== "convert_result" && msg.type !== "convert_metadata_result")) return;

    if (!msg.ok) {
      pendingFastState = null;
      setBusy(false);
      const error=String(msg.error||"");
      if(error.startsWith("Review credentials in "))showError("credentials",error.slice("Review credentials in ".length).split(" / ")[0]);
      else if(error.includes("active OrcaSlicer profiles")||error.startsWith("Select the Anycubic"))showError("missing");
      else if(error.includes("process"))showError("processError");
      else if(error.includes("3mf"))showError("invalid");
      else showError("conversionError");
      return;
    }

    try {
      if (msg.type === "convert_metadata_result" && pendingFastState) {
        var st = pendingFastState;
        pendingFastState = null;
        var reps = Object.assign({}, st.extraReps || {});
        reps["Metadata/project_settings.config"] = msg.project_settings_text;
        reps["Metadata/slice_info.config"] = msg.slice_info_xml;
        if(msg.settings_xml)reps["Metadata/model_settings.config"]=msg.settings_xml;
        checkPlates(msg.summary,geometryCache,msg.plate_transform);
        if (msg.model_xml) {
          reps["3D/3dmodel.model"] = msg.model_xml;
        } else if (st.largeModelEntry && msg.plate_transform) {
          reps["3D/3dmodel.model"] = await patchLargeModelEntry(st.largeModelEntry, msg.plate_transform);
        }
        var outBlob = await buildRepackedZip(st.entries, reps);
        setBusy(false);
        renderSummaryAndDownload(msg.summary, msg.summary.output_filename, outBlob);
        return;
      }

      for(const plate of msg.summary.plates){
        plate.unknown=true;
        plate.slots=[...new Set(plate.items.flatMap(item=>item.slots))];
      }
      var raw = atob(msg.b64);
      var arr = new Uint8Array(raw.length);
      for (var i = 0; i < raw.length; i++) arr[i] = raw.charCodeAt(i);
      setBusy(false);
      renderSummaryAndDownload(
        msg.summary,
        msg.summary.output_filename,
        new Blob([arr], { type: "application/vnd.ms-package.3dmanufacturing-3dmodel+xml" })
      );
    } catch (err) {
      pendingFastState = null;
      setBusy(false);
      const key=["credentials","position","invalid"].find(k=>err.message.startsWith(tr(k)));
      showError(key||"conversionError",key?err.message.slice(tr(key).length):"");
    }
  });

  var dz = document.getElementById("dropZone");
  var fi = document.getElementById("fileInput");
  document.getElementById("btnPick").onclick = function (e) { e.stopPropagation(); fi.click(); };
  dz.onclick = function () { fi.click(); };
  fi.onchange = function () { if (fi.files && fi.files[0]) selectFile(fi.files[0]); };
  window.addEventListener("dragover", function (e) { e.preventDefault(); }, false);
  window.addEventListener("drop", function (e) {
    if (e.target !== dz && !dz.contains(e.target)) e.preventDefault();
  }, false);
  dz.ondragenter = function (e) { e.preventDefault(); e.stopPropagation(); dz.classList.add("drag"); };
  dz.ondragover = function (e) {
    e.preventDefault();
    e.stopPropagation();
    if (e.dataTransfer) e.dataTransfer.dropEffect = "copy";
    dz.classList.add("drag");
  };
  dz.ondragleave = function (e) { e.stopPropagation(); dz.classList.remove("drag"); };
  dz.ondrop = function (e) {
    e.preventDefault();
    e.stopPropagation();
    dz.classList.remove("drag");
    var dropped = null;
    if (e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      dropped = e.dataTransfer.files[0];
    } else if (e.dataTransfer && e.dataTransfer.items && e.dataTransfer.items.length > 0) {
      var item = e.dataTransfer.items[0];
      if (item && item.kind === "file" && item.getAsFile) dropped = item.getAsFile();
    }
    if (dropped) selectFile(dropped);
  };
  document.getElementById("btnDownload").onclick = triggerDownload;

  for(const id of ["selProcess","selExport","adaptNozzle"])element(id).onchange=reprocess;
  restoreSelections();
  applyLang();
  renderActiveProfileBanner();
  requestActiveProfiles();
})();
</script>
</body>
</html>
""".replace("__PLUGIN_VERSION__", PLUGIN_VERSION).replace("__PRINTER_OPTIONS__", _printer_options_html()).replace("__PROCESS_LABELS__", json.dumps(PROCESS_LABELS))


class MakerWorldKobraXPage(orca.pages.PagesPluginCapabilityBase):
    def get_name(self):
        return "MakerWorld → Anycubic"

    def get_ui(self):
        return PAGE_HTML

    def _cancel_save(self):
        transfer = getattr(self, "_transfer", None)
        if transfer:
            self._transfer = None
            transfer["file"].close()
            Path(transfer["file"].name).unlink(missing_ok=True)

    def _save_chunk(self, data):
        request = data["request"]
        offset = data["offset"]
        total = data["total"]
        name = data["filename"]
        if not isinstance(request, str) or not request or len(request) > 64:
            raise ValueError()
        if type(offset) is not int or type(total) is not int or not 0 <= offset < total:
            raise ValueError()
        if not isinstance(name, str) or not re.fullmatch(r'[^<>:"/\\|?*\x00-\x1f]{1,180}\.3mf', name, re.I):
            raise ValueError()
        if len(data["data"]) > 262144:
            raise ValueError()
        block = base64.b64decode(data["data"], validate=True)
        if not block or offset + len(block) > total:
            raise ValueError()
        if offset == 0:
            self._cancel_save()
            folder = Path.home() / "Downloads"
            folder.mkdir(exist_ok=True)
            file = tempfile.NamedTemporaryFile(dir=folder, suffix=".part", delete=False)
            self._transfer = {"request": request, "file": file, "total": total, "name": name}
        transfer = self._transfer
        file = transfer["file"]
        if (transfer["request"], transfer["total"], transfer["name"], file.tell()) != (request, total, name, offset):
            raise ValueError()
        file.write(block)
        if file.tell() < total:
            return None
        file.close()
        source = Path(file.name)
        with zipfile.ZipFile(source) as archive:
            archive.getinfo("Metadata/project_settings.config")
            archive.getinfo("3D/3dmodel.model")
        for index in range(10000):
            candidate = name if index == 0 else f"{name[:-4]} ({index}).3mf"
            target = source.parent / candidate
            try:
                with target.open("xb") as output:
                    try:
                        with source.open("rb") as input_file:
                            shutil.copyfileobj(input_file, output, 1024 * 1024)
                    except Exception:
                        output.close()
                        target.unlink(missing_ok=True)
                        raise
            except FileExistsError:
                continue
            self._cancel_save()
            return str(target)
        raise FileExistsError()

    def on_message(self, data):
        if isinstance(data, str):
            try:
                data = json.loads(data)
            except Exception:
                return
        if not isinstance(data, dict):
            return
        msg_type = data.get("type")
        if msg_type in ("save_chunk", "cancel_save"):
            request = data.get("request")
            reply = {"type": "save_result", "request": request, "offset": data.get("offset")}
            try:
                if msg_type == "cancel_save":
                    if getattr(self, "_transfer", None) and self._transfer["request"] == request:
                        self._cancel_save()
                    return
                reply.update(ok=True, path=self._save_chunk(data))
            except Exception as exc:
                self._cancel_save()
                reply.update(ok=False, error="denied" if isinstance(exc, PermissionError) else "saveError")
            self.post_message(reply)
            return
        if msg_type == "get_active_profiles":
            profiles = _read_active_orca_profiles()
            self.post_message({
                "type": "active_profiles",
                "data": {k: profiles[k] for k in ("found", "machine", "process", "filaments")},
            })
            return
        if msg_type == "convert_metadata":
            try:
                proj_text = data.get("project_settings_text") or ""
                model_text = data.get("model_xml") or ""
                settings_xml = data.get("settings_xml") or ""
                if not proj_text:
                    raise ValueError("Missing Metadata/project_settings.config payload.")
                mini_in = io.BytesIO()
                with zipfile.ZipFile(mini_in, "w", compression=zipfile.ZIP_STORED) as zw:
                    zw.writestr("Metadata/project_settings.config", proj_text.encode("utf-8"))
                    if settings_xml:
                        zw.writestr("Metadata/model_settings.config", settings_xml.encode("utf-8"))
                    if model_text:
                        zw.writestr("3D/3dmodel.model", model_text.encode("utf-8"))
                out_bytes, summary = convert_3mf_bytes(
                    mini_in.getvalue(),
                    filename=data.get("filename") or "project.3mf",
                    use_cloud_preset=bool(data.get("use_cloud_preset")),
                    flush_mode=str(data.get("flush_mode") or "keep"),
                    target_printer=str(data.get("target_printer") or ORCA_MACHINE_SYSTEM),
                    process_mode=data.get("process_mode", "creator"),
                    adapt=data.get("adapt", True), share=data.get("share", False),
                    choices=data.get("choices") or {},
                )
                with zipfile.ZipFile(io.BytesIO(out_bytes), "r") as zr:
                    zr_settings = zr.read("Metadata/model_settings.config").decode("utf-8") if settings_xml else ""
                    out_proj = zr.read("Metadata/project_settings.config").decode("utf-8")
                    out_slice = zr.read("Metadata/slice_info.config").decode("utf-8")
                    out_model = zr.read("3D/3dmodel.model").decode("utf-8") if "3D/3dmodel.model" in zr.namelist() else ""
                src_proj_obj = json.loads(proj_text)
                dst_proj_obj = json.loads(out_proj)
                plate_transform = {
                    "src_bounds": list(_parse_printable_area_bounds(src_proj_obj.get("printable_area"))),
                    "dst_bounds": list(_parse_printable_area_bounds(dst_proj_obj.get("printable_area"))),
                    "orca_client_version": ORCA_CLIENT_VERSION,
                    "orca_version": ORCA_VERSION,
                    "gap_factor": PLATE_GAP_FACTOR,
                }
                self.post_message({
                    "type": "convert_metadata_result",
                    "ok": True,
                    "project_settings_text": out_proj,
                    "slice_info_xml": out_slice,
                    "model_xml": out_model,
                    "settings_xml": zr_settings,
                    "plate_transform": plate_transform,
                    "summary": summary,
                })
            except Exception as exc:
                self.post_message({
                    "type": "convert_metadata_result",
                    "ok": False,
                    "error": str(exc),
                })
            return
        if msg_type != "convert_3mf":
            return
        try:
            raw = base64.b64decode(data.get("b64") or "")
            out_bytes, summary = convert_3mf_bytes(
                raw,
                filename=data.get("filename") or "project.3mf",
                use_cloud_preset=bool(data.get("use_cloud_preset")),
                flush_mode=str(data.get("flush_mode") or "keep"),
                target_printer=str(data.get("target_printer") or ORCA_MACHINE_SYSTEM),
                process_mode=data.get("process_mode", "creator"),
                adapt=data.get("adapt", True), share=data.get("share", False),
                choices=data.get("choices") or {},
            )
            self.post_message({
                "type": "convert_result",
                "ok": True,
                "b64": base64.b64encode(out_bytes).decode("ascii"),
                "summary": summary,
            })
        except Exception as exc:
            self.post_message({
                "type": "convert_result",
                "ok": False,
                "error": str(exc),
            })


@orca.plugin
class MakerWorldKobraXPlugin(orca.base):
    def register_capabilities(self):
        orca.register_capability(MakerWorldKobraXPage)
