;FLAVOR:UltiGCode
;TIME:8
;MATERIAL:8
;MATERIAL2:0
;NOZZLE_DIAMETER:0.4
;MINX:0.15
;MINY:-8.005
;MINZ:0.15
;MAXX:7.85
;MAXY:-0.095
;MAXZ:0.15
;TARGET_MACHINE.NAME:Ultimaker 2 Extended+
;Generated with Cura_SteamEngine 5.6.0
M82 ;absolute extrusion mode
G0 F3000 Y50 ;avoid prime blob
G92 E0
G92 E0
G10
;LAYER_COUNT:1
;LAYER:0
M106 S200.4
;MESH:8mmqian.STL
G0 F7200 X0.15 Y-0.095 Z0.15
;TYPE:FILL
G11
G1 F1800 X0.15 Y-7.905 E0.38952
G0 F7200 X0.5 Y-7.905
G1 F1800 X0.5 Y-0.095 E0.77905
G0 F7200 X0.85 Y-0.095
G1 F1800 X0.85 Y-7.905 E1.16857
G0 F7200 X1.2 Y-7.905
G1 F1800 X1.2 Y-0.095 E1.55809
G0 F7200 X1.55 Y-0.095
G1 F1800 X1.55 Y-7.905 E1.94762
G0 F7200 X1.9 Y-7.905
G1 F1800 X1.9 Y-0.095 E2.33714
G0 F7200 X2.25 Y-0.095
G1 F1800 X2.25 Y-7.905 E2.72667
G0 F7200 X2.6 Y-7.905
G1 F1800 X2.6 Y-0.095 E3.11619
G0 F7200 X2.95 Y-0.095
G1 F1800 X2.95 Y-7.905 E3.50571
G0 F7200 X3.3 Y-7.905
G1 F1800 X3.3 Y-0.095 E3.89524
G0 F7200 X3.65 Y-0.095
G1 F1800 X3.65 Y-7.905 E4.28476
G0 F7200 X4 Y-7.905
G1 F1800 X4 Y-0.095 E4.67428
G0 F7200 X4.35 Y-0.095
G1 F1800 X4.35 Y-7.905 E5.06381
G0 F7200 X4.7 Y-7.905
G1 F1800 X4.7 Y-0.095 E5.45333
G0 F7200 X5.05 Y-0.095
G1 F1800 X5.05 Y-7.905 E5.84286
G0 F7200 X5.4 Y-7.905
G1 F1800 X5.4 Y-0.095 E6.23238
G0 F7200 X5.75 Y-0.095
G1 F1800 X5.75 Y-7.905 E6.6219
G0 F7200 X6.1 Y-7.905
G1 F1800 X6.1 Y-0.095 E7.01143
G0 F7200 X6.45 Y-0.095
G1 F1800 X6.45 Y-7.905 E7.40095
G0 F7200 X6.8 Y-7.905
G1 F1800 X6.8 Y-0.095 E7.79048
G0 F7200 X7.15 Y-0.095
G1 F1800 X7.15 Y-7.905 E8.18
G0 F7200 X7.5 Y-7.905
G1 F1800 X7.5 Y-0.095 E8.56952
G0 F7200 X7.85 Y-0.095
G1 F1800 X7.85 Y-7.905 E8.95905
G1 X7.85 Y-8.005
G0 F7200 X6.705 Y-6.823
;TIME_ELAPSED:8.406931
G10
M107
;Version _2.6 of the firmware can abort the print too early if the file ends
;too soon. However if the file hasn't ended yet because there are comments at
;the end of the file, it won't abort yet. Therefore we have to put at least 512
;bytes at the end of the g-code so that the file is not yet finished by the
;time that the motion planner gets flushed. With firmware version _3.3 this
;should be fixed, so this comment wouldn't be necessary any more. Now we have
;to pad this text to make precisely 512 bytes.
M82 ;absolute extrusion mode
;End of Gcode
;SETTING_3 {"global_quality": "[general]\\nversion = 4\\nname = Fine #2\\ndefini
;SETTING_3 tion = ultimaker2_extended_plus\\n\\n[metadata]\\ntype = quality_chan
;SETTING_3 ges\\nquality_type = normal\\nsetting_version = 22\\n\\n[values]\\nad
;SETTING_3 hesion_type = none\\nlayer_height = 0.15\\nlayer_height_0 = 0.15\\n\\
;SETTING_3 n", "extruder_quality": ["[general]\\nversion = 4\\nname = Fine #2\\n
;SETTING_3 definition = ultimaker2_extended_plus\\n\\n[metadata]\\ntype = qualit
;SETTING_3 y_changes\\nquality_type = normal\\nsetting_version = 22\\nposition =
;SETTING_3  0\\n\\n[values]\\ninfill_angles = [0]\\ninfill_before_walls = False\
;SETTING_3 \ninfill_line_width = 0.35\\ninfill_sparse_density = 100\\ninfill_spa
;SETTING_3 rse_thickness = 0.15\\ninitial_layer_line_width_factor = 100\\nmeshfi
;SETTING_3 x_union_all_remove_holes = True\\nroofing_layer_count = 0\\nskin_line
;SETTING_3 _width = 0.3\\ntop_bottom_thickness = 0\\nwall_0_wipe_dist = 0\\nwall
;SETTING_3 _thickness = 0.0\\n\\n"]}
