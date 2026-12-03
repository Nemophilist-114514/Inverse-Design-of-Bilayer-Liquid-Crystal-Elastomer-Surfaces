# -*- coding: utf-8 -*-
import os
from abaqus import *
from abaqusConstants import *
import job
import shutil

input_folder = r"E:\ABAQUS\temp\1217\heart_inp"
output_folder = r"E:\ABAQUS\temp\1217\heart_odb"
cpu_cores_per_job = 16                  # CPU cores per job
use_gpu = True                         # Enable GPU acceleration

# Get desktop path for failed jobs log
desktop = os.path.join(os.path.expanduser("~"), "Desktop")
failed_log = os.path.join(desktop, "failed_jobs.txt")

# Create output directory if not exists
if not os.path.exists(output_folder):
    os.makedirs(output_folder)

# Get all INP files and sort by name
inp_files = sorted([f for f in os.listdir(input_folder) if f.endswith('.inp')])
total_jobs = len(inp_files)
completed = 0
failed = 0

# Initialize failed jobs list
failed_jobs = []

print("Starting batch processing of {} INP files...".format(total_jobs))

for inp_file in inp_files:
    base_name = os.path.splitext(inp_file)[0]
    job_name = "{}_job".format(base_name)
    inp_path = os.path.join(input_folder, inp_file)
    odb_path = os.path.join(output_folder, "{}.odb".format(job_name))
    
    # Skip already completed jobs
    if os.path.exists(odb_path):
        completed += 1
        print("Skipping existing job: {} [{}/{}]".format(job_name, completed, total_jobs))
        continue
    
    try:
        # Check if input file is readable
        if not os.access(inp_path, os.R_OK):
            raise IOError("Cannot read input file: {}".format(inp_path))
        
        # Create job
        mdb.JobFromInputFile(
            name=job_name,
            inputFileName=inp_path,
            type=ANALYSIS,
            multiprocessingMode=THREADS,
            numCpus=cpu_cores_per_job,
            numDomains=cpu_cores_per_job,
            numGPUs=1 if use_gpu else 0,
            memory=90,
            memoryUnits=PERCENTAGE,
            explicitPrecision=SINGLE,
            nodalOutputPrecision=SINGLE
        )
        
        current_job = mdb.jobs[job_name]
        print("Starting job: {}".format(job_name))
        
        # Submit and wait for completion
        current_job.submit()
        current_job.waitForCompletion()
        
        if current_job.status == COMPLETED:
            # Move result files
            for ext in ['.odb', '.dat', '.msg', '.sta']:
                src_file = job_name + ext
                if os.path.exists(src_file):
                    dst_file = os.path.join(output_folder, src_file)
                    if os.path.exists(dst_file):
                        os.remove(dst_file)
                    os.rename(src_file, dst_file)
            
            completed += 1
            print("Job completed: {} [{}/{}]".format(job_name, completed, total_jobs))
        else:
            raise Exception("Job terminated with status: {}".format(current_job.status))
    
    except Exception as e:
        failed += 1
        failed_jobs.append(inp_file)  # Add to failed jobs list
        print("Job failed: {} - {}".format(job_name, str(e)))
        
        # Clean up failed job result files
        for ext in ['.odb', '.dat', '.msg', '.sta']:
            result_file = os.path.join(output_folder, job_name + ext)
            if os.path.exists(result_file):
                try:
                    os.remove(result_file)
                    print("Removed failed job file: {}".format(result_file))
                except Exception as del_err:
                    print("Error removing file {}: {}".format(result_file, str(del_err)))
    
    finally:
        # Clean up resources
        if job_name in mdb.jobs:
            try:
                del mdb.jobs[job_name]
            except:
                pass
        
        # Clean temporary files
        for ext in ['.lck', '.sim', '.prt', '.res', '.abq']:
            temp_file = job_name + ext
            if os.path.exists(temp_file):
                try:
                    os.remove(temp_file)
                except:
                    pass

# Print summary
success_rate = (completed / float(total_jobs)) * 100 if total_jobs > 0 else 0
print("\nBatch processing completed!")
print("Successful: {}".format(completed))
print("Failed: {}".format(failed))
print("Total: {}".format(total_jobs))
print("Success rate: {:.2f}%".format(success_rate))

# Write failed jobs to desktop log file
if failed_jobs:
    with open(failed_log, 'w') as f:
        f.write("Failed/Interrupted Jobs List:\n")
        f.write("="*30 + "\n")
        f.write("\n".join(failed_jobs))
    print("\nFailed jobs recorded to: {}".format(failed_log))
else:
    print("\nAll jobs completed successfully!")

# Also write failed jobs to output folder (original behavior)
output_failed_log = os.path.join(output_folder, "failed_jobs.txt")
with open(output_failed_log, 'w') as f:
    for inp_file in inp_files:
        base_name = os.path.splitext(inp_file)[0]
        job_name = "{}_job".format(base_name)
        odb_path = os.path.join(output_folder, "{}.odb".format(job_name))
        if not os.path.exists(odb_path):
            f.write("{}\n".format(inp_file))