import re
import os
import random
import datetime
import tqdm

random.seed(str(datetime.datetime.now()))

TEMPLATE_PATH = r"D:\projects\surface inverse design data generation\1027\eval\Dquan.inp"
OUTPUT_DIR = r"F:\surface inverse design\output.1.inp.02.01-69500-69999"
TOTAL_FILES = 500
NAME_COUNT = 69500

with open(TEMPLATE_PATH, 'r', encoding='gb2312') as f:
    content = f.read()

pattern = r'(Ori-([1-8])-DiscOrient)(-)?((\d{1,2}))?\s*(\d+,\s*\d+\.)[\s\S]*?\*\s*Solid\s+Section\s*,\s*elset\s*=\s*_I([1-8])\s*,\s*orientation\s*=\s*Ori-([1-8])\s*,\s*material\s*=\s*Material-([1-2])\b'

# Y值到角度配置组的映射
Y_GROUP_MAP1 = {
    1: 0, 2: 1, 3: 0, 4: 1,
    5: 2, 6: 3, 7: 2, 8: 3
}

# Y值到材料组的映射
Y_GROUP_MAP2 = {
    1: 4, 2: 4, 3: 4, 4: 4,  # A组 (5)
    5: 5, 6: 5, 7: 5, 8: 5  # B组 (6)
}

# for match in re.finditer(pattern, content, re.MULTILINE):
#     print("匹配成功!")
#     print(f"Y-模块编号: {match.group(2)}")
#     print(f"X编号: {match.group(4)}")
#     print(f"数值: {match.group(6)}")
#     print(f"orientation编号: {match.group(8)}")
#     print(f"材料编号： {match.group(9)}")
#     print('***')


def generate_config_set():
    """生成配置时排除特定组合，并添加材料配置"""
    config = {}

    # 生成角度配置 - 为所有25个位置生成配置
    for x in range(25):
        config[x] = {}

        # 组0和组1处理
        group0 = random.choices(["3, 0", "3, 90"], weights=[2, 1])[0]
        if group0 == "3, 90":
            group1 = "3, 90"
        else:  # group0 == "3, 0"
            group1 = random.choice(["3, 0", "3, 90"])

        # 组2和组3处理
        group2 = random.choices(["3, 0", "3, 90"], weights=[2, 1])[0]
        if group2 == "3, 90":
            group3 = "3, 90"
        else:  # group2 == "3, 0"
            group3 = random.choice(["3, 0", "3, 90"])

        config[x][0] = group0
        config[x][1] = group1
        config[x][2] = group2
        config[x][3] = group3
        config[x][4] = random.choices([1, 2], weights=[3, 1])[0]  # A组材料
        config[x][5] = random.choices([1, 2], weights=[3, 1])[0]  # B组材料

    return config


def create_replace_func(config):
    def replace_match(match):
        # 获取完整匹配文本
        full_text = match.group(0)

        # 提取捕获组
        y_val = int(match.group(2))
        x_pos = match.group(4)
        if x_pos is None:
            x_pos = 0
        x_pos = int(x_pos)

        data = match.group(6)
        material = match.group(9)

        # if y_val not in Y_GROUP_MAP1:
        #     return match.group(0)

        group = Y_GROUP_MAP1[y_val]
        data_new = config[x_pos][group]

        level = Y_GROUP_MAP2[y_val]
        material_new = config[x_pos][level]

        new_text = full_text
        new_text = new_text.replace(f"{data}", f"{data_new}.")
        new_text = new_text.replace(f"material=Material-{material}", f"material=Material-{material_new}")

        return new_text
    return replace_match


for file_num in tqdm.tqdm(range(NAME_COUNT, TOTAL_FILES + NAME_COUNT)):
    config = generate_config_set()
    replace_func = create_replace_func(config)
    new_text = re.sub(pattern, replace_func, content, flags=re.DOTALL)
    output_path = os.path.join(OUTPUT_DIR, f"Dquan_{file_num:04d}.inp")
    # print(new_text)

    with open(output_path, 'w', encoding='gb2312') as f:
        f.write(new_text)
