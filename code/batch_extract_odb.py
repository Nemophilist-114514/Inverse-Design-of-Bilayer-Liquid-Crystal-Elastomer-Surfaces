# -*- coding: utf-8 -*-
from odbAccess import *
import os
import csv


def process_odb_file(odb_path, output_dir=None):
    """Process a single ODB file and export node coordinate data to CSV"""
    try:
        # Check if ODB file exists
        if not os.path.exists(odb_path):
            raise FileNotFoundError("ODB file not found: %s" % odb_path)

        # Get filename for output
        odb_filename = os.path.basename(odb_path)
        odb_name = os.path.splitext(odb_filename)[0]

        # Set default output directory
        if output_dir is None:
            output_dir = os.path.join(os.path.dirname(odb_path), "csv_output")

        # Create output directory if it doesn't exist
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)

        # Construct output file path
        csv_output_path = os.path.join(output_dir, "%s_node_coordinates.csv" % odb_name)

        # Open ODB file
        odb = openOdb(odb_path)

        # Get analysis step
        stepName = 'Step-1'
        if stepName not in odb.steps:
            raise ValueError("Step %s does not exist" % stepName)

        step = odb.steps[stepName]
        frameRepository = step.frames
        if not frameRepository:
            raise ValueError("Step %s has no frame data" % stepName)

        # Get last frame
        last_frame = frameRepository[-1]
        last_frame_time = last_frame.frameValue

        # Extract displacement field data for all nodes
        try:
            displacement_field = last_frame.fieldOutputs['U'].getSubset(position=NODAL)
        except:
            displacement_field = last_frame.fieldOutputs['U'].getSubset(position=ELEMENT_NODAL)

        # Create displacement dictionary
        disp_dict = {}
        for value in displacement_field.values:
            instance_name = value.instance.name if value.instance else "__ASSEMBLY__"
            disp_dict[(instance_name, value.nodeLabel)] = value.data

        # Write to CSV file
        with open(csv_output_path, 'wb') as csvfile:
            csv_writer = csv.writer(csvfile, dialect='excel')

            # Create header
            header = [
                'InstanceName', 'NodeLabel',
                'X_Initial', 'Y_Initial', 'Z_Initial',
                'X_Disp_Total', 'Y_Disp_Total', 'Z_Disp_Total',
                'X_Final', 'Y_Final', 'Z_Final',
                'Time_Final'
            ]
            csv_writer.writerow(header)

            # Iterate over all instances
            for instance_name, instance in odb.rootAssembly.instances.items():
                # Get nodes for current instance
                nodes = instance.nodes

                # Iterate over all nodes in current instance
                for node in nodes:
                    node_label = node.label
                    # Get initial coordinates
                    initial_coords = node.coordinates

                    # Get displacement from dictionary
                    key = (instance_name, node_label)
                    if key in disp_dict:
                        total_disp = disp_dict[key]
                    else:
                        key_assembly = ("__ASSEMBLY__", node_label)
                        total_disp = disp_dict.get(key_assembly, (0.0, 0.0, 0.0))

                        if key_assembly not in disp_dict:
                            print "Warning: Displacement data not found for node %s (instance: %s)" % (
                            node_label, instance_name)

                    # Calculate final coordinates
                    final_coords = (
                        initial_coords[0] + total_disp[0],
                        initial_coords[1] + total_disp[1],
                        initial_coords[2] + total_disp[2]
                    )

                    # Write CSV row
                    csv_writer.writerow([
                        instance_name,
                        node_label,
                        initial_coords[0], initial_coords[1], initial_coords[2],
                        total_disp[0], total_disp[1], total_disp[2],
                        final_coords[0], final_coords[1], final_coords[2],
                        last_frame_time
                    ])

        print "Data exported to: %s" % csv_output_path
        return csv_output_path

    except Exception, e:
        print "Error processing file %s: %s" % (odb_path, str(e))
        return None
    finally:
        # Ensure ODB file is closed
        if 'odb' in locals():
            odb.close()


def batch_process_odb_files(input_dir, output_dir=None, file_extension='.odb'):
    """Batch process ODB files in a directory"""
    # Get all ODB files
    odb_files = [
        os.path.join(input_dir, f)
        for f in os.listdir(input_dir)
        if f.lower().endswith(file_extension) and os.path.isfile(os.path.join(input_dir, f))
    ]

    if not odb_files:
        print "No %s files found in directory %s" % (file_extension, input_dir)
        return []

    print "Found %d ODB files" % len(odb_files)

    # Process each ODB file
    results = []
    for odb_file in odb_files:
        print "\nProcessing: %s" % odb_file
        result = process_odb_file(odb_file, output_dir)
        if result:
            results.append(result)

    print "\nBatch processing complete! Processed %d files, successfully exported %d CSV files" % (
    len(odb_files), len(results))
    return results


if __name__ == "__main__":
    # Set directory containing ODB files
    input_directory = r"E:\ABAQUS\temp\1215\point_cloud_matchingbest_matches_pattern_odb"

    # Set CSV output directory (optional, default is 'csv_output' folder in same directory as ODB files)
    output_directory = r"E:\ABAQUS\temp\1215\point_cloud_matchingbest_matches_pattern_odb_csv"

    # Execute batch processing
    batch_process_odb_files(input_directory, output_directory)