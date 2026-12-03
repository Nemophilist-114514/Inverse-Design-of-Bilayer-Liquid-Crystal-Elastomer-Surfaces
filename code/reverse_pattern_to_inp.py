from collections import defaultdict
import csv
import re
import os
import shutil


def load_csv_config(csv_path):
    """
    读取CSV文件并将其转换为以 (Y, X) 为键的字典
    返回结构: {(y, x): {'direction': '3, 0.', 'material': '1'}}
    """
    config_map = {}
    try:
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                # 将 CSV 中的字符串转为整数作为键，方便后续查找
                y_val = int(row['Y'])
                x_val = int(row['X'])
                config_map[(y_val, x_val)] = {
                    'direction': row['Direction'],
                    'material': row['Material']
                }
    except Exception as e:
        print(f"读取CSV失败 {csv_path}: {e}")
        return None
    return config_map


def create_replace_func_from_csv(config_map):
    """
    创建一个闭包函数，用于 re.sub 的回调。
    根据匹配到的 Y 和 X，从 config_map 中取出对应的值进行替换。
    """

    def replace_match(match):
        # 1. 解析当前模板中匹配到的位置信息
        full_text = match.group(0)

        y_val = int(match.group(2))  # 获取 Y 编号
        x_str = match.group(4)  # 获取 X 编号
        x_val = int(x_str) if x_str is not None else 0  # 处理 X 为空的情况 (对应第一个代码的逻辑)

        # 旧数据（用于被替换）
        old_direction_str = match.group(6)  # 如 "3, 0."
        old_material_id = match.group(9)  # 如 "1"

        # 2. 从 CSV 配置字典中查找目标数据
        key = (y_val, x_val)
        if key in config_map:
            new_direction = config_map[key]['direction']
            new_material = config_map[key]['material']

            # 3. 执行替换
            # 这里比较稳妥的做法是只替换数值部分，保持周围格式不变
            new_text = full_text.replace(old_direction_str, new_direction)
            new_text = new_text.replace(f"material=Material-{old_material_id}", f"material=Material-{new_material}")

            return new_text
        else:
            # 如果CSV里没这个坐标的数据，保持原样并警告
            print(f"警告: CSV中未找到坐标 Y={y_val}, X={x_val} 的数据，保持默认。")
            return full_text

    return replace_match


def csv_to_inp_batch(template_path, csv_dir, output_dir):
    """
    批量将 CSV 转换为 INP 文件
    """
    # 1. 读取模板内容
    try:
        with open(template_path, 'r', encoding='gb2312') as f:
            template_content = f.read()
    except UnicodeDecodeError:
        with open(template_path, 'r', encoding='utf-8') as f:
            template_content = f.read()

    # 2. 准备输出目录
    if not os.path.exists(output_dir):
        os.makedirs(output_dir, exist_ok=True)

    # 3. 获取所有 CSV 文件
    csv_files = [f for f in os.listdir(csv_dir) if f.lower().endswith('.csv')]
    total_files = len(csv_files)
    print(f"找到 {total_files} 个 CSV 文件，准备转换...")

    # 正则表达式 (与你提供的代码一致)
    pattern = r'(Ori-([1-8])-DiscOrient)(-)?((\d{1,2}))?\s*(\d+,\s*\d+\.)[\s\S]*?\*\s*Solid\s+Section\s*,\s*elset\s*=\s*_I([1-8])\s*,\s*orientation\s*=\s*Ori-([1-8])\s*,\s*material\s*=\s*Material-([1-2])\b'

    for i, csv_file in enumerate(csv_files, 1):
        csv_path = os.path.join(csv_dir, csv_file)

        # 根据 CSV 文件名生成对应的 INP 文件名
        base_name = os.path.splitext(csv_file)[0]
        output_inp_path = os.path.join(output_dir, f"{base_name}_restored.inp")

        # A. 加载当前 CSV 的数据
        config_map = load_csv_config(csv_path)
        if not config_map:
            continue

        # B. 创建替换函数
        replace_func = create_replace_func_from_csv(config_map)

        # C. 执行正则替换
        try:
            new_content = re.sub(pattern, replace_func, template_content, flags=re.DOTALL)

            # D. 写入新的 INP 文件
            with open(output_inp_path, 'w', encoding='gb2312') as f_out:
                f_out.write(new_content)

            print(f"[{i}/{total_files}] 已生成: {output_inp_path}")

        except Exception as e:
            print(f"处理文件 {csv_file} 时出错: {e}")

    print("所有转换任务完成！")

def generate_pattern_file(input_path, output_path):
    """
    process_pattern_file 的反函数。
    输入: 包含 X, Pattern 的 CSV 文件 (特征码)。
    输出: 包含 Y, X, Direction, Material 的原始数据 CSV 文件。
    """

    # 定义模式对应的生成规则
    # 格式: (Material, [Direction list for 4 rows])
    # 如果 Direction list 只有一个元素，表示 4 行都一样
    PATTERNS = {
        0: {'type': 'A', 'mat': 1, 'dirs': ["3, 0."] * 4},
        1: {'type': 'B', 'mat': 1, 'dirs': ["3, 90."] * 4},
        2: {'type': 'C', 'mat': 1, 'dirs': ["3, 0.", "3, 90.", "3, 0.", "3, 90."]},
        3: {'type': 'D', 'mat': 2, 'dirs': ["3, 0."] * 4}  # D模式只要材料是2即可，方向这里给默认值
    }

    output_rows = []

    try:
        with open(input_path, 'r', encoding='utf-8') as infile:
            reader = csv.DictReader(infile)

            # 检查输入文件是否包含必要的列
            if 'X' not in reader.fieldnames or 'Pattern' not in reader.fieldnames:
                raise ValueError("输入文件必须包含 'X' 和 'Pattern' 列")

            for row in reader:
                try:
                    x_val = int(row['X'])
                    pattern_val = row['Pattern']

                    # 如果 Pattern 是 'Unknown'，则跳过或按需处理
                    if pattern_val == 'Unknown':
                        continue

                    pattern_id = int(pattern_val)
                except ValueError:
                    print(f"跳过无效数据行: X={row.get('X')}, Pattern={row.get('Pattern')}")
                    continue

                # 1. 解码 Pattern (0-15) -> T 和 L 的类型索引
                # 高位是 T (整除 4), 低位是 L (对 4 取余)
                t_idx = pattern_id // 4
                l_idx = pattern_id % 4

                # 2. 生成 T组数据 (Y: 1-4)
                t_config = PATTERNS.get(t_idx)
                if t_config:
                    for i in range(4):
                        output_rows.append({
                            'Y': i + 1,  # Y 为 1, 2, 3, 4
                            'X': x_val,
                            'Direction': t_config['dirs'][i],
                            'Material': t_config['mat']
                        })

                # 3. 生成 L组数据 (Y: 5-8)
                l_config = PATTERNS.get(l_idx)
                if l_config:
                    for i in range(4):
                        output_rows.append({
                            'Y': i + 5,  # Y 为 5, 6, 7, 8
                            'X': x_val,
                            'Direction': l_config['dirs'][i],
                            'Material': l_config['mat']
                        })

    except FileNotFoundError:
        print(f"错误: 找不到文件 {input_path}")
        return

    # 写入输出文件
    headers = ['Y', 'X', 'Direction', 'Material']
    with open(output_path, 'w', newline='', encoding='utf-8') as outfile:
        writer = csv.DictWriter(outfile, fieldnames=headers)
        writer.writeheader()
        writer.writerows(output_rows)

    print(f"转换完成！文件已保存至: {output_path}")


def _extract_patterns_logic(file_path):
    """
    辅助函数：复用原函数的逻辑，从CSV中提取 {X: Pattern_ID} 字典。
    """
    data = defaultdict(list)

    # 1. 读取并按X分组
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            reader = csv.DictReader(file)
            for row in reader:
                # 兼容列名大小写或空格差异 (根据实际情况调整)
                try:
                    x = int(row['X'])
                    y = int(row['Y'])
                    direction = row['Direction'].strip().replace(" ", "")
                    material = int(row['Material'])
                    data[x].append((y, direction, material))
                except (ValueError, KeyError):
                    continue
    except FileNotFoundError:
        return None

    # 2. 计算Pattern
    patterns = {}

    for x in sorted(data.keys()):
        y_data = sorted(data[x], key=lambda item: item[0])

        # 数据完整性检查：如果每个X不够8行，视情况处理，这里假设数据完整
        if len(y_data) < 8:
            patterns[x] = 'Error:InsufficientData'
            continue

        t_group = y_data[:4]
        l_group = y_data[4:]

        # 定义内部判定函数
        def determine_type(group):
            mats = [item[2] for item in group]
            dirs = [item[1] for item in group]

            if 2 in mats:
                return 'D'
            elif all(m == 1 for m in mats):
                if all(d == "3,0." for d in dirs):
                    return 'A'
                elif all(d == "3,90." for d in dirs):
                    return 'B'
                elif (dirs[0] == "3,0." and dirs[1] == "3,90." and
                      dirs[2] == "3,0." and dirs[3] == "3,90."):
                    return 'C'
            return 'Unknown'

        t_result = determine_type(t_group)
        l_result = determine_type(l_group)

        # 计算最终数值
        mapping = {
            ('A', 'A'): 0, ('A', 'B'): 1, ('A', 'C'): 2, ('A', 'D'): 3,
            ('B', 'A'): 4, ('B', 'B'): 5, ('B', 'C'): 6, ('B', 'D'): 7,
            ('C', 'A'): 8, ('C', 'B'): 9, ('C', 'C'): 10, ('C', 'D'): 11,
            ('D', 'A'): 12, ('D', 'B'): 13, ('D', 'C'): 14, ('D', 'D'): 15
        }

        result = mapping.get((t_result, l_result), 'Unknown')
        patterns[x] = result

    return patterns

def batch_reverse_pattern_to_material(input_dir, output_dir):
    if not os.path.exists(output_dir):
        os.makedirs(output_dir, exist_ok=True)
        print(f"创建输出目录:{output_dir}")

    input_files = os.listdir(input_dir)
    for file in input_files:
        print(f"正在处理文件{file}")
        input_path = os.path.join(input_dir, file)
        output_path = os.path.join(output_dir,  "restored_" + file)
        generate_pattern_file(input_path,output_path)
        print(f"文件处理完成，保存在{output_path}")


if __name__ == "__main__":

    pattern_dir = r"D:\projects\surface inverse design data generation\1210_计算任意曲面的相对位移\V3\heart_pattern"

    material_save_dir = r"D:\projects\surface inverse design data generation\1210_计算任意曲面的相对位移\V3\heart_material"

    inp_save_dir = r"D:\projects\surface inverse design data generation\1210_计算任意曲面的相对位移\V3\heart_inp"

    template_path = r"D:\projects\surface inverse design data generation\1124_用pattern重构inp\Dquan.inp"

    batch_reverse_pattern_to_material(pattern_dir, material_save_dir)

    csv_to_inp_batch(template_path, material_save_dir, inp_save_dir)
