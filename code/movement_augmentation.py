import os
import pandas as pd
from tqdm import *

def odb_X_process(input_dir, output_dir):
    """处理ODB X转换 - 对应odb+X转换.py"""
    os.makedirs(output_dir, exist_ok=True)
    
    for filename in tqdm(os.listdir(input_dir)):
        if filename.endswith('.csv'):
            input_path = os.path.join(input_dir, filename)
            output_filename = f"odb_1000_{filename}"
            output_path = os.path.join(output_dir, output_filename)
            
            # tqdm.write(f"正在处理ODB X: {filename}")
            
            try:
                df = pd.read_csv(input_path)
                
                # 检查必要的列是否存在
                required_columns = ['X_Initial', 'X_Disp_Total']
                if not all(col in df.columns for col in required_columns):
                    missing_cols = [col for col in required_columns if col not in df.columns]
                    tqdm.write(f"警告: CSV文件中缺少必要的列: {missing_cols}，跳过文件 {filename}")
                    continue

                # 坐标和位移变换
                df['X_new'] = -df['X_Initial']  # X坐标取反
                df['X_Disp_Total_new'] = -df['X_Disp_Total']  # X方向位移取反
                df['X_Final_new'] = df['X_new'] + df['X_Disp_Total_new']  # 计算新的最终坐标
                
                # 保存新文件
                df.to_csv(output_path, index=False)
                # tqdm.write(f"ODB X变换完成: {output_filename}")
                
            except Exception as e:
                tqdm.write(f"处理ODB X文件 {filename} 时出错: {str(e)}")

def odb_Y_process(input_dir, output_dir):
    """处理ODB Y转换 - 对应odb+Y转换.py"""
    os.makedirs(output_dir, exist_ok=True)
    
    for filename in tqdm(os.listdir(input_dir)):
        if filename.endswith('.csv'):
            input_path = os.path.join(input_dir, filename)
            output_filename = f"odb_0100_{filename}"
            output_path = os.path.join(output_dir, output_filename)
            
            # tqdm.write(f"正在处理ODB Y: {filename}")
            
            try:
                df = pd.read_csv(input_path)
                
                # 检查必要的列是否存在
                required_columns = ['Y_Initial', 'Y_Disp_Total']
                if not all(col in df.columns for col in required_columns):
                    missing_cols = [col for col in required_columns if col not in df.columns]
                    tqdm.write(f"警告: CSV文件中缺少必要的列: {missing_cols}，跳过文件 {filename}")
                    continue

                # 坐标和位移变换
                df['Y_new'] = -df['Y_Initial']  # Y坐标取反
                df['Y_Disp_Total_new'] = -df['Y_Disp_Total']  # Y方向位移取反
                df['Y_Final_new'] = df['Y_new'] + df['Y_Disp_Total_new']  # 计算新的最终坐标
                
                # 保存新文件
                df.to_csv(output_path, index=False)
                # tqdm.write(f"ODB Y变换完成: {output_filename}")
                
            except Exception as e:
                tqdm.write(f"处理ODB Y文件 {filename} 时出错: {str(e)}")

def odb_Z_process(input_dir, output_dir):
    """处理ODB Z转换 - 对应odb+Z转换.py"""
    os.makedirs(output_dir, exist_ok=True)
    
    for filename in tqdm(os.listdir(input_dir)):
        if filename.endswith('.csv'):
            input_path = os.path.join(input_dir, filename)
            output_filename = f"odb_0010_{filename}"
            output_path = os.path.join(output_dir, output_filename)
            
            # tqdm.write(f"正在处理ODB Z: {filename}")
            
            try:
                df = pd.read_csv(input_path)
                
                # 检查必要的列是否存在
                required_columns = ['Z_Initial', 'Z_Disp_Total']
                if not all(col in df.columns for col in required_columns):
                    missing_cols = [col for col in required_columns if col not in df.columns]
                    tqdm.write(f"警告: CSV文件中缺少必要的列: {missing_cols}，跳过文件 {filename}")
                    continue

                # 坐标和位移变换
                df['Z_new'] = -df['Z_Initial']  # Z坐标取反
                df['Z_Disp_Total_new'] = -df['Z_Disp_Total']  # Z方向位移取反
                df['Z_Final_new'] = df['Z_new'] + df['Z_Disp_Total_new']  # 计算新的最终坐标
                
                # 保存新文件
                df.to_csv(output_path, index=False)
                # tqdm.write(f"ODB Z变换完成: {output_filename}")
                
            except Exception as e:
                tqdm.write(f"处理ODB Z文件 {filename} 时出错: {str(e)}")

def odb_XY_process(input_dir, output_dir):
    """处理ODB XY转换 - 对应odb+XY转换.py"""
    os.makedirs(output_dir, exist_ok=True)
    
    for filename in tqdm(os.listdir(input_dir)):
        if filename.endswith('.csv'):
            input_path = os.path.join(input_dir, filename)
            output_filename = f"odb_1100_{filename}"
            output_path = os.path.join(output_dir, output_filename)
            
            # tqdm.write(f"正在处理ODB XY: {filename}")
            
            try:
                df = pd.read_csv(input_path)
                
                # 检查必要的列是否存在
                required_columns = ['X_Initial', 'X_Disp_Total', 'Y_Initial', 'Y_Disp_Total']
                if not all(col in df.columns for col in required_columns):
                    missing_cols = [col for col in required_columns if col not in df.columns]
                    tqdm.write(f"警告: CSV文件中缺少必要的列: {missing_cols}，跳过文件 {filename}")
                    continue

                # 坐标和位移变换
                df['X_new'] = -df['X_Initial']  # X坐标取反
                df['X_Disp_Total_new'] = -df['X_Disp_Total']  # X方向位移取反
                df['X_Final_new'] = df['X_new'] + df['X_Disp_Total_new']  # 计算新的最终坐标
                df['Y_new'] = -df['Y_Initial']  # Y坐标取反
                df['Y_Disp_Total_new'] = -df['Y_Disp_Total']  # Y方向位移取反
                df['Y_Final_new'] = df['Y_new'] + df['Y_Disp_Total_new']  # 计算新的最终坐标
                
                # 保存新文件
                df.to_csv(output_path, index=False)
                # tqdm.write(f"ODB XY变换完成: {output_filename}")
                
            except Exception as e:
                tqdm.write(f"处理ODB XY文件 {filename} 时出错: {str(e)}")

def odb_XZ_process(input_dir, output_dir):
    """处理ODB XZ转换 - 对应odb+XZ转换.py"""
    os.makedirs(output_dir, exist_ok=True)
    
    for filename in tqdm(os.listdir(input_dir)):
        if filename.endswith('.csv'):
            input_path = os.path.join(input_dir, filename)
            output_filename = f"odb_1010_{filename}"
            output_path = os.path.join(output_dir, output_filename)
            
            # tqdm.write(f"正在处理ODB XZ: {filename}")
            
            try:
                df = pd.read_csv(input_path)
                
                # 检查必要的列是否存在
                required_columns = ['X_Initial', 'X_Disp_Total', 'Z_Initial', 'Z_Disp_Total']
                if not all(col in df.columns for col in required_columns):
                    missing_cols = [col for col in required_columns if col not in df.columns]
                    tqdm.write(f"警告: CSV文件中缺少必要的列: {missing_cols}，跳过文件 {filename}")
                    continue

                # 坐标和位移变换
                df['X_new'] = -df['X_Initial']  # X坐标取反
                df['X_Disp_Total_new'] = -df['X_Disp_Total']  # X方向位移取反
                df['X_Final_new'] = df['X_new'] + df['X_Disp_Total_new']  # 计算新的最终坐标
                df['Z_new'] = -df['Z_Initial']  # Z坐标取反
                df['Z_Disp_Total_new'] = -df['Z_Disp_Total']  # Z方向位移取反
                df['Z_Final_new'] = df['Z_new'] + df['Z_Disp_Total_new']  # 计算新的最终坐标
                
                # 保存新文件
                df.to_csv(output_path, index=False)
                # tqdm.write(f"ODB XZ变换完成: {output_filename}")
                
            except Exception as e:
                tqdm.write(f"处理ODB XZ文件 {filename} 时出错: {str(e)}")

def odb_YZ_process(input_dir, output_dir):
    """处理ODB YZ转换 - 对应odb+YZ转换.py"""
    os.makedirs(output_dir, exist_ok=True)
    
    for filename in tqdm(os.listdir(input_dir)):
        if filename.endswith('.csv'):
            input_path = os.path.join(input_dir, filename)
            output_filename = f"odb_0110_{filename}"
            output_path = os.path.join(output_dir, output_filename)
            
            # tqdm.write(f"正在处理ODB YZ: {filename}")
            
            try:
                df = pd.read_csv(input_path)
                
                # 检查必要的列是否存在
                required_columns = ['Y_Initial', 'Y_Disp_Total', 'Z_Initial', 'Z_Disp_Total']
                if not all(col in df.columns for col in required_columns):
                    missing_cols = [col for col in required_columns if col not in df.columns]
                    tqdm.write(f"警告: CSV文件中缺少必要的列: {missing_cols}，跳过文件 {filename}")
                    continue

                # 坐标和位移变换
                df['Y_new'] = -df['Y_Initial']  # Y坐标取反
                df['Y_Disp_Total_new'] = -df['Y_Disp_Total']  # Y方向位移取反
                df['Y_Final_new'] = df['Y_new'] + df['Y_Disp_Total_new']  # 计算新的最终坐标
                df['Z_new'] = -df['Z_Initial']  # Z坐标取反
                df['Z_Disp_Total_new'] = -df['Z_Disp_Total']  # Z方向位移取反
                df['Z_Final_new'] = df['Z_new'] + df['Z_Disp_Total_new']  # 计算新的最终坐标
                
                # 保存新文件
                df.to_csv(output_path, index=False)
                # tqdm.write(f"ODB YZ变换完成: {output_filename}")
                
            except Exception as e:
                tqdm.write(f"处理ODB YZ文件 {filename} 时出错: {str(e)}")

def odb_XYZ_process(input_dir, output_dir):
    """处理ODB XYZ转换 - 对应odb+XYZ转换.py"""
    os.makedirs(output_dir, exist_ok=True)
    
    for filename in tqdm(os.listdir(input_dir)):
        if filename.endswith('.csv'):
            input_path = os.path.join(input_dir, filename)
            output_filename = f"odb_1110_{filename}"
            output_path = os.path.join(output_dir, output_filename)
            
            # tqdm.write(f"正在处理ODB XYZ: {filename}")
            
            try:
                df = pd.read_csv(input_path)
                
                # 检查必要的列是否存在
                required_columns = ['X_Initial', 'X_Disp_Total', 'Y_Initial', 'Y_Disp_Total', 'Z_Initial', 'Z_Disp_Total']
                if not all(col in df.columns for col in required_columns):
                    missing_cols = [col for col in required_columns if col not in df.columns]
                    tqdm.write(f"警告: CSV文件中缺少必要的列: {missing_cols}，跳过文件 {filename}")
                    continue

                # 坐标和位移变换
                df['X_new'] = -df['X_Initial']  # X坐标取反
                df['X_Disp_Total_new'] = -df['X_Disp_Total']  # X方向位移取反
                df['X_Final_new'] = df['X_new'] + df['X_Disp_Total_new']  # 计算新的最终坐标
                df['Y_new'] = -df['Y_Initial']  # Y坐标取反
                df['Y_Disp_Total_new'] = -df['Y_Disp_Total']  # Y方向位移取反
                df['Y_Final_new'] = df['Y_new'] + df['Y_Disp_Total_new']  # 计算新的最终坐标
                df['Z_new'] = -df['Z_Initial']  # Z坐标取反
                df['Z_Disp_Total_new'] = -df['Z_Disp_Total']  # Z方向位移取反
                df['Z_Final_new'] = df['Z_new'] + df['Z_Disp_Total_new']  # 计算新的最终坐标
                
                # 保存新文件
                df.to_csv(output_path, index=False)
                # tqdm.write(f"ODB XYZ变换完成: {output_filename}")
                
            except Exception as e:
                tqdm.write(f"处理ODB XYZ文件 {filename} 时出错: {str(e)}")

def odb_X_Y_process(input_dir, output_dir):
    """处理ODB X-Y转换 - 对应odb+X-Y.py"""
    os.makedirs(output_dir, exist_ok=True)
    
    for filename in tqdm(os.listdir(input_dir)):
        if filename.endswith('.csv'):
            input_path = os.path.join(input_dir, filename)
            output_filename = f"odb_1102_{filename}"
            output_path = os.path.join(output_dir, output_filename)
            
            # tqdm.write(f"正在处理ODB X-Y: {filename}")
            
            try:
                df = pd.read_csv(input_path)
                
                # 检查必要的列是否存在
                required_columns = ['X_Final', 'Y_Final']
                if not all(col in df.columns for col in required_columns):
                    missing_cols = [col for col in required_columns if col not in df.columns]
                    tqdm.write(f"警告: CSV文件中缺少必要的列: {missing_cols}，跳过文件 {filename}")
                    continue

                # 坐标和位移变换 - X和Y坐标交换
                df['X_new'] = df['Y_Initial']
                df['Y_new'] = df['X_Initial']
                df['X_Disp_Total_new'] = df['Y_Disp_Total']
                df['Y_Disp_Total_new'] = df['X_Disp_Total']
                df['X_Final_new'] = df['X_new'] + df['X_Disp_Total_new']  # 计算新的最终坐标
                df['Y_Final_new'] = df['Y_new'] + df['Y_Disp_Total_new']
                
                # 保存新文件
                df.to_csv(output_path, index=False)
                # tqdm.write(f"ODB X-Y变换完成: {output_filename}")
                
            except Exception as e:
                tqdm.write(f"处理ODB X-Y文件 {filename} 时出错: {str(e)}")

def main():
    """主函数"""
    # 固定路径配置
    input_dir = r"/storage/d02/taoax/csv.4.2.7"
    output_base_dir = r"/storage/d02/taoax/csv.4.2.7_aug_XYZ_X_Y"
    
    # 检查输入文件夹是否存在
    if not os.path.exists(input_dir):
        tqdm.write(f"错误: 输入文件夹 '{input_dir}' 不存在!")
        return
    
    # 检查输入文件夹中是否有CSV文件
    csv_files = [f for f in os.listdir(input_dir) if f.endswith('.csv')]
    if not csv_files:
        tqdm.write(f"错误: 输入文件夹 '{input_dir}' 中没有CSV文件!")
        return
    
    tqdm.write(f"找到 {len(csv_files)} 个CSV文件")
    tqdm.write("开始处理ODB转换...")
    
    # 定义处理函数和对应的输出文件夹
    processors = {
        "odb_X": odb_X_process,
        "odb_Y": odb_Y_process,
        "odb_Z": odb_Z_process,
        "odb_XY": odb_XY_process,
        "odb_XZ": odb_XZ_process,
        "odb_YZ": odb_YZ_process,
        "odb_XYZ": odb_XYZ_process,
        "odb_X-Y": odb_X_Y_process
    }
    
    # 执行所有处理函数
    for folder_name, processor_func in processors.items():
        # output_folder = os.path.join(output_base_dir, folder_name)
        tqdm.write(f"\n开始处理 {folder_name}...")
        processor_func(input_dir, output_base_dir)
    
    tqdm.write(f"\n所有ODB转换处理完成! 结果保存在: {output_base_dir}")

if __name__ == '__main__':
    main()