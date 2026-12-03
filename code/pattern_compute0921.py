import csv
import os
from collections import defaultdict


def process_file(input_path, output_path):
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
    results = []
    # 添加表头
    results.append(['X', 'Pattern'])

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
def batch_process(input_dir, output_dir):
    """批量处理指定目录下的所有CSV文件"""
    # 检查输出目录是否存在，不存在则创建
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        print(f"创建输出目录: {output_dir}")

    # 遍历输入目录中的所有文件
    for filename in os.listdir(input_dir):
        # 只处理CSV文件
        if filename.endswith('.csv'):
            input_path = os.path.join(input_dir, filename)

            # 生成输出文件名，在原文件名后添加"_result"
            name, ext = os.path.splitext(filename)
            output_filename = f"{name}_pattern{ext}"
            output_path = os.path.join(output_dir, output_filename)

            # 处理文件
            # print(f"处理文件: {filename}")
            process_file(input_path, output_path)
            # print(f"结果已保存到: {output_filename}")

    print("批量处理完成!")


# 示例用法
if __name__ == "__main__":
    # 输入目录和输出目录路径
    input_directory = r"F:\surface inverse design\temp\output.4.material.02.25-69500-69999"
    output_directory = r"F:\surface inverse design\temp\output.4.pattern.02.25-69500-69999"

    # 执行批量处理
    batch_process(input_directory, output_directory)
