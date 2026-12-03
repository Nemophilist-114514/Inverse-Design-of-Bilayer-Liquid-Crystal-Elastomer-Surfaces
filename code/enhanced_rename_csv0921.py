import os
import re


def process_associated_files(associated_dir, numbers):
    """处理关联目录中包含相同数字的文件"""
    if not os.path.isdir(associated_dir):
        print(f"警告: 关联目录 '{associated_dir}' 不存在")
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
                        print(f"警告: 关联目录中 '{new_filename}' 已存在，跳过 '{filename}'")
                    else:
                        os.rename(file_path, new_path)
                        print(f"已重命名关联文件: {filename} -> {new_filename}")
                return True  # 找到并处理了关联文件
    return False  # 未找到关联文件

def rename_csv_files(target_directory, associated_directory):
    """
    批量重命名指定目录下的CSV文件，同时处理关联目录中的文件
    
    参数:
        target_directory: 包含要处理的CSV文件的目录路径
        associated_directory: 要检查的关联文件目录路径
    """
    # 检查目标目录是否存在
    if not os.path.isdir(target_directory):
        print(f"错误: 目标目录 '{target_directory}' 不存在")
        return
    
    # 获取目录中的所有CSV文件并处理
    csv_files = [f for f in os.listdir(target_directory) if f.endswith('.csv') and os.path.isfile(os.path.join(target_directory, f))]
    
    for filename in csv_files:
        # 提取文件名中的所有数字
        numbers = re.findall(r'\d+', filename)
        
        if numbers:
            # 检查关联目录中是否有包含相同数字的文件
            has_associated = process_associated_files(associated_directory, numbers)
            
            if has_associated:
                # 关联文件存在，重命名当前CSV文件
                new_filename = ''.join(numbers) + '.csv'
                old_path = os.path.join(target_directory, filename)
                new_path = os.path.join(target_directory, new_filename)
                
                if old_path != new_path:
                    if os.path.exists(new_path):
                        print(f"警告: 目标目录中 '{new_filename}' 已存在，跳过 '{filename}'")
                    else:
                        os.rename(old_path, new_path)
                        print(f"已重命名目标文件: {filename} -> {new_filename}")
            else:
                # 关联文件不存在，删除当前CSV文件
                file_path = os.path.join(target_directory, filename)
                os.remove(file_path)
                print(f"未找到关联文件，已删除: {filename}")
        else:
            print(f"警告: 文件 '{filename}' 中未找到数字，不进行处理")

if __name__ == "__main__":
    # 请将此处替换为实际目录路径
    target_dir = r"D:\projects\surface inverse design data generation\0921\pattern"       # 要处理的CSV文件目录
    associated_dir = r"D:\projects\surface inverse design data generation\0921\diff_csv"  # 要检查的关联文件目录
    
    # 执行重命名操作
    rename_csv_files(target_dir, associated_dir)
    print("处理操作完成")
    