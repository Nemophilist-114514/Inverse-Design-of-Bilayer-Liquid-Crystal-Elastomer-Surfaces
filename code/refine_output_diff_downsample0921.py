import os
import pandas as pd
import numpy as np
from tqdm import *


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


def extract_columns(input_dir, output_dir, columns):
    """
    从输入目录的所有CSV文件中提取指定列，并保存到输出目录

    参数:
    input_dir: 包含CSV文件的输入目录路径
    output_dir: 保存处理后CSV文件的输出目录路径
    columns: 需要提取的列名列表，默认为['X_Final', 'Y_Final', 'Z_Final']
    """
    # 检查输入目录是否存在
    if not os.path.exists(input_dir):
        print(f"错误: 输入目录 '{input_dir}' 不存在")
        return

    # 创建输出目录（如果不存在）
    os.makedirs(output_dir, exist_ok=True)

    # 获取输入目录中所有CSV文件
    csv_files = [f for f in os.listdir(input_dir) if f.endswith('.csv')]

    if not csv_files:
        print(f"提示: 在输入目录 '{input_dir}' 中未找到CSV文件")
        return

    # 处理每个CSV文件
    for file in tqdm(csv_files):
        input_path = os.path.join(input_dir, file)
        output_path = os.path.join(output_dir, file)

        try:
            # 读取CSV文件
            df = pd.read_csv(input_path)

            # 检查是否包含所有需要的列
            missing_columns = [col for col in columns if col not in df.columns]
            if missing_columns:
                print(f"警告: 文件 '{file}' 缺少列 {missing_columns}，已跳过该文件")
                continue

            sampled_df_mean = grid_sample_df_by_count_mean(df, nx=64, ny=64)

            col = ['X_Initial', 'Y_Initial', 'Z_Initial']
            sorted_df = sampled_df_mean.sort_values(by=col, ascending=True).reset_index(drop=True)

            # 提取需要的列
            df_filtered = sorted_df[columns]

            # 保存提取后的数据
            df_filtered.to_csv(output_path, index=False)
            # print(f"已处理: {file} -> 保存至 {output_path}")

        except Exception as e:
            print(f"处理文件 '{file}' 时出错: {str(e)}")


if __name__ == "__main__":

    input_dir = r'D:\projects\surface inverse design data generation\0921\odb_csv_output'
    output_dir = r'D:\projects\surface inverse design data generation\0921\diff_csv'

    # 调用函数处理文件
    extract_columns(input_dir, output_dir, ['X_Disp_Total', 'Y_Disp_Total', 'Z_Disp_Total'])
