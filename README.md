# Surface Inverse Design: Finite Element Model, G-code, and Data Generation/Training Code

[中文版](README_zh.md) | English

This project releases a pipeline for **inverse design data generation and displacement-field pattern recognition** of thermally driven LCE (liquid crystal elastomer) surfaces, including:

- A complete Abaqus finite element model (ODB and solver logs);
- The `Dquan.inp` INP template and the `reference.csv` 64×64 reference grid;
- A Cura G-code for the 8 mm unit specimen;
- All scripts covering random design sampling, INP generation, batch simulation, ODB displacement-field extraction, 64×64 gridding, label encoding, data augmentation, CNN training, and inverse validation.

> The repository contains one complete case, the `Dquan.inp` template, the `reference.csv` reference grid, and all scripts. It does not include the large-scale generated dataset used in the paper or project; reproduce it using the workflow in Section 6, or release data separately as needed.

The core idea: discretize the surface into 25 units in a 5×5 array, where each unit contains 8 direction/material partitions. Finite element thermo-mechanical simulation yields the structure's displacement field under stimulation. A network is then trained to infer the design Pattern at each position from the displacement field. Finally, the Pattern is used to rebuild the INP and run simulation/fabrication again, forming an inverse workflow of "displacement field → design parameters → surface", with comparison against the target surface via point-cloud registration.

> Keywords: surface inverse design, 4D printing, finite element analysis, Abaqus, G-code, displacement field, pattern recognition, deep learning

---

## 1. Workflow

```mermaid
flowchart LR
    A["Design parameters<br/>25 × 8 (Direction, Material)"] --> B["Random sampling and INP generation"]
    B --> C["Abaqus thermo-mechanical simulation"]
    C --> D["ODB displacement field"]
    D --> E["64 × 64 gridding<br/>4096 × 3 displacements"]
    A --> F["Pattern labels<br/>25 × 16 classes"]
    E --> G["CNN training / evaluation"]
    F --> G
    G --> H["Predicted Pattern"]
    H --> I["Pattern → Material → INP"]
    I --> C
    GCODE["G-code / 3D printing"] --> K["Specimen / point-cloud measurement"]
    C --> L["RANSAC + ICP evaluation"]
    K --> L
```

### 1.1 Design Variables

- The surface is discretized into **25 units** (numbered X = 0…24 in the data), corresponding to the 25 `LCE8MM*-1` instances in the model.
- Each X position has **8 Y partitions** (Y = 1…8); each partition specifies a local material direction `Direction` and a material `Material`.
- The design table for each sample has **25 × 8 = 200 rows**:

```csv
Y,X,Direction,Material
1,0,"3, 0.",1
2,0,"3, 90.",1
...
8,24,"3, 90.",2
```

- Direction values are `"3, 0."` or `"3, 90."`; material values are `Material-1` or `Material-2` (abbreviated as 1/2 in the CSV).

### 1.2 Pattern Label Encoding

For each X position, Y = 1…4 is denoted as group T and Y = 5…8 as group L; each group is classified into one of four types A/B/C/D according to direction and material:

| Type | Direction sequence (4 partitions in the group) | Material |
|---|---|---|
| A | `0°, 0°, 0°, 0°` | 1 |
| B | `90°, 90°, 90°, 90°` | 1 |
| C | `0°, 90°, 0°, 90°` | 1 |
| D | Any | Any partition is 2 |

These are then combined into a Pattern from 0–15:

```text
Pattern = 4 × index(T) + index(L)
index(A)=0, index(B)=1, index(C)=2, index(D)=3
```

| T \ L | A (0) | B (1) | C (2) | D (3) |
|---|---|---|---|---|
| **A (0)** | 0 | 1 | 2 | 3 |
| **B (1)** | 4 | 5 | 6 | 7 |
| **C (2)** | 8 | 9 | 10 | 11 |
| **D (3)** | 12 | 13 | 14 | 15 |

The label file for each sample has 25 rows:

```csv
X,Pattern
0,5
1,12
...
24,0
```

---

## 2. Repository Structure

```text
.
├── README.md
├── README_zh.md                          # Chinese version
├── Dquan.inp                             # 25 × 8 unit INP template (GB2312, ~16 MB)
├── reference.csv                         # 64 × 64 reference grid (4096 data rows + header)
├── code/
│   ├── gengrate_inp_1029.py              # Random design sampling + batch INP generation (note the filename spelling "gengrate")
│   ├── job_submit.py                     # Batch job submission via Abaqus/CAE
│   ├── batch_extract_odb.py              # Extract node coordinates and displacements from ODB (Abaqus Python 2.7)
│   ├── batch_extract_inp0921.py          # Extract Y/X/Direction/Material design table from INP
│   ├── pattern_compute0921.py            # Design table → 25 Pattern labels (0–15)
│   ├── refine_output_diff_downsample0921.py  # Point cloud → 64×64 grid averaging (no hole filling)
│   ├── movement_pattern_processV3.py     # Label generation + 64×64 displacement field + nearest-neighbor filling + file pairing
│   ├── enhanced_rename_csv0921.py        # Pair/clean CSVs by numeric ID in filenames
│   ├── material_augmentation.py          # 8 symmetry augmentations for the design table
│   ├── movement_augmentation.py          # 8 symmetry augmentations for the displacement field
│   ├── node_pattern_classifierV5.py      # PyTorch CNN training, evaluation, and visualization
│   ├── reverse_pattern_to_inp.py         # Pattern → Material → INP inverse reconstruction
│   └── batch_eval_dist_icp_o3d.py        # Open3D RANSAC + ICP surface error evaluation
├── FE model/
│   ├── D7quan_3000_job.odb               # Abaqus 2020 ODB (~314 MB)
│   ├── D7quan_3000_job.dat               # Solver data file
│   ├── D7quan_3000_job.msg               # Solver messages/warnings/analysis summary
│   └── D7quan_3000_job.sta               # Increment status
└── gcode/
    └── 8-0.4-0.35-0.gcode                # Single-layer print path for the 8 mm unit specimen
```

---

## 3. Finite Element Model Description

`FE model/D7quan_3000_job.odb` is a complete case that can be opened directly in Abaqus/CAE or Abaqus Viewer:

| Item | Parameter |
|---|---|
| Solver | Abaqus/Standard 2020 |
| Elements/nodes | 70,400 elements, 92,925 nodes |
| Model DOFs | 278,775 |
| Structure | 25 instances `LCE8MM1-1` … `LCE8MM25-1` (5×5 array) |
| Connections | 40 `SURFACETOSURFACE` Tie constraints |
| Materials | `Material-1`: E = 1.8 (model units), ν = 0.49, orthotropic thermal expansion α = (−0.001, 0.00054, 0.00054) /°C; `Material-2`: E = 1.8 (model units), ν = 0.49, isotropic thermal expansion α = −1e−5 /°C |
| Local orientations | Each instance contains 8 rectangular coordinate systems, `ORI-1` … `ORI-8` |
| Temperature | Initial temperature 0 °C, 100 °C applied in `Step-1` |
| Boundary conditions | 5 boundary condition sets (`_PickedSet265/266/400/401/402`), constraining rigid-body motion |
| Analysis step | `Step-1`, `nlgeom=YES`, `*Static 0.01, 1., 1e-07, 0.1`, `inc=1000` |
| Loads | Temperature field + thermal expansion (`*TEMPERATURE` / `*EXPANSION`) |
| Results | 42 increments, 1 cutback, 258 iterations, analysis successful; log wall-clock time about 343 s |

To open:

```bash
abaqus viewer odb="FE model/D7quan_3000_job.odb"
```

Or select the ODB in Abaqus/CAE via **File → Open**.

### 3.1 Displacement Field in the ODB

`batch_extract_odb.py` reads the last frame of `Step-1`, extracts the `U` field, and outputs for each node:

- Initial coordinates: `X_Initial`, `Y_Initial`, `Z_Initial`
- Total displacements: `X_Disp_Total`, `Y_Disp_Total`, `Z_Disp_Total`
- Final coordinates: `X_Final`, `Y_Final`, `Z_Final`
- Analysis frame time: `Time_Final`

The output CSV also includes `InstanceName` and `NodeLabel`, making it easy to verify nodes by instance.

### 3.2 Template and Reference Grid

The repository root already contains two key files:

1. **`Dquan.inp`** (~16 MB, GB2312 encoding): a 25 × 8 unit template generated by Abaqus/CAE 2020, containing 200 `*Solid Section` definitions, 25 `LCE8mm*` parts/instances, `Ori-1` … `Ori-8` orientation definitions for each unit, two materials, a temperature field, and `Step-1`. Both `gengrate_inp_1029.py` and `reverse_pattern_to_inp.py` generate or restore INPs based on this template, with naming that matches the script regular expressions:
   ```text
   Ori-<Y>-DiscOrient-<X> ... *Solid Section, elset=_I<k>, orientation=Ori-<Y>, material=Material-<M>
   ```
   Here `<Y>` is the direction/partition number (1–8), `<X>` is the unit number (0–24), and `<k>` is the section/element-set number (1–8). For example, one entry in the template is: `Ori-5-DiscOrient ... *Solid Section, elset=_I1, orientation=Ori-5, material=Material-1`.
2. **`reference.csv`** (~197 KB, 4096 data rows + header): three columns `X_Initial`, `Y_Initial`, `Z_Initial`, defining the fixed order of the 64 × 64 grid points. The training script requires the 4096 rows of every displacement CSV to be in exactly the same order.

If you only want to inspect the simulation results, use the ODB directly. To generate data from scratch or reproduce training, simply use `Dquan.inp` and `reference.csv` from the repository root and adjust the script paths as described in Section 6.

---

## 4. G-code Description

`gcode/8-0.4-0.35-0.gcode` is a Cura-generated single-layer print path for an 8 mm square specimen, which can serve as a reference for unit fabrication and print-direction definition:

| Item | Parameter |
|---|---|
| Slicer | Cura_SteamEngine 5.6.0 |
| G-code flavor | UltiGCode |
| Target printer | Ultimaker 2 Extended+ |
| Nozzle diameter | 0.4 mm |
| Infill line width | 0.35 mm |
| Layer height | 0.15 mm |
| Layer count | 1 |
| Infill | 100% |
| Infill angle | 0° |
| Path extent | X ≈ 0.15–7.85 mm, Y ≈ −8.005–−0.095 mm |

G-code is plain text and can be viewed with tools such as Cura, PrusaSlicer, or G-code Viewer. The current Python data scripts do not parse G-code directly; it mainly documents the specimen's print path, direction, and fabrication parameters.

---

## 5. Environment Dependencies

### 5.1 Abaqus Side

- Abaqus 2020 (the ODB was generated by this version; other versions may have compatibility differences when opening it)
- Abaqus built-in Python 2.7, used for:
  - `batch_extract_odb.py` (`odbAccess`)
  - `job_submit.py` (`abaqus` / `mdb` / `job` modules)

To check the Abaqus Python version:

```bash
abaqus python -c "import sys; print(sys.version)"
```

### 5.2 Python 3 Side

```bash
pip install numpy pandas scipy scikit-learn matplotlib seaborn tqdm
pip install torch torchvision        # choose the install command matching your CUDA version
pip install open3d                   # only required by the inverse evaluation script
```

The training script defaults to preferring `cuda:3` (falling back to `cpu` when CUDA is unavailable); on a single-GPU machine change it to `cuda:0`, and in a CPU-only environment you also need to handle `torch.cuda.synchronize()` in `evaluate_model`.

---

## 6. Quick Start

> All input/output paths in the scripts are the author's local paths (Windows drive letters or `/storage/...`). Before running, modify the path constants at the top of the scripts or the configuration in `__main__`.

### 6.1 Generate Random Design INPs

Edit `code/gengrate_inp_1029.py`:

```python
TEMPLATE_PATH = r"./Dquan.inp"        # bundled template; change to the actual path if moved
OUTPUT_DIR    = r".../inp_output"     # change to the output directory (must exist beforehand)
TOTAL_FILES   = 500                   # number of samples to generate
NAME_COUNT    = 69500                 # starting index
```

> `Dquan.inp` is GB2312-encoded; if you run the script from another working directory, change `TEMPLATE_PATH` to an absolute path.

Run:

```bash
python code/gengrate_inp_1029.py
```

Output files are named `Dquan_<index>.inp`.

> Sampling strategy: in `generate_config_set()`, 0° has weight 2 and 90° has weight 1; material 1 has weight 3 and material 2 has weight 1, with some direction-combination constraints. To cover the 16 Pattern classes more uniformly, modify this function.

### 6.2 Batch Submit to Abaqus

Edit `code/job_submit.py`:

```python
input_folder      = r".../inp_output"
output_folder     = r".../odb_output"
cpu_cores_per_job = 16
use_gpu           = True
```

Run (either option):

```bash
abaqus cae noGUI=code/job_submit.py
# or open Abaqus/CAE: File → Run Script
```

The script skips jobs whose ODB already exists and writes failed jobs to `failed_jobs.txt`.

### 6.3 Extract Displacement Fields from ODB

Edit `input_directory` and `output_directory` at the bottom of `code/batch_extract_odb.py`, then run:

```bash
abaqus python code/batch_extract_odb.py
```

By default, output goes to `csv_output/` next to the ODB, with one `*_node_coordinates.csv` per ODB.

### 6.4 Extract Design Tables from INP

Edit `INPUT_DIR` and `OUTPUT_DIR` at the bottom of `code/batch_extract_inp0921.py`:

```bash
python code/batch_extract_inp0921.py
```

Each INP produces a 200-row CSV: `Y, X, Direction, Material`.

### 6.5 Generate Pattern Labels and 64×64 Displacement Fields, Then Pair Them

It is recommended to use the integrated workflow in `movement_pattern_processV3.py`. Edit the bottom of the script:

```python
material_csv = r".../design_csv"        # directory of Y/X/Direction/Material produced in 6.4
raw_movement = r".../odb_csv_output"    # directory of raw node displacement CSVs produced in 6.3
output_pattern = r".../dataset/pattern"
output_movement = r".../dataset/coordinate"
```

Run:

```bash
python code/movement_pattern_processV3.py
```

The script performs the following in sequence:

1. `batch_process_pattern`: design table → `X, Pattern`;
2. `extract_columns`: point cloud → 64×64 grid averaging, empty cells filled by nearest neighbor, output 4096 rows × 3 columns of displacement;
3. `rename_csv_files`: pair Pattern and displacement files by the numeric ID in the filename; Pattern files without a matching displacement file are deleted.

If you do not need to fill empty cells, you can also use `refine_output_diff_downsample0921.py` and then pair files separately with `enhanced_rename_csv0921.py`.

### 6.6 Data Augmentation (Optional)

Apply 8 symmetry augmentations to the design table and displacement field respectively:

```bash
# modify input_dir / output_base_dir in both scripts
python code/material_augmentation.py
python code/movement_augmentation.py
```

Meaning of the augmentation prefixes:

| Prefix | Transformation |
|---|---|
| `1000_` | X mirror |
| `0100_` | Y mirror |
| `0010_` | Z mirror |
| `1100_` | XY mirror |
| `1010_` | XZ mirror |
| `0110_` | YZ mirror |
| `1110_` | XYZ mirror |
| `1102_` | X–Y swap/mirror |

After augmentation, point the inputs of `movement_pattern_processV3.py` to the augmented directories, and regenerate/pair the Pattern labels and 64×64 displacement fields.

### 6.7 Training and Evaluation

Prepare the data directories as follows:

```text
dataset/
├── train/
│   ├── coordinate/      # 4096 rows × 3 columns displacement CSV
│   └── pattern/         # 25 rows × (X, Pattern) CSV
├── val/
│   ├── coordinate/
│   └── pattern/
└── test/
    ├── coordinate/
    └── pattern/

reference.csv            # repository root; point to this file during training
```

Edit the paths in `main()` of `code/node_pattern_classifierV5.py`:

```python
input_dir       = r".../train/coordinate"
output_dir      = r".../train/pattern"
val_input_dir   = r".../val/coordinate"
val_output_dir  = r".../val/pattern"
test_input_dir  = r".../test/coordinate"
test_output_dir = r".../test/pattern"
# and the r"./reference.csv" path in NodePatternDataset(...)
```

> During data loading, the deformed coordinates are first obtained from `reference.csv + displacement`, then the centroid is subtracted, followed by subtraction of the reference coordinates, to eliminate overall rigid-body translation; thus the network input is a centered displacement field.

Run:

```bash
python code/node_pattern_classifierV5.py
```

Default training configuration:

| Parameter | Value |
|---|---|
| Input | 3 × 64 × 64 displacement field |
| Output | 25 × 16 (16 classes per X position) |
| Backbone | ResNet-style, BasicBlock `[2, 2, 2, 2]` |
| hidden_dim | 2048 |
| batch_size | 64 |
| learning_rate | 1e-4 |
| weight_decay | 1e-4 |
| epochs | 200 |
| Optimizer | Adam + CosineAnnealingLR |
| Early stopping | Validation loss does not decrease for 20 consecutive epochs |
| Random seed | 42 |

Training outputs are saved in automatically created incrementing directories (`test/0`, `test/1`…, with the root path configured in the script), mainly including:

- `best_model.pth`: model with the highest validation accuracy;
- `training_curves.png`: loss/accuracy curves;
- `confusion_matrix.png`: test-set confusion matrix;
- `test_report.txt`: paths, hyperparameters, accuracy, classification report, and confusion matrix;
- If `save_csv=True` is passed to `evaluate_model`, `predictions/*.csv` are also generated (25 predicted Patterns per test sample).

The test phase also outputs overall accuracy, classification report, and confusion matrix, and annotates p50/p95/p99 on the inference-time distribution/CDF plot. `run_visual_analysis()` additionally outputs convolution kernels, layer feature maps, and Grad-CAM visualizations; these are not required steps in the main training workflow.

---

## 7. Inverse Reconstruction and Error Evaluation

### 7.1 Pattern → Material → INP

Edit the bottom of `code/reverse_pattern_to_inp.py`:

```python
pattern_dir      = r".../predictions"     # or the pattern directory of the test set
material_save_dir = r".../restored_material"
inp_save_dir      = r".../restored_inp"
template_path     = r"./Dquan.inp"      # bundled template
```

Run:

```bash
python code/reverse_pattern_to_inp.py
```

The script will:

1. Decode each `X, Pattern` into T/L types;
2. Generate 200 rows of `Y, X, Direction, Material`;
3. Replace the orientation and material in `*Solid Section` according to the template, and output `*_restored.inp`.

These INPs can then be resubmitted with `job_submit.py` to obtain ODBs of the reconstructed surfaces.

### 7.2 Point-Cloud Registration and Error Metrics

`batch_eval_dist_icp_o3d.py` performs RANSAC + ICP registration between the reconstruction and the target point cloud, and computes:

| Metric | Meaning |
|---|---|
| `Dist_S2T` | Mean distance from source point cloud to target point cloud |
| `Dist_T2S` | Mean distance from target point cloud to source point cloud |
| `Chamfer` | Bidirectional mean distance `(Dist_S2T + Dist_T2S) / 2` |
| `Mhd` | Mean absolute difference of `Z_Final` on the 64×64 grid |
| `Fitness` | ICP overlap ratio |
| `RMSE` | Root mean square error of registration inliers |
| `Score` | Composite score, see formula below |

```text
Score = 1 - (0.4 × RMSE / 40 + 0.2 × Chamfer / 40 + 0.4 × Mhd / 40)
```

Here `40` is an empirical normalization scale in the code, and the weights `0.4 / 0.2 / 0.4` can be adjusted for the task.

Edit the bottom of the script before running:

```python
DIR_SOURCE = r".../restored_odb_csv"
DIR_TARGET = r".../target_odb_csv"
OUT_FILE   = "ransac_icp_result_0410.csv"
COLS       = ['X_Final', 'Y_Final', 'Z_Final']
VOXEL_SIZE = 0.7
```

```bash
python code/batch_eval_dist_icp_o3d.py
```

---

## 8. Reproduction and Usage Notes

1. **Paths are hard-coded**: all scripts contain the author's local paths. It is recommended to globally search for `r"` and `/storage/` and replace each with your own directories.
2. **Abaqus scripts use Python 2.7 syntax**: `batch_extract_odb.py` contains `print "..."` and `except Exception, e`, so it must be run with `abaqus python`, not directly with Python 3.
3. **INP uses GB2312 encoding**: `gengrate_inp_1029.py` and `reverse_pattern_to_inp.py` read and write the template in `gb2312` by default; the bundled `Dquan.inp` is GB2312. If you replace it with a UTF-8 template, update the encoding accordingly.
4. **Filename IDs must match**: `NodePatternDataset` sorts the filenames in `coordinate/` and `pattern/` separately and takes them by position; inconsistent filename sets or ordering will misalign labels. Use `enhanced_rename_csv0921.py` or `movement_pattern_processV3.py` to unify filenames to the same numeric strings, ensuring a one-to-one correspondence between `coordinate/` and `pattern/`.
5. **Reference grid order must match**: the order of the 4096 points in `reference.csv` must exactly match the order of the 4096 rows in the displacement CSV; the training script maps them directly by row number. The bundled file corresponds to a 64 × 64 grid; if regenerating, keep the same point order.
6. **Randomness**: the training script fixes `torch.manual_seed(42)` and `np.random.seed(42)`; however, `gengrate_inp_1029.py` uses the current time as the random seed. For strict reproduction of data generation, change line 7 to a fixed seed (e.g., `random.seed(42)`).
7. **GPU device index**: the training script defaults to `cuda:3`; on a single-GPU machine change it to `cuda:0`, and without a GPU change it to `cpu`. `evaluate_model` contains `torch.cuda.synchronize()`, which also needs adjustment in a CPU-only environment.
8. **ODB file is large**: `D7quan_3000_job.odb` is about 314 MB; Git LFS is recommended for management. If you only care about the scripts, you can download it as needed.
9. **Template and reference grid paths**: `Dquan.inp` and `reference.csv` are already in the repository root; if you move them, update `TEMPLATE_PATH`, the reference grid path in `NodePatternDataset`, and `template_path` in `reverse_pattern_to_inp.py`.
10. **Simulation version differences**: different Abaqus versions, solver settings, or hardware may cause slight differences in ODB results and increment counts compared with the logs.
11. **Model structure in visualization scripts**: entry points such as `run_visual_analysis()` and `eval_trained_model()` build `NodePatternClassifier` by default; if you trained with the ResNet version, update the model construction code accordingly before loading weights.
12. **Check for `Unknown` labels**: if a direction combination does not satisfy A/B/C and all materials are 1, `pattern_compute0921.py` outputs `Unknown`; remove or regenerate these before training, otherwise `LongTensor` conversion will fail.

---

## 9. Acknowledgements

- Abaqus/Standard for finite element solving;
- Ultimaker Cura for G-code generation;
- PyTorch, scikit-learn, and Open3D for model training, metric evaluation, and point-cloud registration, respectively.
