# /// script
# requires-python = ">=3.12"
# dependencies = []
#
# [tool.orcaslicer.plugin]
# name = "MakerWorld to Anycubic Converter"
# description = "Convert MakerWorld / Bambu Studio .3mf projects to Anycubic printers (Kobra X, Kobra S1/Max, Kobra 3/V2/Max, Kobra 2, etc.) in OrcaSlicer 2.5+, preserving creator print settings, supports, infill, and multi-color painting."
# author = "rukasos"
# version = "1.1.2"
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
import os
import re
import zipfile

import orca

PLUGIN_VERSION = "1.1.2"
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
    fallback_apikey = ""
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
            if apikey and not fallback_apikey:
                fallback_apikey = apikey
                fallback_host = host
            if inherits == printer_id or name.startswith(printer_id):
                return (name or printer_id), host, apikey
    except Exception:
        pass
    return printer_id, fallback_host, fallback_apikey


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


def convert_3mf_bytes(raw_bytes: bytes, filename: str = "project.3mf", use_cloud_preset: bool = False, flush_mode: str = "keep", target_printer: str = ORCA_MACHINE_SYSTEM):
    """Convert a MakerWorld/Bambu .3mf payload to a stock Anycubic printer for OrcaSlicer 2.5.2.

    Returns ``(converted_bytes, summary_dict)``.
    """
    if not raw_bytes:
        raise ValueError("Empty .3mf file.")

    active_orca = None
    if str(target_printer or "").strip() == ACTIVE_ORCA_SENTINEL:
        active_orca = _read_active_orca_profiles()
        if not active_orca.get("found") or not active_orca.get("machine"):
            raise ValueError("Could not detect active OrcaSlicer profiles in OrcaSlicer.conf. Please select a target printer manually.")
        # Resolve base Anycubic specs from inherits or machine name (fallback to Kobra X specs if custom)
        base_candidate = active_orca.get("inherits") or active_orca.get("machine")
        matched_key = None
        for cand in (base_candidate, active_orca.get("machine")):
            if cand in ANYCUBIC_PRINTERS:
                matched_key = cand
                break
        if not matched_key:
            low_cand = (base_candidate + " " + active_orca.get("machine")).lower()
            for pid in ANYCUBIC_PRINTERS:
                if pid.lower() in low_cand or pid.replace(" 0.4 nozzle", "").lower() in low_cand:
                    matched_key = pid
                    break
        printer_id, printer_entry = _resolve_printer_entry(matched_key or ORCA_MACHINE_SYSTEM)
        machine_spec = copy.deepcopy(printer_entry["machine"])
        for ok, ov in (active_orca.get("machine_overrides") or {}).items():
            machine_spec[ok] = copy.deepcopy(ov)
        printer_slug = re.sub(r"[^a-z0-9]+", "_", active_orca["machine"].lower()).strip("_")[:40] or printer_entry["slug"]
    else:
        printer_id, printer_entry = _resolve_printer_entry(target_printer)
        machine_spec = printer_entry["machine"]
        printer_slug = printer_entry["slug"]

    files = {}
    with zipfile.ZipFile(io.BytesIO(raw_bytes), "r") as zf:
        for name in zf.namelist():
            files[name] = zf.read(name)

    if "Metadata/project_settings.config" not in files:
        raise ValueError("Metadata/project_settings.config not found. This .3mf may contain only raw 3D geometry without slicer settings.")

    proj = json.loads(files["Metadata/project_settings.config"].decode("utf-8"))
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
    if use_cloud_preset:
        cloud_name, cloud_host, cloud_apikey = _read_local_cloud_bridge(printer_id)
        if not active_orca:
            proj["printer_settings_id"] = cloud_name
        proj["host_type"] = "octoprint"
        proj["print_host"] = cloud_host
        if cloud_apikey:
            proj["printhost_apikey"] = cloud_apikey
        else:
            proj.pop("printhost_apikey", None)
    elif active_orca and active_orca.get("machine_overrides", {}).get("print_host"):
        # Preserve the active OrcaSlicer machine's own host/API key settings
        pass
    else:
        proj.pop("host_type", None)
        proj.pop("printhost_apikey", None)
        proj.pop("print_host", None)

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
    if active_orca and active_orca.get("filaments"):
        act_fils = active_orca["filaments"]
        stock_fil_ids = [
            act_fils[i] if i < len(act_fils) else act_fils[-1]
            for i in range(num_filaments)
        ]
    else:
        stock_fil_ids = [_stock_filament_for_type(printer_entry, t) for t in types]

    for k, v in list(proj.items()):
        if k.startswith("filament_") and isinstance(v, list) and len(v) != num_filaments and k not in ("filament_colour", "filament_type", "filament_settings_id"):
            base_item = v[0] if v else ""
            proj[k] = [base_item] * num_filaments

    proj["filament_colour"] = colours
    proj["filament_type"] = types
    proj["filament_settings_id"] = stock_fil_ids
    proj["filament_vendor"] = ["Anycubic"] * num_filaments
    proj["nozzle_diameter"] = ["0.4"] * num_filaments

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

    proc_diff_keys = sorted([k for k in CREATOR_PROCESS_KEYS if k in proj])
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

    summary = {
        "source_printer": original_printer,
        "target_printer": proj["printer_settings_id"],
        "process_base": base_proc_name,
        "layer_height": f"{layer_h:.2f} mm",
        "infill_density": str(proj.get("sparse_infill_density") or "-"),
        "supports_enabled": str(proj.get("enable_support") or "0") in ("1", "true", "True"),
        "num_filaments": num_filaments,
        "filaments": [{"color": colours[i], "type": types[i]} for i in range(num_filaments)],
        "output_filename": out_name,
    }
    return out_buf.getvalue(), summary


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
    display: flex; align-items: center; justify-content: space-between;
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
  .fil-row { display: flex; flex-wrap: wrap; gap: 6px; margin: 8px 0 14px; }
  .fil-chip {
    display: inline-flex; align-items: center; gap: 6px;
    padding: 4px 9px; border-radius: 999px; font-size: 11.5px; font-weight: 600;
    background: var(--bg); border: 1px solid var(--border);
  }
  .fil-dot {
    width: 11px; height: 11px; border-radius: 50%; border: 1px solid rgba(255,255,255,0.35);
  }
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
      <button id="btnLang" type="button">English</button>
    </div>
  </div>

  <div class="card">
    <div class="opts-grid">
      <div class="field" style="grid-column: 1 / -1;">
        <label id="lblPrinter" for="selPrinter">Target Anycubic Printer (0.4 nozzle)</label>
        <select id="selPrinter">
          __PRINTER_OPTIONS__
        </select>
        <div id="activeProfileInfo" style="display:none; margin-top:6px; padding:7px 10px; border-radius:8px; background:rgba(20,184,166,0.10); border:1px solid rgba(20,184,166,0.35); font-size:11.5px; color:var(--fg); align-items:center; justify-content:space-between; gap:8px;">
          <span id="activeProfileText" style="line-height:1.4;">Detecting active OrcaSlicer profiles...</span>
          <button id="btnRefreshActive" type="button" style="padding:3px 8px; font-size:11px; flex-shrink:0;">↻</button>
        </div>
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
          <option value="1.0">1.00 (Standard)</option>
          <option value="1.15">1.15 (Anti-bleed for light colors)</option>
        </select>
      </div>
    </div>
  </div>

  <div id="errBox" class="error-box"></div>

  <div class="card">
    <div id="dropZone" class="dropzone">
      <svg width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="#14b8a6" stroke-width="1.7" aria-hidden="true">
        <path d="M12 16V4m0 0l-4 4m4-4l4 4"/><path d="M20 16v2a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2v-2"/>
      </svg>
      <h2 id="dzTitle">Drop a MakerWorld .3mf file here</h2>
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
    <div class="result-actions">
      <span id="outName" style="font-size:12px; color:var(--fg-muted);"></span>
      <button id="btnDownload" type="button" class="primary">Download .3mf</button>
    </div>
  </div>
</div>

<script>
(function () {
  var B = window.orca || { onMessage: function () {}, postMessage: function () {} };
  var lang = "en";
  try {
    var saved = localStorage.getItem("mw_kx_lang");
    if (saved === "pt" || saved === "en") lang = saved;
  } catch (e) {}

  var lastBlobUrl = null;
  var lastOutName = "converted_kobra_x.3mf";

  var TEXTS = {
    en: {
      btnLang: "English",
      tSub: "Convert Bambu Lab / MakerWorld .3mf files to any Anycubic printer while preserving creator print settings.",
      lblPrinter: "Target Anycubic Printer (0.4 nozzle)",
      optActiveOrca: "★ Use Active OrcaSlicer Profiles (Auto)",
      lblTarget: "Profile Mode",
      optStock: "Stock Factory Preset (USB / LAN)",
      optCloud: "Anycubic Cloud Workbench (Auto API Key)",
      lblFlush: "Multi-Color Flush Multiplier",
      optKeep: "Keep project original (Recommended)",
      dzTitle: "Drop a MakerWorld .3mf file here",
      dzHint: "Preserves layer height, walls, infill, supports, and multi-color painting.",
      btnPick: "Choose .3mf file",
      resHead: "Conversion complete!",
      kSrc: "Original Printer",
      kDst: "Target Preset",
      kLayer: "Layer Height / Infill",
      kSup: "Supports",
      kFils: "Detected Filaments",
      btnDownload: "Download .3mf",
      supYes: "Enabled (preserved)",
      supNo: "Disabled",
      converting: "Converting..."
    },
    pt: {
      btnLang: "PT-BR",
      tSub: "Converta arquivos .3mf do MakerWorld / Bambu Lab para qualquer impressora Anycubic mantendo as configurações do criador.",
      lblPrinter: "Impressora Anycubic Destino (bico 0.4)",
      optActiveOrca: "★ Usar Perfis Ativos no OrcaSlicer (Automático)",
      lblTarget: "Modo do Perfil",
      optStock: "Padrão de Fábrica (USB / LAN)",
      optCloud: "Anycubic Cloud Workbench (API Key automática)",
      lblFlush: "Multiplicador de Purga Multi-Cor",
      optKeep: "Manter original do projeto (Recomendado)",
      dzTitle: "Arraste um arquivo .3mf do MakerWorld aqui",
      dzHint: "Mantém altura de camada, paredes, preenchimento, suportes e pintura multi-cor.",
      btnPick: "Selecionar arquivo .3mf",
      resHead: "Conversão concluída!",
      kSrc: "Impressora Original",
      kDst: "Perfil Destino",
      kLayer: "Camada / Preenchimento",
      kSup: "Suportes",
      kFils: "Filamentos Detectados",
      btnDownload: "Baixar .3mf",
      supYes: "Ativado (preservado)",
      supNo: "Desativado",
      converting: "Convertendo..."
    }
  };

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
      txt.textContent = (lang === "pt") ? "Lendo perfis ativos do OrcaSlicer..." : "Reading active OrcaSlicer profiles...";
      return;
    }
    if (!cachedActiveProfiles.found) {
      txt.textContent = (lang === "pt")
        ? "Nenhum perfil ativo encontrado em OrcaSlicer.conf. Selecione uma impressora manualmente."
        : "No active profile found in OrcaSlicer.conf. Please select a printer manually.";
      return;
    }
    var parts = [];
    parts.push((lang === "pt" ? "Impressora: " : "Printer: ") + cachedActiveProfiles.machine);
    if (cachedActiveProfiles.process) {
      parts.push((lang === "pt" ? "Processo: " : "Process: ") + cachedActiveProfiles.process);
    }
    if (cachedActiveProfiles.filaments && cachedActiveProfiles.filaments.length) {
      parts.push((lang === "pt" ? "Filamentos: " : "Filaments: ") + cachedActiveProfiles.filaments.length);
    }
    txt.textContent = parts.join("  ·  ");
  }

  function requestActiveProfiles() {
    try { B.postMessage({ type: "get_active_profiles" }); } catch (e) {}
  }

  document.getElementById("selPrinter").onchange = function () {
    try { localStorage.setItem("mw_ac_printer", this.value); } catch (e) {}
    renderActiveProfileBanner();
    if (this.value === "__ACTIVE_ORCA__") requestActiveProfiles();
  };
  document.getElementById("btnRefreshActive").onclick = function () {
    cachedActiveProfiles = null;
    renderActiveProfileBanner();
    requestActiveProfiles();
  };
  document.getElementById("selTarget").onchange = function () {
    try { localStorage.setItem("mw_ac_mode", this.value); } catch (e) {}
  };
  document.getElementById("selFlush").onchange = function () {
    try { localStorage.setItem("mw_ac_flush", this.value); } catch (e) {}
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
    if (gA) gA.label = (lang === "pt") ? "ACE Pro Multi-Cor (Klipper)" : "ACE Pro Multi-Color (Klipper)";
    if (g2) g2.label = (lang === "pt") ? "Série Kobra 2" : "Kobra 2 Series";
    if (gC) gC.label = (lang === "pt") ? "Anycubic Clássicas" : "Classic Anycubic";
  }

  document.getElementById("btnLang").onclick = function () {
    lang = (lang === "en") ? "pt" : "en";
    try { localStorage.setItem("mw_kx_lang", lang); } catch (e) {}
    applyLang();
  };

  function showError(msg) {
    var box = document.getElementById("errBox");
    if (!msg) { box.classList.remove("show"); box.textContent = ""; return; }
    box.textContent = msg;
    box.classList.add("show");
  }

  function setBusy(busy, label) {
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

  var pendingFastState = null;

  function renderSummaryAndDownload(s, outName, blob) {
    if (lastBlobUrl) URL.revokeObjectURL(lastBlobUrl);
    lastBlobUrl = URL.createObjectURL(blob);
    lastOutName = outName || "converted_kobra_x.3mf";
    document.getElementById("vSrc").textContent = s.source_printer || "-";
    document.getElementById("vDst").textContent = s.target_printer || "-";
    document.getElementById("vLayer").textContent = (s.layer_height || "-") + " · " + (s.infill_density || "-");
    document.getElementById("vSup").textContent = s.supports_enabled ? TEXTS[lang].supYes : TEXTS[lang].supNo;
    document.getElementById("outName").textContent = lastOutName;

    var chips = document.getElementById("filChips");
    chips.innerHTML = "";
    (s.filaments || []).forEach(function (f, idx) {
      var chip = document.createElement("span");
      chip.className = "fil-chip";
      chip.innerHTML = '<span class="fil-dot" style="background:' + f.color + ';"></span><span>#' + (idx + 1) + ' ' + f.type + '</span>';
      chips.appendChild(chip);
    });

    document.getElementById("resultCard").classList.add("show");
    triggerDownload();
  }

  function processFile(file) {
    if (!file) return;
    showError("");
    if (!file.name.toLowerCase().endsWith(".3mf")) {
      showError(lang === "pt" ? "Selecione um arquivo .3mf válido." : "Please select a valid .3mf file.");
      return;
    }
    setBusy(true, TEXTS[lang].converting);

    var reader = new FileReader();
    reader.onerror = function () {
      setBusy(false);
      showError(lang === "pt" ? "Erro ao ler o arquivo selecionado." : "Failed to read selected file.");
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
            if (entries[i].name === "Metadata/project_settings.config") projEntry = entries[i];
            else if (entries[i].name === "Metadata/model_settings.config") msEntry = entries[i];
            else if (entries[i].name === "3D/3dmodel.model") modelEntry = entries[i];
          }
          if (!projEntry) {
            throw new Error("Metadata/project_settings.config not found. This .3mf may contain only raw 3D geometry without slicer settings.");
          }
          var projText = await unzipEntryText(projEntry);
          var isLargeModel = !!(modelEntry && modelEntry.uncompSize >= 5 * 1024 * 1024);
          var modelText = (modelEntry && !isLargeModel) ? await unzipEntryText(modelEntry) : "";
          if (isLargeModel && typeof CompressionStream === "undefined") {
            isLargeModel = false;
            modelEntry = null;
          }
          var extraReps = {};
          if (msEntry && msEntry.uncompSize < 10 * 1024 * 1024) {
            var msXml = await unzipEntryText(msEntry);
            if (msXml.indexOf("ensure_vertical_shell_thickness") >= 0) {
              var patchedMs = msXml.replace(/(<metadata\\s+key="ensure_vertical_shell_thickness"\\s+value=")enabled(")/g, "$1ensure_all$2");
              if (patchedMs !== msXml) extraReps["Metadata/model_settings.config"] = patchedMs;
            }
          }
          pendingFastState = { entries: entries, extraReps: extraReps, largeModelEntry: isLargeModel ? modelEntry : null };
          B.postMessage({
            type: "convert_metadata",
            filename: file.name,
            project_settings_text: projText,
            model_xml: modelText,
            target_printer: document.getElementById("selPrinter").value,
            use_cloud_preset: document.getElementById("selTarget").value === "cloud",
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
          use_cloud_preset: document.getElementById("selTarget").value === "cloud",
          flush_mode: document.getElementById("selFlush").value
        });
      } catch (err) {
        pendingFastState = null;
        setBusy(false);
        showError((err && err.message) ? err.message : String(err));
      } finally {
        try { document.getElementById("fileInput").value = ""; } catch (e) {}
      }
    };
    reader.readAsArrayBuffer(file);
  }

  function triggerDownload() {
    if (!lastBlobUrl) return;
    var a = document.createElement("a");
    a.href = lastBlobUrl;
    a.download = lastOutName;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
  }

  B.onMessage(async function (msg) {
    if (typeof msg === "string") {
      try { msg = JSON.parse(msg); } catch (e) { return; }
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
      showError(msg.error || "Conversion failed.");
      return;
    }

    try {
      if (msg.type === "convert_metadata_result" && pendingFastState) {
        var st = pendingFastState;
        pendingFastState = null;
        var reps = Object.assign({}, st.extraReps || {});
        reps["Metadata/project_settings.config"] = msg.project_settings_text;
        reps["Metadata/slice_info.config"] = msg.slice_info_xml;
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
      showError((err && err.message) ? err.message : String(err));
    }
  });

  var dz = document.getElementById("dropZone");
  var fi = document.getElementById("fileInput");
  document.getElementById("btnPick").onclick = function (e) { e.stopPropagation(); fi.click(); };
  dz.onclick = function () { fi.click(); };
  fi.onchange = function () { if (fi.files && fi.files[0]) processFile(fi.files[0]); };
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
    if (dropped) processFile(dropped);
  };
  document.getElementById("btnDownload").onclick = triggerDownload;

  restoreSelections();
  applyLang();
  renderActiveProfileBanner();
  requestActiveProfiles();
})();
</script>
</body>
</html>
""".replace("__PLUGIN_VERSION__", PLUGIN_VERSION).replace("__PRINTER_OPTIONS__", _printer_options_html())


class MakerWorldKobraXPage(orca.pages.PagesPluginCapabilityBase):
    def get_name(self):
        return "MakerWorld → Anycubic"

    def get_ui(self):
        return PAGE_HTML

    def on_message(self, data):
        if isinstance(data, str):
            try:
                data = json.loads(data)
            except Exception:
                return
        if not isinstance(data, dict):
            return
        msg_type = data.get("type")
        if msg_type == "get_active_profiles":
            self.post_message({
                "type": "active_profiles",
                "data": _read_active_orca_profiles(),
            })
            return
        if msg_type == "convert_metadata":
            try:
                proj_text = data.get("project_settings_text") or ""
                model_text = data.get("model_xml") or ""
                if not proj_text:
                    raise ValueError("Missing Metadata/project_settings.config payload.")
                mini_in = io.BytesIO()
                with zipfile.ZipFile(mini_in, "w", compression=zipfile.ZIP_STORED) as zw:
                    zw.writestr("Metadata/project_settings.config", proj_text.encode("utf-8"))
                    if model_text:
                        zw.writestr("3D/3dmodel.model", model_text.encode("utf-8"))
                out_bytes, summary = convert_3mf_bytes(
                    mini_in.getvalue(),
                    filename=data.get("filename") or "project.3mf",
                    use_cloud_preset=bool(data.get("use_cloud_preset")),
                    flush_mode=str(data.get("flush_mode") or "keep"),
                    target_printer=str(data.get("target_printer") or ORCA_MACHINE_SYSTEM),
                )
                with zipfile.ZipFile(io.BytesIO(out_bytes), "r") as zr:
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
