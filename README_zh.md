# 曲面逆向设计：有限元模型、G-code 与数据生成/训练代码

本项目公开一套面向热驱动 LCE（液晶弹性体）曲面的**逆向设计数据生成与位移场模式识别**流程，包括：

- 一个完整的 Abaqus 有限元模型（ODB 及求解日志）；
- `Dquan.inp` INP 模板与 `reference.csv` 64×64 参考网格；
- 一个用于 8 mm 单元样片的 Cura G-code；
- 从随机设计采样、INP 生成、批量仿真、ODB 位移场提取，到 64×64 网格化、标签编码、数据增强、CNN 训练与逆向验证的全部脚本。

> 仓库包含一个完整算例、`Dquan.inp` 模板、`reference.csv` 参考网格和全部脚本，不包含论文或项目中使用的大规模生成数据集；可按第 6 节流程复现，或根据实际需要另行发布数据。

核心思想是：将曲面离散为 5×5 阵列中的 25 个单元，每个单元包含 8 个方向/材料分区；通过有限元热-力仿真获得结构在刺激下的位移场，再训练网络从位移场反推每个位置的设计模式（Pattern），最终由 Pattern 重建 INP 并再次仿真/制造，形成“位移场 → 设计参数 → 曲面”的逆向流程，并通过点云配准与目标曲面比较。

> 关键词：surface inverse design, 4D printing, finite element analysis, Abaqus, G-code, displacement field, pattern recognition, deep learning

---

## 1. 工作流程

```mermaid
flowchart LR
    A["设计参数<br/>25 × 8 个 (Direction, Material)"] --> B["随机采样并生成 INP"]
    B --> C["Abaqus 热-力仿真"]
    C --> D["ODB 位移场"]
    D --> E["64 × 64 网格化<br/>4096 × 3 位移"]
    A --> F["Pattern 标签<br/>25 × 16 类"]
    E --> G["CNN 训练 / 评估"]
    F --> G
    G --> H["预测 Pattern"]
    H --> I["Pattern → Material → INP"]
    I --> C
    GCODE["G-code / 3D 打印"] --> K["样件 / 点云测量"]
    C --> L["RANSAC + ICP 评价"]
    K --> L
```

### 1.1 设计变量

- 曲面被离散为 **25 个单元**（数据中用 X = 0…24 编号），对应模型中的 25 个 `LCE8MM*-1` 实例。
- 每个 X 位置有 **8 个 Y 分区**（Y = 1…8），每个分区指定一个局部材料方向 `Direction` 和一个材料 `Material`。
- 每个样本的设计表共 **25 × 8 = 200 行**：

```csv
Y,X,Direction,Material
1,0,"3, 0.",1
2,0,"3, 90.",1
...
8,24,"3, 90.",2
```

- 方向取值为 `"3, 0."` 或 `"3, 90."`；材料取值为 `Material-1` 或 `Material-2`（CSV 中简写为 1/2）。

### 1.2 Pattern 标签编码

对每个 X 位置，将 Y = 1…4 记为 T 组，Y = 5…8 记为 L 组；每组根据方向和材料归为 A/B/C/D 四类：

| 类型 | 方向序列（该组 4 个分区） | 材料 |
|---|---|---|
| A | `0°, 0°, 0°, 0°` | 1 |
| B | `90°, 90°, 90°, 90°` | 1 |
| C | `0°, 90°, 0°, 90°` | 1 |
| D | 任意 | 任一分区为 2 |

然后组合为 0–15 的 Pattern：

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

每个样本的标签文件为 25 行：

```csv
X,Pattern
0,5
1,12
...
24,0
```

---

## 2. 仓库结构

```text
.
├── README.md
├── Dquan.inp                             # 25 × 8 单元 INP 模板（GB2312，约 16 MB）
├── reference.csv                         # 64 × 64 参考网格（4096 行数据 + 表头）
├── code/
│   ├── gengrate_inp_1029.py              # 随机设计采样 + 批量生成 INP（注意文件名拼写为 gengrate）
│   ├── job_submit.py                     # Abaqus/CAE 批量提交作业
│   ├── batch_extract_odb.py              # 从 ODB 提取节点坐标与位移（Abaqus Python 2.7）
│   ├── batch_extract_inp0921.py          # 从 INP 提取 Y/X/Direction/Material 设计表
│   ├── pattern_compute0921.py            # 设计表 → 25 个 Pattern 标签（0–15）
│   ├── refine_output_diff_downsample0921.py  # 点云 → 64×64 网格平均（不填补空洞）
│   ├── movement_pattern_processV3.py     # 标签生成 + 64×64 位移场 + 最近邻填补 + 文件配对
│   ├── enhanced_rename_csv0921.py        # 按文件名数字 ID 配对/清洗 CSV
│   ├── material_augmentation.py          # 设计表的 8 种对称增强
│   ├── movement_augmentation.py          # 位移场的 8 种对称增强
│   ├── node_pattern_classifierV5.py      # PyTorch CNN 训练、评估与可视化
│   ├── reverse_pattern_to_inp.py         # Pattern → Material → INP 逆向重建
│   └── batch_eval_dist_icp_o3d.py        # Open3D RANSAC + ICP 曲面误差评价
├── FE model/
│   ├── D7quan_3000_job.odb               # Abaqus 2020 ODB（约 314 MB）
│   ├── D7quan_3000_job.dat               # 求解数据文件
│   ├── D7quan_3000_job.msg               # 求解消息/警告/分析摘要
│   └── D7quan_3000_job.sta               # 增量步状态
└── gcode/
    └── 8-0.4-0.35-0.gcode                # 8 mm 单元样片的单层打印路径
```

---

## 3. 有限元模型说明

`FE model/D7quan_3000_job.odb` 是一个可直接在 Abaqus/CAE 或 Abaqus Viewer 中打开的完整算例：

| 项目 | 参数 |
|---|---|
| 求解器 | Abaqus/Standard 2020 |
| 单元/节点数 | 70,400 个单元，92,925 个节点 |
| 模型自由度 | 278,775 |
| 结构组成 | 25 个 `LCE8MM1-1` … `LCE8MM25-1` 实例（5×5 阵列） |
| 连接 | 40 个 `SURFACETOSURFACE` Tie 约束 |
| 材料 | `Material-1`：E = 1.8（模型单位），ν = 0.49，正交各向异性热膨胀 α = (−0.001, 0.00054, 0.00054) /°C；`Material-2`：E = 1.8（模型单位），ν = 0.49，各向同性热膨胀 α = −1e−5 /°C |
| 局部方向 | 每个实例含 `ORI-1` … `ORI-8` 共 8 个矩形坐标系 |
| 温度 | 初始温度 0 °C，`Step-1` 中施加 100 °C |
| 边界 | 5 组边界条件（`_PickedSet265/266/400/401/402`），约束刚体运动 |
| 分析步 | `Step-1`，`nlgeom=YES`，`*Static 0.01, 1., 1e-07, 0.1`，`inc=1000` |
| 载荷 | 温度场 + 热膨胀（`*TEMPERATURE` / `*EXPANSION`） |
| 求解结果 | 42 个增量步、1 次 cutback、258 次迭代，分析成功；日志记录墙钟时间约 343 s |

打开方式：

```bash
abaqus viewer odb="FE model/D7quan_3000_job.odb"
```

或在 Abaqus/CAE 中通过 **File → Open** 选择 ODB。

### 3.1 ODB 中的位移场

`batch_extract_odb.py` 读取 `Step-1` 的最后一帧，提取 `U` 场，并输出每个节点的：

- 初始坐标：`X_Initial`, `Y_Initial`, `Z_Initial`
- 总位移：`X_Disp_Total`, `Y_Disp_Total`, `Z_Disp_Total`
- 最终坐标：`X_Final`, `Y_Final`, `Z_Final`
- 分析帧时间：`Time_Final`

输出 CSV 还包含 `InstanceName` 和 `NodeLabel`，便于按实例核对节点。

### 3.2 模板与参考网格

仓库根目录已包含两个关键文件：

1. **`Dquan.inp`**（约 16 MB，GB2312 编码）：Abaqus/CAE 2020 生成的 25 × 8 单元模板，包含 200 个 `*Solid Section`、25 个 `LCE8mm*` 部件/实例、每个单元的 `Ori-1` … `Ori-8` 方向定义、两种材料、温度场和 `Step-1`。`gengrate_inp_1029.py` 和 `reverse_pattern_to_inp.py` 都基于该模板生成或还原 INP，命名格式与脚本正则一致：
   ```text
   Ori-<Y>-DiscOrient-<X> ... *Solid Section, elset=_I<k>, orientation=Ori-<Y>, material=Material-<M>
   ```
   其中 `<Y>` 为方向/分区编号（1–8），`<X>` 为单元编号（0–24），`<k>` 为截面/单元集编号（1–8）。例如模板中的一条为：`Ori-5-DiscOrient ... *Solid Section, elset=_I1, orientation=Ori-5, material=Material-1`。
2. **`reference.csv`**（约 197 KB，4096 行数据 + 表头）：三列 `X_Initial`, `Y_Initial`, `Z_Initial`，定义 64 × 64 网格点的固定顺序。训练脚本要求每个位移 CSV 的 4096 行顺序与它完全一致。

如果只查看仿真结果，可直接使用 ODB；若要从零生成数据或复现训练，直接使用仓库根目录的 `Dquan.inp` 和 `reference.csv` 即可，按第 6 节修改脚本路径。

---

## 4. G-code 说明

`gcode/8-0.4-0.35-0.gcode` 是 Cura 生成的单层 8 mm 方形样片打印路径，可作为单元制造与打印方向定义的参考：

| 项目 | 参数 |
|---|---|
| 切片器 | Cura_SteamEngine 5.6.0 |
| G-code 格式 | UltiGCode |
| 目标打印机 | Ultimaker 2 Extended+ |
| 喷嘴直径 | 0.4 mm |
| 填充线宽 | 0.35 mm |
| 层高 | 0.15 mm |
| 层数 | 1 |
| 填充 | 100% |
| 填充角度 | 0° |
| 路径范围 | X ≈ 0.15–7.85 mm，Y ≈ −8.005–−0.095 mm |

G-code 是纯文本，可用 Cura、PrusaSlicer、G-code Viewer 等工具查看。当前 Python 数据脚本不直接解析 G-code；它主要用于说明样片的打印路径、方向与制造参数。

---

## 5. 环境依赖

### 5.1 Abaqus 侧

- Abaqus 2020（ODB 由该版本生成；其他版本打开时可能存在兼容性差异）
- Abaqus 内置 Python 2.7，用于：
  - `batch_extract_odb.py`（`odbAccess`）
  - `job_submit.py`（`abaqus` / `mdb` / `job` 模块）

检查 Abaqus Python 版本：

```bash
abaqus python -c "import sys; print(sys.version)"
```

### 5.2 Python 3 侧

```bash
pip install numpy pandas scipy scikit-learn matplotlib seaborn tqdm
pip install torch torchvision        # 根据 CUDA 版本选择对应安装命令
pip install open3d                   # 仅逆向评价脚本需要
```

训练脚本默认优先使用 `cuda:3`（无 CUDA 时回退 `cpu`）；单卡机器请改为 `cuda:0`，纯 CPU 环境还需处理 `evaluate_model` 中的 `torch.cuda.synchronize()`。

---

## 6. 快速开始

> 所有脚本中的输入/输出路径均为作者本地路径（Windows 盘符或 `/storage/...`）。运行前请先修改脚本顶部的路径常量或 `__main__` 中的配置。

### 6.1 生成随机设计 INP

编辑 `code/gengrate_inp_1029.py`：

```python
TEMPLATE_PATH = r"./Dquan.inp"        # 仓库自带模板；移动后改为实际路径
OUTPUT_DIR    = r".../inp_output"     # 修改为输出目录（需预先存在）
TOTAL_FILES   = 500                   # 生成样本数
NAME_COUNT    = 69500                 # 起始编号
```

> `Dquan.inp` 为 GB2312 编码；如果从其他工作目录运行脚本，请将 `TEMPLATE_PATH` 改为绝对路径。

运行：

```bash
python code/gengrate_inp_1029.py
```

输出文件名为 `Dquan_<编号>.inp`。

> 采样策略：`generate_config_set()` 中 0° 的权重为 2、90° 为 1；材料 1 的权重为 3、材料 2 为 1，并带有部分方向组合约束。若需要更均匀地覆盖 16 类 Pattern，请修改该函数。

### 6.2 批量提交 Abaqus

编辑 `code/job_submit.py`：

```python
input_folder      = r".../inp_output"
output_folder     = r".../odb_output"
cpu_cores_per_job = 16
use_gpu           = True
```

运行（任选其一）：

```bash
abaqus cae noGUI=code/job_submit.py
# 或进入 Abaqus/CAE：File → Run Script
```

脚本会跳过已存在 ODB 的作业，并把失败作业写入 `failed_jobs.txt`。

### 6.3 从 ODB 提取位移场

编辑 `code/batch_extract_odb.py` 底部的 `input_directory` 和 `output_directory`，然后运行：

```bash
abaqus python code/batch_extract_odb.py
```

默认输出到 ODB 同级的 `csv_output/`，每个 ODB 对应一个 `*_node_coordinates.csv`。

### 6.4 从 INP 提取设计表

编辑 `code/batch_extract_inp0921.py` 底部的 `INPUT_DIR` 和 `OUTPUT_DIR`：

```bash
python code/batch_extract_inp0921.py
```

每个 INP 输出一个 200 行的 CSV：`Y, X, Direction, Material`。

### 6.5 生成 Pattern 标签、64×64 位移场并配对

推荐直接使用 `movement_pattern_processV3.py` 的整合流程。编辑脚本底部：

```python
material_csv = r".../design_csv"        # 6.4 生成的 Y/X/Direction/Material 目录
raw_movement = r".../odb_csv_output"    # 6.3 生成的原始节点位移 CSV 目录
output_pattern = r".../dataset/pattern"
output_movement = r".../dataset/coordinate"
```

运行：

```bash
python code/movement_pattern_processV3.py
```

该脚本依次完成：

1. `batch_process_pattern`：设计表 → `X, Pattern`；
2. `extract_columns`：点云 → 64×64 网格平均，空网格用最近邻填充，输出 4096 行 × 3 列位移；
3. `rename_csv_files`：按文件名中的数字 ID 配对 Pattern 与位移文件，未找到对应位移文件的 Pattern 文件会被删除。

如果不需要填补空网格，也可以使用 `refine_output_diff_downsample0921.py`，再用 `enhanced_rename_csv0921.py` 单独配对。

### 6.6 数据增强（可选）

对设计表和位移场分别做 8 种对称增强：

```bash
# 修改两个脚本中的 input_dir / output_base_dir
python code/material_augmentation.py
python code/movement_augmentation.py
```

增强前缀含义：

| 前缀 | 变换 |
|---|---|
| `1000_` | X 镜像 |
| `0100_` | Y 镜像 |
| `0010_` | Z 镜像 |
| `1100_` | XY 镜像 |
| `1010_` | XZ 镜像 |
| `0110_` | YZ 镜像 |
| `1110_` | XYZ 镜像 |
| `1102_` | X–Y 交换/镜像 |

增强后，把 `movement_pattern_processV3.py` 的输入指向增强后的目录，重新生成 Pattern、64×64 位移场并配对。

### 6.7 训练与评估

准备如下数据目录：

```text
dataset/
├── train/
│   ├── coordinate/      # 4096 行 × 3 列位移 CSV
│   └── pattern/         # 25 行 × (X, Pattern) CSV
├── val/
│   ├── coordinate/
│   └── pattern/
└── test/
    ├── coordinate/
    └── pattern/

reference.csv            # 仓库根目录；训练时指向该文件即可
```

编辑 `code/node_pattern_classifierV5.py` 中 `main()` 的路径：

```python
input_dir       = r".../train/coordinate"
output_dir      = r".../train/pattern"
val_input_dir   = r".../val/coordinate"
val_output_dir  = r".../val/pattern"
test_input_dir  = r".../test/coordinate"
test_output_dir = r".../test/pattern"
# 以及 NodePatternDataset(...) 中的 r"./reference.csv" 路径
```

> 数据加载时会先用 `reference.csv + 位移` 得到变形后坐标，减去质心后再减去参考坐标，以消除整体刚体平移；因此网络输入是中心化后的位移场。

运行：

```bash
python code/node_pattern_classifierV5.py
```

默认训练配置：

| 参数 | 值 |
|---|---|
| 输入 | 3 × 64 × 64 位移场 |
| 输出 | 25 × 16（每个 X 位置 16 类） |
| 主干网络 | ResNet 风格，BasicBlock `[2, 2, 2, 2]` |
| hidden_dim | 2048 |
| batch_size | 64 |
| learning_rate | 1e-4 |
| weight_decay | 1e-4 |
| epochs | 200 |
| 优化器 | Adam + CosineAnnealingLR |
| 早停 | 验证损失连续 20 个 epoch 不下降 |
| 随机种子 | 42 |

训练输出保存在自动创建的递增序号目录中（`test/0`、`test/1`…，根路径由脚本配置），主要包括：

- `best_model.pth`：验证准确率最高的模型；
- `training_curves.png`：损失/准确率曲线；
- `confusion_matrix.png`：测试集混淆矩阵；
- `test_report.txt`：路径、超参数、准确率、分类报告与混淆矩阵；
- 若调用 `evaluate_model` 时传入 `save_csv=True`，还会生成 `predictions/*.csv`（每个测试样本 25 个预测 Pattern）。

测试阶段同时输出总体准确率、分类报告、混淆矩阵，并在推理时间分布/CDF 图中标注 p50/p95/p99。`run_visual_analysis()` 还会输出卷积核、层级特征图和 Grad-CAM 可视化；这些不是训练主流程的必需步骤。

---

## 7. 逆向重建与误差评价

### 7.1 Pattern → Material → INP

编辑 `code/reverse_pattern_to_inp.py` 底部：

```python
pattern_dir      = r".../predictions"     # 或测试集 pattern 目录
material_save_dir = r".../restored_material"
inp_save_dir      = r".../restored_inp"
template_path     = r"./Dquan.inp"      # 仓库自带模板
```

运行：

```bash
python code/reverse_pattern_to_inp.py
```

脚本会：

1. 将每个 `X, Pattern` 解码为 T/L 类型；
2. 生成 200 行 `Y, X, Direction, Material`；
3. 按模板替换 `*Solid Section` 中的方向和材料，输出 `*_restored.inp`。

随后可用 `job_submit.py` 重新提交这些 INP，得到重建曲面的 ODB。

### 7.2 点云配准与误差指标

`batch_eval_dist_icp_o3d.py` 将重建结果与目标点云进行 RANSAC + ICP 配准，并计算：

| 指标 | 含义 |
|---|---|
| `Dist_S2T` | 源点云到目标点云的平均距离 |
| `Dist_T2S` | 目标点云到源点云的平均距离 |
| `Chamfer` | 双向平均距离 `(Dist_S2T + Dist_T2S) / 2` |
| `Mhd` | 64×64 网格上 `Z_Final` 的平均绝对差 |
| `Fitness` | ICP 重叠率 |
| `RMSE` | 配准内点均方根误差 |
| `Score` | 综合分数，见下式 |

```text
Score = 1 - (0.4 × RMSE / 40 + 0.2 × Chamfer / 40 + 0.4 × Mhd / 40)
```

其中 `40` 是代码中的经验归一化尺度，权重 `0.4 / 0.2 / 0.4` 可按任务调整。

运行前修改脚本底部：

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

## 8. 复现与使用注意事项

1. **路径是硬编码的**：所有脚本都带有作者本地路径。建议先全局搜索 `r"` 和 `/storage/`，逐项替换为自己的目录。
2. **Abaqus 脚本使用 Python 2.7 语法**：`batch_extract_odb.py` 包含 `print "..."` 和 `except Exception, e`，必须用 `abaqus python` 运行，不能直接用 Python 3。
3. **INP 使用 GB2312 编码**：`gengrate_inp_1029.py` 和 `reverse_pattern_to_inp.py` 默认以 `gb2312` 读写模板；仓库自带 `Dquan.inp` 即 GB2312。若替换为 UTF-8 模板，请同步修改编码。
4. **文件名 ID 必须一致**：`NodePatternDataset` 对 `coordinate/` 和 `pattern/` 的文件名分别排序后按位置取用，文件名集合或排序不一致会导致标签错位。建议使用 `enhanced_rename_csv0921.py` 或 `movement_pattern_processV3.py` 统一为相同数字串的文件名，确保 `coordinate/` 与 `pattern/` 一一对应。
5. **参考网格顺序必须一致**：`reference.csv` 的 4096 个点顺序必须与位移 CSV 的 4096 行顺序完全一致；训练脚本会直接按行号对应。仓库自带文件对应 64 × 64 网格，若重新生成请保持同样的点序。
6. **随机性**：训练脚本固定 `torch.manual_seed(42)` 和 `np.random.seed(42)`；但 `gengrate_inp_1029.py` 使用当前时间作为随机种子。若需严格复现数据生成，请把第 7 行改为固定种子（例如 `random.seed(42)`）。
7. **GPU 设备号**：训练脚本默认 `cuda:3`；单卡机器请改为 `cuda:0`，无 GPU 请改为 `cpu`。`evaluate_model` 中有 `torch.cuda.synchronize()`，在纯 CPU 环境下需要一并调整。
8. **ODB 文件较大**：`D7quan_3000_job.odb` 约 314 MB，建议使用 Git LFS 管理；若只关心脚本，可按需下载。
9. **模板与参考网格路径**：`Dquan.inp` 和 `reference.csv` 已放在仓库根目录；移动文件后请同步更新 `TEMPLATE_PATH`、`NodePatternDataset` 中的参考网格路径，以及 `reverse_pattern_to_inp.py` 的 `template_path`。
10. **仿真版本差异**：不同 Abaqus 版本、求解器设置或硬件可能导致 ODB 结果与日志中的增量步略有差异。
11. **可视化脚本的模型结构**：`run_visual_analysis()`、`eval_trained_model()` 等入口默认构建 `NodePatternClassifier`；如果训练用的是 ResNet 版本，请同步修改模型构建代码后再加载权重。
12. **检查 `Unknown` 标签**：若方向组合不满足 A/B/C 且材料全为 1，`pattern_compute0921.py` 会输出 `Unknown`；训练前需剔除或重新生成，否则 `LongTensor` 转换会报错。

---

## 9. 致谢

- Abaqus/Standard 用于有限元求解；
- Ultimaker Cura 用于 G-code 生成；
- PyTorch、scikit-learn、Open3D 分别用于模型训练、指标评估与点云配准。
