import re
import csv
import os


def process_inp_file(input_path, output_path):
    """处理单个 INP 文件并导出数据到 CSV"""
    try:
        with open(input_path, 'r', encoding='gb2312') as f:
            content = f.read()
    except UnicodeDecodeError:
        # 尝试使用其他编码
        try:
            with open(input_path, 'r', encoding='utf-8') as f:
                content = f.read()
        except Exception as e:
            print(f"无法读取文件 {input_path}: {e}")
            return 0

    pattern = r'(Ori-([1-8])-DiscOrient)(-)?((\d{1,2}))?\s*(\d+,\s*\d+\.)[\s\S]*?\*\s*Solid\s+Section\s*,\s*elset\s*=\s*_I([1-8])\s*,\s*orientation\s*=\s*Ori-([1-8])\s*,\s*material\s*=\s*Material-([1-2])\b'

    rows = []
    for match in re.finditer(pattern, content, re.MULTILINE):
        rows.append(
            [match.group(2), match.group(4) if match.group(4) is not None else 0, match.group(6), match.group(9)])

    with open(output_path, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.writer(csvfile, delimiter=',')
        header = ['Y', 'X', 'Direction', 'Material']
        writer.writerow(header)
        writer.writerows(rows)

    return len(rows)


def batch_process_inp_files(input_dir, output_dir=None):
    """批量处理目录中的所有 INP 文件"""
    # 如果没有指定输出目录，使用输入目录的同级目录下的 csv_output 文件夹
    if output_dir is None:
        output_dir = os.path.join(os.path.dirname(input_dir), 'csv_output')

    # 确保输出目录存在
    os.makedirs(output_dir, exist_ok=True)

    # 获取所有 .inp 文件
    inp_files = [f for f in os.listdir(input_dir) if f.lower().endswith('.inp')]

    if not inp_files:
        print(f"在目录 {input_dir} 中未找到 .inp 文件")
        return

    total_files = len(inp_files)
    total_records = 0

    print(f"开始处理 {total_files} 个 INP 文件...")

    for i, filename in enumerate(inp_files, 1):
        input_path = os.path.join(input_dir, filename)
        # 生成对应的 CSV 文件名
        base_name = os.path.splitext(filename)[0]
        output_filename = f"{base_name}.csv"
        output_path = os.path.join(output_dir, output_filename)

        # 处理文件
        record_count = process_inp_file(input_path, output_path)
        total_records += record_count

        print(f"[{i}/{total_files}] 处理 {filename}，导出 {record_count} 条记录到 {output_filename}")

    print(f"处理完成！共处理 {total_files} 个文件，导出 {total_records} 条记录")
    print(f"CSV 文件保存在: {output_dir}")


if __name__ == "__main__":
    # 指定要处理的 INP 文件所在目录
    INPUT_DIR = r"F:\surface inverse design\temp\output.1.inp.02.01-69500-69999"

    # 可选：指定输出目录，默认为输入目录的同级目录下的 csv_output 文件夹
    OUTPUT_DIR = r"F:\surface inverse design\temp\output.4.material.02.25-69500-69999"

    batch_process_inp_files(INPUT_DIR, OUTPUT_DIR)