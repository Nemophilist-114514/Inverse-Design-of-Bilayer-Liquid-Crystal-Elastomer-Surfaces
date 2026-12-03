import pandas as pd
import numpy as np
import os
import re
import open3d as o3d
import copy


def csv_to_pcd(file_path, cols):
    """读取CSV转换为Open3D点云"""
    try:
        df = pd.read_csv(file_path)
        points = df[cols].values
        pcd = o3d.geometry.PointCloud()
        pcd.points = o3d.utility.Vector3dVector(points)
        return pcd
    except Exception as e:
        print(f"Error loading {file_path}: {e}")
        return None


import numpy as np
import pandas as pd


def calculate_grid_mean_abs_diff(df1, df2, target_col, nx, ny, x_col='X_Initial', y_col='Y_Initial'):
    """
    对两个点云进行网格下采样，并计算对应网格中指定列 X 的差值的绝对值的均值。

    参数:
    df1, df2: 输入的两个 DataFrame (点云数据)
    target_col: 需要比较的列名 (例如 'Z' 或 'Intensity')
    nx, ny: 网格的划分数量
    x_col, y_col: 用于划分网格的空间坐标列名
    """

    # --- 第一步：定义网格参数 (以 df1 为基准，确保两个点云使用同一套网格系统) ---
    x_min, x_max = df1[x_col].min(), df1[x_col].max()
    y_min, y_max = df1[y_col].min(), df1[y_col].max()

    # 边界保护
    if x_max == x_min: x_max = x_min + 1.0
    if y_max == y_min: y_max = y_min + 1.0

    step_x = (x_max - x_min) / nx
    step_y = (y_max - y_min) / ny

    def get_grid_key(df):
        """辅助函数：计算网格索引并生成 Key"""
        # 计算索引
        grid_x = np.floor((df[x_col] - x_min) / step_x).astype(int)
        grid_y = np.floor((df[y_col] - y_min) / step_y).astype(int)

        # 裁剪越界点 (防止浮点数误差导致索引等于 nx)
        grid_x = np.clip(grid_x, 0, nx - 1)
        grid_y = np.clip(grid_y, 0, ny - 1)

        return list(zip(grid_x, grid_y))

    # --- 第二步：分别对两个点云进行网格化聚合 ---

    # 处理 df1
    df1_copy = df1.copy()
    df1_copy['__grid_key'] = get_grid_key(df1)
    # 只保留 Key 和目标列进行聚合，减少计算量
    df1_sampled = df1_copy.groupby('__grid_key')[[target_col]].mean().reset_index()
    df1_sampled.rename(columns={target_col: f'{target_col}_1'}, inplace=True)

    # 处理 df2
    df2_copy = df2.copy()
    df2_copy['__grid_key'] = get_grid_key(df2)
    df2_sampled = df2_copy.groupby('__grid_key')[[target_col]].mean().reset_index()
    df2_sampled.rename(columns={target_col: f'{target_col}_2'}, inplace=True)

    # --- 第三步：合并与计算误差 ---

    # 通过 __grid_key 进行内连接，只保留两个点云都有数据的网格
    merged_df = pd.merge(df1_sampled, df2_sampled, on='__grid_key', how='inner')

    if merged_df.empty:
        print("警告：两个点云在空间上没有重叠的网格。")
        return 0.0

    # 计算差值的绝对值
    merged_df['abs_diff'] = np.abs(merged_df[f'{target_col}_1'] - merged_df[f'{target_col}_2'])

    # 返回绝对值的均值
    mean_abs_diff = merged_df['abs_diff'].mean()

    return mean_abs_diff

def preprocess_point_cloud(pcd, voxel_size):
    """
    预处理：
    1. 体素下采样 (减少点数，加速计算)
    2. 估计法线 (计算FPFH特征必须)
    3. 计算FPFH特征 (RANSAC匹配依据)
    """
    # 1. 下采样
    pcd_down = pcd.voxel_down_sample(voxel_size)

    # 2. 估计法线
    # radius_normal 通常设为 voxel_size 的 2 倍
    radius_normal = voxel_size * 2
    pcd_down.estimate_normals(
        o3d.geometry.KDTreeSearchParamHybrid(radius=radius_normal, max_nn=30))

    # 3. 计算FPFH特征
    # radius_feature 通常设为 voxel_size 的 5 倍
    radius_feature = voxel_size * 5
    pcd_fpfh = o3d.pipelines.registration.compute_fpfh_feature(
        pcd_down,
        o3d.geometry.KDTreeSearchParamHybrid(radius=radius_feature, max_nn=100))

    return pcd_down, pcd_fpfh


def execute_global_registration(source_down, target_down, source_fpfh, target_fpfh, voxel_size):
    """
    RANSAC 粗配准
    """
    distance_threshold = voxel_size * 1.5  # 允许的误差阈值

    result = o3d.pipelines.registration.registration_ransac_based_on_feature_matching(
        source_down, target_down, source_fpfh, target_fpfh,
        True,  # 互查模式
        distance_threshold,
        o3d.pipelines.registration.TransformationEstimationPointToPoint(False),
        3,  # 采样的点数 (通常3个点确定一个刚体变换)
        [
            o3d.pipelines.registration.CorrespondenceCheckerBasedOnEdgeLength(0.9),
            o3d.pipelines.registration.CorrespondenceCheckerBasedOnDistance(distance_threshold)
        ],
        o3d.pipelines.registration.RANSACConvergenceCriteria(100000, 0.999)  # 迭代次数和置信度
    )
    return result


def refine_registration(source, target, initial_transform, voxel_size):
    """
    ICP 精配准
    """
    # ICP 的搜索距离通常设得比较小，例如 voxel_size * 0.4
    distance_threshold = voxel_size * 0.4

    # 使用 Point-to-Point ICP (如果是高质量曲面，可用 PointToPlane)
    result = o3d.pipelines.registration.registration_icp(
        source, target, distance_threshold, initial_transform,
        o3d.pipelines.registration.TransformationEstimationPointToPoint(),
        o3d.pipelines.registration.ICPConvergenceCriteria(max_iteration=50)
    )
    return result


def full_registration_pipeline(source_path, target_path, cols, voxel_size=1.0):
    """
    完整的配准流水线：Load -> Preprocess -> RANSAC -> ICP -> Distance
    """
    # 1. 加载原始点云
    source = csv_to_pcd(source_path, cols)
    target = csv_to_pcd(target_path, cols)

    if source is None or target is None: return None, "加载失败"
    if len(source.points) < 10 or len(target.points) < 10: return None, "点数过少"

    # 2. 预处理 (生成下采样版本用于计算变换矩阵)
    source_down, source_fpfh = preprocess_point_cloud(source, voxel_size)
    target_down, target_fpfh = preprocess_point_cloud(target, voxel_size)

    # 3. RANSAC 粗配准 (在下采样点云上进行)
    result_ransac = execute_global_registration(source_down, target_down, source_fpfh, target_fpfh, voxel_size)

    # 检查 RANSAC 是否完全失败 (例如全是0)
    if np.sum(np.abs(result_ransac.transformation)) == 0:
        return None, "RANSAC 失败"

    # 4. ICP 精配准 (在原始密集点云上应用 RANSAC 结果作为初值，进行微调)
    # 注意：如果原始点云过大(百万级)，这里建议还是用 source_down 进行ICP，或者使用稍微大一点的 voxel_size
    result_icp = refine_registration(source, target, result_ransac.transformation, voxel_size)

    # 5. 应用最终变换并计算偏差
    source.transform(result_icp.transformation)

    # 指标 1: Source 到 Target 的平均距离 (S -> T)
    dists_s2t = source.compute_point_cloud_distance(target)
    avg_s2t = np.mean(dists_s2t)

    # 指标 2: Target 到 Source 的平均距离 (T -> S)
    # 注意：此时 source 已经被变换过，直接计算 target 到变换后 source 的距离
    dists_t2s = target.compute_point_cloud_distance(source)
    avg_t2s = np.mean(dists_t2s)

    # 指标 3: 倒角距离 (Chamfer Distance)
    # 定义：通常定义为两个方向平均距离之和除以2
    # 这里我们记录为两者之和，这能反映双向的综合误差
    chamfer = (avg_s2t + avg_t2s) / 2.0

    df_1 = pd.read_csv(source_path)
    df_2 = pd.read_csv(target_path)

    mhd = calculate_grid_mean_abs_diff(df_1, df_2, "Z_Final", 64, 64)

    return avg_s2t, avg_t2s, chamfer, mhd, "Success"


def register_and_evaluate(pcd_source, pcd_target, voxel_size):
    """
    执行点云配准并评估相似性
    """
    # 下采样
    source_down = pcd_source.voxel_down_sample(voxel_size)
    target_down = pcd_target.voxel_down_sample(voxel_size)

    print("estimate normals")
    # 估计法线
    source_down.estimate_normals(
        search_param=o3d.geometry.KDTreeSearchParamHybrid(radius=voxel_size * 2, max_nn=30))
    target_down.estimate_normals(
        search_param=o3d.geometry.KDTreeSearchParamHybrid(radius=voxel_size * 2, max_nn=30))

    print("calculate fpfh feature")
    # 计算FPFH特征
    radius_feature = voxel_size * 5
    search_param = o3d.geometry.KDTreeSearchParamRadius(radius=radius_feature)
    source_fpfh = o3d.pipelines.registration.compute_fpfh_feature(
        source_down,
        search_param
    )
    target_fpfh = o3d.pipelines.registration.compute_fpfh_feature(
        target_down,
        search_param
    )

    print("RANSAC")
    # RANSAC粗配准
    result_ransac = o3d.pipelines.registration.registration_ransac_based_on_feature_matching(
        source_down, target_down, source_fpfh, target_fpfh, True,
        radius_feature * 1.5,
        o3d.pipelines.registration.TransformationEstimationPointToPoint(False),
        3, [
            o3d.pipelines.registration.CorrespondenceCheckerBasedOnEdgeLength(0.9),
            o3d.pipelines.registration.CorrespondenceCheckerBasedOnDistance(
                radius_feature * 1.5)
        ], o3d.pipelines.registration.RANSACConvergenceCriteria(100000, 0.999))

    print("ICP")
    # ICP精配准
    result_icp = o3d.pipelines.registration.registration_icp(
        source_down, target_down, voxel_size * 0.4, result_ransac.transformation,
        o3d.pipelines.registration.TransformationEstimationPointToPlane())

    print("evaluate registration")
    # 评估配准结果
    evaluation = o3d.pipelines.registration.evaluate_registration(
        source_down, target_down, voxel_size * 1.5, result_icp.transformation)

    return evaluation, result_icp.transformation, source_down, target_down


def evaluate_point_cloud_similarity(pcd1, pcd2, voxel_size=0.05, check_mirror=True, show_match=False):
    """
    评估两个点云的形状相似程度，支持检测镜像点云

    参数:
    pcd1, pcd2: 两个要比较的点云
    voxel_size: 下采样体素大小
    check_mirror: 是否检查镜像相似性

    返回:
    包含最佳相似性分数、RMSE和是否为镜像的字典
    """
    # 评估原始点云的相似性
    eval_original, trans_original, source_original, target_original = register_and_evaluate(
        pcd1, pcd2, voxel_size)

    best_score = eval_original.fitness
    best_rmse = eval_original.inlier_rmse
    best_is_mirror = None
    best_transformation = trans_original
    best_source = source_original
    best_target = target_original


    # 计算归一化的相似性分数
    max_possible_rmse = voxel_size * 10
    normalized_rmse = min(best_rmse / max_possible_rmse, 1.0)

    # 基础精度分
    accuracy_score = 1.0 - normalized_rmse

    # 引入重叠率 (Fitness) 作为惩罚项
    # 这里的逻辑是：综合分数 = 精度分 * 重叠率权重
    # 比如：如果重叠率只有 0.1，哪怕精度满分，最终得分也应该很低
    final_score = accuracy_score * best_score  # best_score 就是 fitness

    print(f"精度得分: {accuracy_score:.4f}")
    print(f"重叠率 (Fitness): {best_score:.4f}")
    print(f"综合相似度 (修正后): {final_score:.4f}")
    print(f"最佳均方根误差 (RMSE): {best_rmse:.6f}")
    print(f"是否为镜像点云: {'是' if best_is_mirror else '否'}")

    # 可视化最佳配准结果

    if show_match is True:
        best_source_transformed = best_source.transform(best_transformation)
        best_source_transformed.paint_uniform_color([1, 0.706, 0])  # 橙色
        best_target.paint_uniform_color([0, 0.651, 0.929])  # 蓝色
        o3d.visualization.draw_geometries([best_source_transformed, best_target],
                                          window_name="最佳点云配准结果")

    return {
        "similarity_score": final_score,
        "rmse": best_rmse,
        "fitness": best_score,
        "is_mirror": best_is_mirror
    }


# --- 辅助函数：ID提取与批量处理 ---
def extract_id(filename):
    match = re.search(r'(\d+)', filename)
    return match.group(1) if match else None


def batch_process(dir1, dir2, cols, output_csv, voxel_size):
    if not os.path.exists(dir1): return
    files1 = [f for f in os.listdir(dir1) if f.endswith('.csv')]
    files2 = os.listdir(dir2)

    map2 = {extract_id(f): f for f in files2 if extract_id(f)}

    results = []
    print(f"开始处理... Voxel Size = {voxel_size}")

    for f1 in files1:
        fid = extract_id(f1)
        if fid and fid in map2:
            path1 = os.path.join(dir1, f1)
            path2 = os.path.join(dir2, map2[fid])

            dist_s2t, dist_t2s, chamfer, mhd, msg = full_registration_pipeline(path1, path2, cols, voxel_size)

            pcd_1 = csv_to_pcd(path1, cols=cols)
            pcd_2 = csv_to_pcd(path2, cols=cols)

            result = evaluate_point_cloud_similarity(pcd_1, pcd_2, voxel_size=0.70, check_mirror=False)

            score = 1 - (0.4 * result["rmse"] / 40 + 0.2 * chamfer / 40 + 0.4 * mhd / 40)

            res_entry = {
                'ID': fid,
                'Src': f1,
                'Tgt': map2[fid],
                'Status': 'Success' if dist_s2t is not None else 'Failed',
                'Dist_S2T': dist_s2t,  # Source -> Target
                'Dist_T2S': dist_t2s,  # Target -> Source
                'Chamfer': chamfer,  # Chamfer Distance
                'Mhd': mhd,
                'Fitness': result["fitness"],
                'RMSE': result["rmse"],
                'Score': score,
                'Msg': msg
            }
            results.append(res_entry)

            if dist_s2t is not None:
                print(f"[ID {fid}] S->T: {dist_s2t:.4f} | T->S: {dist_t2s:.4f} | Chamfer: {chamfer:.4f}")
            else:
                print(f"[ID {fid}] 失败: {msg}")

    if results:
        df = pd.DataFrame(results).sort_values('ID')
        # 调整列顺序，方便查看
        out_cols = ['ID', 'Status', 'Dist_S2T', 'Dist_T2S', 'Chamfer', 'Mhd', 'Fitness', 'RMSE', 'Score', 'Msg', 'Src', 'Tgt']
        # 确保只选择存在的列（防止有些列名打错）
        df = df[[c for c in out_cols if c in df.columns]]

        df.to_csv(output_csv, index=False)

        success_df = df[df['Status'] == 'Success']
        print("-" * 30)
        print(f"处理完成。")
        print(f"S->T 平均偏差: {success_df['Dist_S2T'].mean():.6f}")
        print(f"T->S 平均偏差: {success_df['Dist_T2S'].mean():.6f}")
        print(f"Chamfer平均值: {success_df['Chamfer'].mean():.6f}")
        print(f"Mhd平均值: {success_df['Mhd'].mean():.6f}")
        print(f"Fitness平均值: {success_df['Fitness'].mean():.6f}")
        print(f"RMSE平均值: {success_df['RMSE'].mean():.6f}")
        print(f"Score平均值: {success_df['Score'].mean():.6f}")


if __name__ == "__main__":


    DIR_SOURCE = r"E:\ABAQUS\temp\1129\restored_odb_csv"
    DIR_TARGET = r"D:\projects\surface inverse design data generation\1129\odb-csv-output-28000-28200"
    OUT_FILE = "ransac_icp_result_0410.csv"
    COLS = ['X_Final', 'Y_Final', 'Z_Final']

    # voxel_size 决定了粗配准的精度和速度。
    VOXEL_SIZE = 0.7

    batch_process(DIR_SOURCE, DIR_TARGET, COLS, OUT_FILE, VOXEL_SIZE)