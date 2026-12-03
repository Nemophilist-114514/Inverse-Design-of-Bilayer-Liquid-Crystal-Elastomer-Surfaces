import os
import pandas as pd
import numpy as np
from tqdm import *
from collections import defaultdict
import re
import csv
from scipy.spatial import cKDTree
from scipy.interpolate import griddata


def process_associated_files(associated_dir, numbers):
    """处理关联目录中包含相同数字的文件"""
    if not os.path.isdir(associated_dir):
        tqdm.write(f"警告: 关联目录 '{associated_dir}' 不存在")
        return

    # 要查找的数字字符串
    target_numbers = ''.join(numbers)

    # 遍历关联目录中的所有文件
    for filename in os.listdir(associated_dir):
        file_path = os.path.join(associated_dir, filename)

        # 只处理文件，不处理目录
        if os.path.isfile(file_path):
            # 提取文件名中的所有数字
            file_numbers = re.findall(r'\d+', filename)
            file_num_str = ''.join(file_numbers)

            # 检查是否包含相同的数字序列
            if file_num_str == target_numbers:
                # 获取文件扩展名
                _, ext = os.path.splitext(filename)
                new_filename = target_numbers + ext
                new_path = os.path.join(associated_dir, new_filename)

                if file_path != new_path:
                    if os.path.exists(new_path):
                        tqdm.write(f"警告: 关联目录中 '{new_filename}' 已存在，跳过 '{filename}'")
                    else:
                        os.rename(file_path, new_path)
                        # tqdm.write(f"已重命名关联文件: {filename} -> {new_filename}")
                return True  # 找到并处理了关联文件
    return False  # 未找到关联文件


def rename_csv_files(pattern_directory, movement_directory):
    """
    批量重命名指定目录下的CSV文件，同时处理关联目录中的文件

    参数:
        pattern_directory: 包含要处理的CSV文件的目录路径
        movement_directory: 要检查的关联文件目录路径
    """
    # 检查目标目录是否存在
    if not os.path.isdir(pattern_directory):
        tqdm.write(f"错误: 目标目录 '{pattern_directory}' 不存在")
        return
    elif not os.path.isdir(movement_directory):
        tqdm.write(f"错误: 关联目录 '{movement_directory}' 不存在")
        return

    # 获取目录中的所有CSV文件并处理
    csv_files = [f for f in os.listdir(pattern_directory) if
                 f.endswith('.csv') and os.path.isfile(os.path.join(pattern_directory, f))]

    for filename in tqdm(csv_files):
        # 提取文件名中的所有数字
        numbers = re.findall(r'\d+', filename)

        if numbers:
            # 检查关联目录中是否有包含相同数字的文件
            has_associated = process_associated_files(movement_directory, numbers)

            if has_associated:
                # 关联文件存在，重命名当前CSV文件
                new_filename = ''.join(numbers) + '.csv'
                old_path = os.path.join(pattern_directory, filename)
                new_path = os.path.join(pattern_directory, new_filename)

                if old_path != new_path:
                    if os.path.exists(new_path):
                        tqdm.write(f"警告: 目标目录中 '{new_filename}' 已存在，跳过 '{filename}'")
                    else:
                        os.rename(old_path, new_path)
                        # tqdm.write(f"已重命名目标文件: {filename} -> {new_filename}")
            else:
                # 关联文件不存在，删除当前CSV文件
                file_path = os.path.join(pattern_directory, filename)
                os.remove(file_path)
                # tqdm.write(f"未找到关联文件，已删除: {filename}")
        else:
            tqdm.write(f"警告: 文件 '{filename}' 中未找到数字，不进行处理")


def process_pattern_file(input_path, output_path):
    # 首先按X值分组所有Y数据
    data = defaultdict(list)
    with open(input_path, 'r') as file:
        reader = csv.DictReader(file)
        for row in reader:
            x = int(row['X'])
            y = int(row['Y'])
            direction = row['Direction'].strip().replace(" ", "")  # 清理方向格式
            material = int(row['Material'])
            data[x].append((y, direction, material))

    # 准备输出结果
    results = [['X', 'Pattern']]

    for x in sorted(data.keys()):
        # 获取该X的所有Y数据并按Y值排序（1-8）
        y_data = sorted(data[x], key=lambda item: item[0])

        # 分组T（Y1-Y4）和L（Y5-Y8）
        t_group = y_data[:4]  # Y1-Y4
        l_group = y_data[4:]  # Y5-Y8

        # 初始化T组和L组的结果
        t_result = 'Unknown'
        l_result = 'Unknown'

        # 处理T组
        materials = [item[2] for item in t_group]
        directions = [item[1] for item in t_group]

        if 2 in materials:
            t_result = 'D'
        elif all(m == 1 for m in materials):
            if all(d == "3,0." for d in directions):
                t_result = 'A'
            elif all(d == "3,90." for d in directions):
                t_result = 'B'
            elif (directions[0] == "3,0." and directions[1] == "3,90." and
                  directions[2] == "3,0." and directions[3] == "3,90."):
                t_result = 'C'

        # 处理L组
        materials = [item[2] for item in l_group]
        directions = [item[1] for item in l_group]

        if 2 in materials:
            l_result = 'D'
        elif all(m == 1 for m in materials):
            if all(d == "3,0." for d in directions):
                l_result = 'A'
            elif all(d == "3,90." for d in directions):
                l_result = 'B'
            elif (directions[0] == "3,0." and directions[1] == "3,90." and
                  directions[2] == "3,0." and directions[3] == "3,90."):
                l_result = 'C'

        # 将当前X的T组和L组结果添加到结果列表
        result = 'Unknown'

        if t_result == 'A' and l_result == 'A':
            result = 0
        elif t_result == 'A' and l_result == 'B':
            result = 1
        elif t_result == 'A' and l_result == 'C':
            result = 2
        elif t_result == 'A' and l_result == 'D':
            result = 3
        elif t_result == 'B' and l_result == 'A':
            result = 4
        elif t_result == 'B' and l_result == 'B':
            result = 5
        elif t_result == 'B' and l_result == 'C':
            result = 6
        elif t_result == 'B' and l_result == 'D':
            result = 7
        elif t_result == 'C' and l_result == 'A':
            result = 8
        elif t_result == 'C' and l_result == 'B':
            result = 9
        elif t_result == 'C' and l_result == 'C':
            result = 10
        elif t_result == 'C' and l_result == 'D':
            result = 11
        elif t_result == 'D' and l_result == 'A':
            result = 12
        elif t_result == 'D' and l_result == 'B':
            result = 13
        elif t_result == 'D' and l_result == 'C':
            result = 14
        elif t_result == 'D' and l_result == 'D':
            result = 15

        results.append([x, result])

    # 写入输出文件
    with open(output_path, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.writer(csvfile, delimiter=',')
        writer.writerows(results)


# 输入和输出文件路径
def batch_process_pattern(input_dir, output_dir):
    """批量处理指定目录下的所有CSV文件"""
    # 检查输入目录是否存在
    if not os.path.exists(input_dir):
        tqdm.write(f"错误: 输入目录 '{input_dir}' 不存在")
        return

    # 检查输出目录是否存在，不存在则创建
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        tqdm.write(f"创建输出目录: {output_dir}")

    # 遍历输入目录中的所有文件
    for filename in tqdm(os.listdir(input_dir)):
        # 只处理CSV文件
        if filename.endswith('.csv'):
            input_path = os.path.join(input_dir, filename)

            # 生成输出文件名，在原文件名后添加"_result"
            name, ext = os.path.splitext(filename)
            output_filename = f"{name}_pattern{ext}"
            output_path = os.path.join(output_dir, output_filename)

            # 处理文件
            # tqdm.write(f"处理文件: {filename}")
            process_pattern_file(input_path, output_path)
            # tqdm.write(f"结果已保存到: {output_filename}")


def grid_sample_df_by_count_mean(df, nx, ny, x_col='X_Initial', y_col='Y_Initial'):
    """
    将点云按 x, y 范围均匀划分为 nx × ny 个网格，每个网格内数值列取均值，非数值列取第一个。
    """
    x_min, x_max = df[x_col].min(), df[x_col].max()
    y_min, y_max = df[y_col].min(), df[y_col].max()

    if x_max == x_min:
        x_max = x_min + 1.0
    if y_max == y_min:
        y_max = y_min + 1.0

    step_x = (x_max - x_min) / nx
    step_y = (y_max - y_min) / ny

    grid_x = np.floor((df[x_col] - x_min) / step_x).astype(int)
    grid_y = np.floor((df[y_col] - y_min) / step_y).astype(int)

    grid_x = np.clip(grid_x, 0, nx - 1)
    grid_y = np.clip(grid_y, 0, ny - 1)

    df = df.copy()
    df['__grid_key'] = list(zip(grid_x, grid_y))

    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    non_numeric_cols = df.select_dtypes(exclude=[np.number]).columns.tolist()

    if '__grid_key' in non_numeric_cols:
        non_numeric_cols.remove('__grid_key')

    agg_dict = {}
    for col in numeric_cols:
        agg_dict[col] = 'mean'
    for col in non_numeric_cols:
        agg_dict[col] = 'first'

    sampled_df = df.groupby('__grid_key').agg(agg_dict).reset_index(drop=True)

    return sampled_df


def grid_sample_df_by_count_mean_filled(df, nx, ny, x_col='X_Initial', y_col='Y_Initial'):
    """
    将点云按 x, y 范围均匀划分为 nx × ny 个网格。
    - 对于有数据点的网格：数值列取均值，非数值列取第一个。
    - 对于没有数据点的网格：使用距离此网格最近的非空网格的数据进行填充。
    """
    # --- 1. 与原始代码相同的初始网格化步骤 ---
    x_min, x_max = df[x_col].min(), df[x_col].max()
    y_min, y_max = df[y_col].min(), df[y_col].max()

    if x_max == x_min:
        x_max = x_min + 1.0
    if y_max == y_min:
        y_max = y_min + 1.0

    step_x = (x_max - x_min) / nx
    step_y = (y_max - y_min) / ny

    grid_x = np.floor((df[x_col] - x_min) / step_x).astype(int)
    grid_y = np.floor((df[y_col] - y_min) / step_y).astype(int)

    grid_x = np.clip(grid_x, 0, nx - 1)
    grid_y = np.clip(grid_y, 0, ny - 1)

    df_copy = df.copy()
    df_copy['__grid_key'] = list(zip(grid_x, grid_y))

    numeric_cols = df_copy.select_dtypes(include=[np.number]).columns.tolist()
    non_numeric_cols = df_copy.select_dtypes(exclude=[np.number]).columns.tolist()

    if '__grid_key' in non_numeric_cols:
        non_numeric_cols.remove('__grid_key')

    agg_dict = {col: 'mean' for col in numeric_cols}
    agg_dict.update({col: 'first' for col in non_numeric_cols})

    # 初步采样，只包含有数据点的网格
    sampled_df = df_copy.groupby('__grid_key').agg(agg_dict).reset_index()

    # --- 2. 新增功能：识别空网格并用最近邻数据填充 ---

    # 生成所有可能的网格键 (grid keys)
    all_grid_keys = set((i, j) for i in range(nx) for j in range(ny))
    existing_grid_keys = set(sampled_df['__grid_key'])
    empty_grid_keys = sorted(list(all_grid_keys - existing_grid_keys))

    # 如果没有空网格，直接返回结果
    if not empty_grid_keys:
        return sampled_df.drop(columns=['__grid_key'])

    # --- 3. 使用 KDTree 寻找最近的非空网格 ---

    # 准备非空网格和空网格的坐标数组（以网格索引为坐标）
    existing_keys_arr = np.array(list(existing_grid_keys))
    empty_keys_arr = np.array(empty_grid_keys)

    # 在非空网格上构建 KDTree
    tree = cKDTree(existing_keys_arr)

    # 为每个空网格查询最近的非空网格
    distances, indices = tree.query(empty_keys_arr)

    # --- 4. 准备用于填充的数据 ---

    # 找到每个空网格对应的最近邻网格的数据行
    nearest_data_rows = sampled_df.iloc[indices].copy()

    # 将这些行的 '__grid_key' 更新为空网格的键
    nearest_data_rows['__grid_key'] = empty_grid_keys

    # 更新 x 和 y 坐标，使其代表空网格的中心，而不是被复制的源网格
    empty_grid_centers_x = x_min + (empty_keys_arr[:, 0] + 0.5) * step_x
    empty_grid_centers_y = y_min + (empty_keys_arr[:, 1] + 0.5) * step_y
    nearest_data_rows[x_col] = empty_grid_centers_x
    nearest_data_rows[y_col] = empty_grid_centers_y

    # --- 5. 合并并返回最终结果 ---

    # 将原始的采样结果和新填充的数据合并
    final_df = pd.concat([sampled_df, nearest_data_rows], ignore_index=True)

    # 按网格键排序，使输出结果整齐有序
    final_df = final_df.sort_values(by='__grid_key').reset_index(drop=True)

    # 删除辅助列并返回
    return final_df.drop(columns=['__grid_key'])


def grid_sample_df_neighborhood_mean_final(df, nx, ny, x_col='X_Initial', y_col='Y_Initial', max_passes=None):
    """
    将点云按 x, y 范围均匀划分为 nx × ny 个网格。
    - 对于有数据点的网格：数值列取均值，非数值列取第一个。
    - 对于没有数据点的网格：使用其周围8个邻居的平均值（数值列）或众数（非数值列）进行填充。

    参数:
    max_passes (int, optional): 填充过程的最大迭代次数。默认为 None，表示会自动计算次数以确保所有空洞都被填满。
    """
    # --- 1. 初始网格化步骤 ---
    x_min, x_max = df[x_col].min(), df[x_col].max()
    y_min, y_max = df[y_col].min(), df[y_col].max()

    if x_max == x_min: x_max = x_min + 1.0
    if y_max == y_min: y_max = y_min + 1.0

    step_x = (x_max - x_min) / nx
    step_y = (y_max - y_min) / ny

    df_copy = df.copy()
    # ★★★★★ 修改点 1: 不创建'__grid_key'，而是直接创建 grid_x 和 grid_y 列 ★★★★★
    grid_x = np.clip(np.floor((df_copy[x_col] - x_min) / step_x).astype(int), 0, nx - 1)
    grid_y = np.clip(np.floor((df_copy[y_col] - y_min) / step_y).astype(int), 0, ny - 1)
    df_copy['grid_x'] = grid_x
    df_copy['grid_y'] = grid_y

    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    non_numeric_cols = df.select_dtypes(exclude=[np.number]).columns.tolist()

    agg_dict = {col: 'mean' for col in numeric_cols if col in df_copy.columns}
    agg_dict.update({col: 'first' for col in non_numeric_cols if col in df_copy.columns})

    # ★★★★★ 修改点 2: 直接按 grid_x 和 grid_y 分组 ★★★★★
    # 这会创建一个名为 ['grid_x', 'grid_y'] 的 MultiIndex，与 final_df 完全匹配
    sampled_df = df_copy.groupby(['grid_x', 'grid_y']).agg(agg_dict)

    # --- 2. 创建一个包含所有网格的完整 DataFrame ---
    all_keys = [(i, j) for i in range(nx) for j in range(ny)]
    final_df = pd.DataFrame(index=pd.MultiIndex.from_tuples(all_keys, names=['grid_x', 'grid_y']))

    # ★★★★★ 现在 join 可以正常工作了 ★★★★★
    final_df = final_df.join(sampled_df)

    # --- 3. 迭代填充空网格 (此部分逻辑不变) ---
    empty_cells = final_df[final_df.isnull().any(axis=1)].index.tolist()

    if max_passes is None:
        passes = max(nx, ny)
    else:
        passes = max_passes

    for i in range(passes):
        if not empty_cells:
            break

        df_snapshot = final_df.copy()
        still_empty = []
        for gx, gy in empty_cells:
            neighbors_coords = [
                (gx - 1, gy - 1), (gx - 1, gy), (gx - 1, gy + 1),
                (gx, gy - 1), (gx, gy + 1),
                (gx + 1, gy - 1), (gx + 1, gy), (gx + 1, gy + 1),
            ]

            valid_neighbors_coords = [
                (nx_i, ny_i) for nx_i, ny_i in neighbors_coords
                if 0 <= nx_i < nx and 0 <= ny_i < ny
            ]

            neighbor_data = df_snapshot.loc[valid_neighbors_coords].dropna(how='all')

            if not neighbor_data.empty:
                for col in numeric_cols:
                    if col in final_df.columns:
                        final_df.loc[(gx, gy), col] = neighbor_data[col].mean()

                for col in non_numeric_cols:
                    if col in final_df.columns:
                        final_df.loc[(gx, gy), col] = neighbor_data[col].mode().iloc[0]
            else:
                still_empty.append((gx, gy))

        if len(still_empty) == len(empty_cells):  # 如果一轮下来没有任何单元格被填充，提前结束
            break
        empty_cells = still_empty

    # --- 4. 添加坐标并返回 ---
    final_df = final_df.reset_index()
    final_df[x_col] = x_min + (final_df['grid_x'] + 0.5) * step_x
    final_df[y_col] = y_min + (final_df['grid_y'] + 0.5) * step_y

    # 确保列的顺序并删除辅助列
    original_cols_order = [c for c in df.columns if c in final_df.columns]
    return final_df[original_cols_order]


def extract_columns(input_dir, output_dir, disp=False):
    """
    从输入目录的所有CSV文件中提取指定列，并保存到输出目录

    参数:
    input_dir: 包含CSV文件的输入目录路径
    output_dir: 保存处理后CSV文件的输出目录路径
    columns: 需要提取的列名列表，默认为['X_Final', 'Y_Final', 'Z_Final']
    """

    require_columns = ['X_Final', 'Y_Final', 'Z_Final', 'X_Initial', 'Y_Initial', 'Z_Initial', 'X_Disp_Total', 'Y_Disp_Total', 'Z_Disp_Total']

    # 检查输入目录是否存在
    if not os.path.exists(input_dir):
        tqdm.write(f"错误: 输入目录 '{input_dir}' 不存在")
        return

    # 创建输出目录（如果不存在）
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        tqdm.write(f"创建输出目录: {output_dir}")

    # 获取输入目录中所有CSV文件
    csv_files = [f for f in os.listdir(input_dir) if f.endswith('.csv')]

    if not csv_files:
        tqdm.write(f"提示: 在输入目录 '{input_dir}' 中未找到CSV文件")
        return

    # 处理每个CSV文件
    for file in tqdm(csv_files):
        input_path = os.path.join(input_dir, file)
        output_path = os.path.join(output_dir, file)

        try:
            # 读取CSV文件
            df = pd.read_csv(input_path)

            # 检查是否包含所有需要的列
            missing_columns = [col for col in require_columns if col not in df.columns]
            if missing_columns:
                tqdm.write(f"警告: 文件 '{file}' 缺少列 {missing_columns}，已跳过该文件")
                continue

            columns = []
            if disp is True:
                if 'X_Disp_Total_new' in df.columns:
                    columns.append('X_Disp_Total_new')
                else:
                    columns.append('X_Disp_Total')
                if 'Y_Disp_Total_new' in df.columns:
                    columns.append('Y_Disp_Total_new')
                else:
                    columns.append('Y_Disp_Total')
                if 'Z_Disp_Total_new' in df.columns:
                    columns.append('Z_Disp_Total_new')
                else:
                    columns.append('Z_Disp_Total')
            else:
                if 'X_Final_new' in df.columns:
                    columns.append('X_Final_new')
                else:
                    columns.append('X_Final')
                if 'Y_Final_new' in df.columns:
                    columns.append('Y_Final_new')
                else:
                    columns.append('Y_Final')
                if 'Z_Final_new' in df.columns:
                    columns.append('Z_Final_new')
                else:
                    columns.append('Z_Final')

            sampled_df_mean = grid_sample_df_by_count_mean_filled(df, nx=64, ny=64)

            sort_by_col = ['X_Initial', 'Y_Initial', 'Z_Initial']
            sorted_df = sampled_df_mean.sort_values(by=sort_by_col, ascending=True).reset_index(drop=True)

            # 提取需要的列
            df_filtered = sorted_df[columns]

            # 保存提取后的数据
            df_filtered.to_csv(output_path, index=False)
            # tqdm.write(f"已处理: {file} -> 保存至 {output_path}，提取列：{columns}")

        except Exception as e:
            tqdm.write(f"处理文件 '{file}' 时出错: {str(e)}")


def process_pattern_and_movement(inp_csv_dir, raw_movement_dir, output_pattern_dir, output_movement_dir):
    tqdm.write("开始提取pattern")
    batch_process_pattern(inp_csv_dir, output_pattern_dir)
    tqdm.write("开始处理movement")
    extract_columns(raw_movement_dir, output_movement_dir, True)
    tqdm.write("开始处理关联")
    rename_csv_files(output_pattern_dir, output_movement_dir)


if __name__ == '__main__':
    material_csv = r"/storage/d06/surface_data_backup/pattern_csv_7_augs"
    raw_movement = r"/storage/d06/surface_data_backup/movement_csv_7_augs"
    output_pattern = r"/storage/d03/daify/surface_inverse_design/dataset_40000-49999_aug_224/pattern"
    output_movement = r"/storage/d03/daify/surface_inverse_design/dataset_40000-49999_aug_224/coordinate"
    process_pattern_and_movement(material_csv, raw_movement, output_pattern, output_movement)
