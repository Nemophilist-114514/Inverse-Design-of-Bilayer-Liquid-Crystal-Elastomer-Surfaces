import os
import csv
import pandas as pd
from tqdm import *

def X_swap_process(input_dir, output_dir):
    """处理X正负交换 - 对应X-swap.py"""
    os.makedirs(output_dir, exist_ok=True)
    
    def swap_values(row1, row2):
        row1['Direction'], row2['Direction'] = row2['Direction'], row1['Direction']
        row1['Material'], row2['Material'] = row2['Material'], row1['Material']

    def process_single_file(input_path, output_path):
        try:
            with open(input_path, 'r', newline='') as f:
                reader = csv.DictReader(f)
                rows = list(reader)
            
            x1 = [1, 2, 6, 7, 11, 12, 16, 17, 21, 22]
            x2 = [3, 4, 8, 9, 13, 14, 18, 19, 23, 24]
            
            for x1_val, x2_val in zip(x1, x2):
                swap_pairs = [
                    (1, 3), (3, 1),
                    (5, 7), (7, 5),
                    (2, 2), (4, 4),
                    (6, 6), (8, 8)
                ]
                
                for y1, y2 in swap_pairs:
                    row_x1 = next((row for row in rows if row['X'] == str(x1_val) and row['Y'] == str(y1)), None)
                    row_x2 = next((row for row in rows if row['X'] == str(x2_val) and row['Y'] == str(y2)), None)
                    
                    if row_x1 and row_x2:
                        swap_values(row_x1, row_x2)
            
            special_x = [0, 5, 10, 15, 20]
            for x in special_x:
                swap_pairs = [(1, 3), (5, 7)]
                
                for y1, y2 in swap_pairs:
                    row1 = next((row for row in rows if row['X'] == str(x) and row['Y'] == str(y1)), None)
                    row2 = next((row for row in rows if row['X'] == str(x) and row['Y'] == str(y2)), None)
                    
                    if row1 and row2:
                        swap_values(row1, row2)
            
            with open(output_path, 'w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=rows[0].keys())
                writer.writeheader()
                writer.writerows(rows)
                
        except Exception as e:
            tqdm.write(f"处理文件 {input_path} 时出错: {e}")
            raise

    for filename in tqdm(os.listdir(input_dir)):
        if filename.endswith('.csv'):
            input_path = os.path.join(input_dir, filename)
            output_filename = f"1000_{filename}"
            output_path = os.path.join(output_dir, output_filename)
            
            # tqdm.write(f"正在处理X: {filename}")
            process_single_file(input_path, output_path)

def Y_swap_process(input_dir, output_dir):
    """处理Y正负交换 - 对应Y-swap.py"""
    os.makedirs(output_dir, exist_ok=True)
    
    def swap_values(row1, row2):
        row1['Direction'], row2['Direction'] = row2['Direction'], row1['Direction']
        row1['Material'], row2['Material'] = row2['Material'], row1['Material']

    def process_single_file(input_path, output_path):
        try:
            with open(input_path, 'r', newline='') as f:
                reader = csv.DictReader(f)
                rows = list(reader)
            
            x1 = [5, 6, 7, 8, 9, 10, 11, 12, 13, 14]
            x2 = [15, 16, 17, 18, 19, 20, 21, 22, 23, 24]
            
            for x1_val, x2_val in zip(x1, x2):
                swap_pairs = [
                    (2, 4), (6, 8),
                    (4, 2), (8, 6),
                    (1, 1), (3, 3),
                    (5, 5), (7, 7)
                ]
                
                for y1, y2 in swap_pairs:
                    row_x1 = next((row for row in rows if row['X'] == str(x1_val) and row['Y'] == str(y1)), None)
                    row_x2 = next((row for row in rows if row['X'] == str(x2_val) and row['Y'] == str(y2)), None)
                    
                    if row_x1 and row_x2:
                        swap_values(row_x1, row_x2)
            
            special_x = [0, 1, 2, 3, 4]
            for x in special_x:
                swap_pairs = [(2, 4), (6, 8)]
                
                for y1, y2 in swap_pairs:
                    row1 = next((row for row in rows if row['X'] == str(x) and row['Y'] == str(y1)), None)
                    row2 = next((row for row in rows if row['X'] == str(x) and row['Y'] == str(y2)), None)
                    
                    if row1 and row2:
                        swap_values(row1, row2)
            
            with open(output_path, 'w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=rows[0].keys())
                writer.writeheader()
                writer.writerows(rows)
                
        except Exception as e:
            tqdm.write(f"处理文件 {input_path} 时出错: {e}")
            raise

    for filename in tqdm(os.listdir(input_dir)):
        if filename.endswith('.csv'):
            input_path = os.path.join(input_dir, filename)
            output_filename = f"0100_{filename}"
            output_path = os.path.join(output_dir, output_filename)
            
            # tqdm.write(f"正在处理Y: {filename}")
            process_single_file(input_path, output_path)

def Z_swap_process(input_dir, output_dir):
    """处理Z正负交换 - 对应Z-swap.py"""
    os.makedirs(output_dir, exist_ok=True)
    
    swap_pairs = {1:5, 2:6, 3:7, 4:8}

    for filename in tqdm(os.listdir(input_dir)):
        if filename.endswith('.csv'):
            input_path = os.path.join(input_dir, filename)
            output_filename = f"0010_{filename}"
            output_path = os.path.join(output_dir, output_filename)
            
            # tqdm.write(f"正在处理Z: {filename}")
            
            df = pd.read_csv(input_path)
            
            for x in df['X'].unique():
                x_rows = df[df['X'] == x].copy()
                
                for y in [1, 2, 3, 4]:
                    if y in swap_pairs:
                        swap_y = swap_pairs[y]
                        if (y in x_rows['Y'].values) and (swap_y in x_rows['Y'].values):
                            y_dir = x_rows.loc[x_rows['Y'] == y, 'Direction'].values[0]
                            y_mat = x_rows.loc[x_rows['Y'] == y, 'Material'].values[0]
                            
                            swap_dir = x_rows.loc[x_rows['Y'] == swap_y, 'Direction'].values[0]
                            swap_mat = x_rows.loc[x_rows['Y'] == swap_y, 'Material'].values[0]
                            
                            df.loc[(df['X'] == x) & (df['Y'] == y), 'Direction'] = swap_dir
                            df.loc[(df['X'] == x) & (df['Y'] == y), 'Material'] = swap_mat
                            
                            df.loc[(df['X'] == x) & (df['Y'] == swap_y), 'Direction'] = y_dir
                            df.loc[(df['X'] == x) & (df['Y'] == swap_y), 'Material'] = y_mat
            
            df.to_csv(output_path, index=False)

def XY_swap_process(input_dir, output_dir):
    """处理XY正负交换 - 对应XY-swap.py"""
    os.makedirs(output_dir, exist_ok=True)
    
    def swap_values(row1, row2):
        row1['Direction'], row2['Direction'] = row2['Direction'], row1['Direction']
        row1['Material'], row2['Material'] = row2['Material'], row1['Material']

    def process_x_direction(input_path, output_path):
        try:
            with open(input_path, 'r', newline='') as f:
                reader = csv.DictReader(f)
                rows = list(reader)
            
            x1 = [1, 2, 6, 7, 11, 12, 16, 17, 21, 22]
            x2 = [3, 4, 8, 9, 13, 14, 18, 19, 23, 24]
            
            for x1_val, x2_val in zip(x1, x2):
                swap_pairs = [
                    (1, 3), (3, 1),
                    (5, 7), (7, 5),
                    (2, 2), (4, 4),
                    (6, 6), (8, 8)
                ]
                
                for y1, y2 in swap_pairs:
                    row_x1 = next((row for row in rows if row['X'] == str(x1_val) and row['Y'] == str(y1)), None)
                    row_x2 = next((row for row in rows if row['X'] == str(x2_val) and row['Y'] == str(y2)), None)
                    
                    if row_x1 and row_x2:
                        swap_values(row_x1, row_x2)
            
            special_x = [0, 5, 10, 15, 20]
            for x in special_x:
                swap_pairs = [(1, 3), (5, 7)]
                
                for y1, y2 in swap_pairs:
                    row1 = next((row for row in rows if row['X'] == str(x) and row['Y'] == str(y1)), None)
                    row2 = next((row for row in rows if row['X'] == str(x) and row['Y'] == str(y2)), None)
                    
                    if row1 and row2:
                        swap_values(row1, row2)
            
            with open(output_path, 'w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=rows[0].keys())
                writer.writeheader()
                writer.writerows(rows)
                
        except Exception as e:
            tqdm.write(f"处理X方向变换时出错: {e}")
            raise

    def process_y_direction(input_path, output_path):
        try:
            with open(input_path, 'r', newline='') as f:
                reader = csv.DictReader(f)
                rows = list(reader)
            
            x1 = [5, 6, 7, 8, 9, 10, 11, 12, 13, 14]
            x2 = [15, 16, 17, 18, 19, 20, 21, 22, 23, 24]
            
            for x1_val, x2_val in zip(x1, x2):
                swap_pairs = [
                    (2, 4), (6, 8),
                    (4, 2), (8, 6),
                    (1, 1), (3, 3),
                    (5, 5), (7, 7)
                ]
                
                for y1, y2 in swap_pairs:
                    row_x1 = next((row for row in rows if row['X'] == str(x1_val) and row['Y'] == str(y1)), None)
                    row_x2 = next((row for row in rows if row['X'] == str(x2_val) and row['Y'] == str(y2)), None)
                    
                    if row_x1 and row_x2:
                        swap_values(row_x1, row_x2)
            
            special_x = [0, 1, 2, 3, 4]
            for x in special_x:
                swap_pairs = [(2, 4), (6, 8)]
                
                for y1, y2 in swap_pairs:
                    row1 = next((row for row in rows if row['X'] == str(x) and row['Y'] == str(y1)), None)
                    row2 = next((row for row in rows if row['X'] == str(x) and row['Y'] == str(y2)), None)
                    
                    if row1 and row2:
                        swap_values(row1, row2)
            
            with open(output_path, 'w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=rows[0].keys())
                writer.writeheader()
                writer.writerows(rows)
                
        except Exception as e:
            tqdm.write(f"处理Y方向变换时出错: {e}")
            raise

    temp_dir = os.path.join(output_dir, 'temp_x_transformed')
    os.makedirs(temp_dir, exist_ok=True)
    
    for filename in tqdm(os.listdir(input_dir)):
        if filename.endswith('.csv'):
            input_path = os.path.join(input_dir, filename)
            
            temp_output_path = os.path.join(temp_dir, f'X_{filename}')
            # tqdm.write(f"正在处理XY-X: {filename}")
            process_x_direction(input_path, temp_output_path)
            
            final_output_path = os.path.join(output_dir, f'1100_{filename}')
            # tqdm.write(f"正在处理XY-Y: {filename}")
            process_y_direction(temp_output_path, final_output_path)
    
    for temp_file in os.listdir(temp_dir):
        os.remove(os.path.join(temp_dir, temp_file))
    os.rmdir(temp_dir)

def XZ_swap_process(input_dir, output_dir):
    """处理XZ正负交换 - 对应XZ-swap-1.py"""
    os.makedirs(output_dir, exist_ok=True)
    
    def swap_values(row1, row2):
        row1['Direction'], row2['Direction'] = row2['Direction'], row1['Direction']
        row1['Material'], row2['Material'] = row2['Material'], row1['Material']

    def process_x_direction(input_path, output_path):
        try:
            with open(input_path, 'r', newline='') as f:
                reader = csv.DictReader(f)
                rows = list(reader)
            
            x1 = [1, 2, 6, 7, 11, 12, 16, 17, 21, 22]
            x2 = [3, 4, 8, 9, 13, 14, 18, 19, 23, 24]
            
            for x1_val, x2_val in zip(x1, x2):
                swap_pairs = [
                    (1, 3), (3, 1),
                    (5, 7), (7, 5),
                    (2, 2), (4, 4),
                    (6, 6), (8, 8)
                ]
                
                for y1, y2 in swap_pairs:
                    row_x1 = next((row for row in rows if row['X'] == str(x1_val) and row['Y'] == str(y1)), None)
                    row_x2 = next((row for row in rows if row['X'] == str(x2_val) and row['Y'] == str(y2)), None)
                    
                    if row_x1 and row_x2:
                        swap_values(row_x1, row_x2)
            
            special_x = [0, 5, 10, 15, 20]
            for x in special_x:
                swap_pairs = [(1, 3), (5, 7)]
                
                for y1, y2 in swap_pairs:
                    row1 = next((row for row in rows if row['X'] == str(x) and row['Y'] == str(y1)), None)
                    row2 = next((row for row in rows if row['X'] == str(x) and row['Y'] == str(y2)), None)
                    
                    if row1 and row2:
                        swap_values(row1, row2)
            
            with open(output_path, 'w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=rows[0].keys())
                writer.writeheader()
                writer.writerows(rows)
                
        except Exception as e:
            tqdm.write(f"处理X方向变换时出错: {e}")
            raise

    def process_z_direction(input_path, output_path):
        try:
            df = pd.read_csv(input_path)
            swap_pairs = {1:5, 2:6, 3:7, 4:8}
            
            for x in df['X'].unique():
                x_rows = df[df['X'] == x].copy()
                
                for y in [1, 2, 3, 4]:
                    if y in swap_pairs:
                        swap_y = swap_pairs[y]
                        if (y in x_rows['Y'].values) and (swap_y in x_rows['Y'].values):
                            y_dir = x_rows.loc[x_rows['Y'] == y, 'Direction'].values[0]
                            y_mat = x_rows.loc[x_rows['Y'] == y, 'Material'].values[0]
                            
                            swap_dir = x_rows.loc[x_rows['Y'] == swap_y, 'Direction'].values[0]
                            swap_mat = x_rows.loc[x_rows['Y'] == swap_y, 'Material'].values[0]
                            
                            df.loc[(df['X'] == x) & (df['Y'] == y), 'Direction'] = swap_dir
                            df.loc[(df['X'] == x) & (df['Y'] == y), 'Material'] = swap_mat
                            
                            df.loc[(df['X'] == x) & (df['Y'] == swap_y), 'Direction'] = y_dir
                            df.loc[(df['X'] == x) & (df['Y'] == swap_y), 'Material'] = y_mat
            
            df.to_csv(output_path, index=False)
            
        except Exception as e:
            tqdm.write(f"处理Z方向变换时出错: {e}")
            raise

    temp_dir = os.path.join(output_dir, 'temp_x_transformed')
    os.makedirs(temp_dir, exist_ok=True)
    
    for filename in tqdm(os.listdir(input_dir)):
        if filename.endswith('.csv'):
            input_path = os.path.join(input_dir, filename)
            
            temp_output_path = os.path.join(temp_dir, f'X_{filename}')
            # tqdm.write(f"正在处理XZ-X: {filename}")
            process_x_direction(input_path, temp_output_path)
            
            final_output_path = os.path.join(output_dir, f'1010_{filename}')
            # tqdm.write(f"正在处理XZ-Z: {filename}")
            process_z_direction(temp_output_path, final_output_path)
    
    for temp_file in os.listdir(temp_dir):
        os.remove(os.path.join(temp_dir, temp_file))
    os.rmdir(temp_dir)

def YZ_swap_process(input_dir, output_dir):
    """处理YZ正负交换 - 对应YZ-swap.py"""
    os.makedirs(output_dir, exist_ok=True)
    
    def swap_values(row1, row2):
        row1['Direction'], row2['Direction'] = row2['Direction'], row1['Direction']
        row1['Material'], row2['Material'] = row2['Material'], row1['Material']

    def process_y_direction(input_path, output_path):
        try:
            with open(input_path, 'r', newline='') as f:
                reader = csv.DictReader(f)
                rows = list(reader)
            
            x1 = [5, 6, 7, 8, 9, 10, 11, 12, 13, 14]
            x2 = [15, 16, 17, 18, 19, 20, 21, 22, 23, 24]
            
            for x1_val, x2_val in zip(x1, x2):
                swap_pairs = [
                    (2, 4), (6, 8),
                    (4, 2), (8, 6),
                    (1, 1), (3, 3),
                    (5, 5), (7, 7)
                ]
                
                for y1, y2 in swap_pairs:
                    row_x1 = next((row for row in rows if int(row['X']) == x1_val and int(row['Y']) == y1), None)
                    row_x2 = next((row for row in rows if int(row['X']) == x2_val and int(row['Y']) == y2), None)
                    
                    if row_x1 and row_x2:
                        swap_values(row_x1, row_x2)
            
            special_x = [0, 1, 2, 3, 4]
            for x in special_x:
                swap_pairs = [(2, 4), (6, 8)]
                
                for y1, y2 in swap_pairs:
                    row1 = next((row for row in rows if int(row['X']) == x and int(row['Y']) == y1), None)
                    row2 = next((row for row in rows if int(row['X']) == x and int(row['Y']) == y2), None)
                    
                    if row1 and row2:
                        swap_values(row1, row2)
            
            with open(output_path, 'w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=rows[0].keys())
                writer.writeheader()
                writer.writerows(rows)
                
        except Exception as e:
            tqdm.write(f"处理Y方向变换时出错: {e}")
            raise

    def process_z_direction(input_path, output_path):
        try:
            df = pd.read_csv(input_path)
            df['X'] = df['X'].astype(int)
            df['Y'] = df['Y'].astype(int)
            
            swap_pairs = {1:5, 2:6, 3:7, 4:8}
            modified_df = df.copy()
            
            for x in df['X'].unique():
                for y in [1, 2, 3, 4]:
                    if y in swap_pairs:
                        swap_y = swap_pairs[y]
                        
                        mask_y = (df['X'] == x) & (df['Y'] == y)
                        mask_swap = (df['X'] == x) & (df['Y'] == swap_y)
                        
                        if mask_y.any() and mask_swap.any():
                            y_dir = df.loc[mask_y, 'Direction'].values[0]
                            y_mat = df.loc[mask_y, 'Material'].values[0]
                            swap_dir = df.loc[mask_swap, 'Direction'].values[0]
                            swap_mat = df.loc[mask_swap, 'Material'].values[0]
                            
                            modified_df.loc[mask_y, 'Direction'] = swap_dir
                            modified_df.loc[mask_y, 'Material'] = swap_mat
                            modified_df.loc[mask_swap, 'Direction'] = y_dir
                            modified_df.loc[mask_swap, 'Material'] = y_mat
            
            modified_df.to_csv(output_path, index=False)
            
        except Exception as e:
            tqdm.write(f"处理Z方向变换时出错: {e}")
            raise

    temp_dir = os.path.join(output_dir, 'temp_y_transformed')
    os.makedirs(temp_dir, exist_ok=True)
    
    for filename in tqdm(os.listdir(input_dir)):
        if filename.endswith('.csv'):
            input_path = os.path.join(input_dir, filename)
            
            temp_output_path = os.path.join(temp_dir, f'Y_{filename}')
            # tqdm.write(f"正在处理YZ-Y: {filename}")
            process_y_direction(input_path, temp_output_path)
            
            final_output_path = os.path.join(output_dir, f'0110_{filename}')
            # tqdm.write(f"正在处理YZ-Z: {filename}")
            process_z_direction(temp_output_path, final_output_path)
    
    for temp_file in os.listdir(temp_dir):
        os.remove(os.path.join(temp_dir, temp_file))
    os.rmdir(temp_dir)

def XYZ_swap_process(input_dir, output_dir):
    """处理XYZ正负交换 - 对应XYZ-swap.py"""
    os.makedirs(output_dir, exist_ok=True)
    
    def swap_values(row1, row2):
        row1['Direction'], row2['Direction'] = row2['Direction'], row1['Direction']
        row1['Material'], row2['Material'] = row2['Material'], row1['Material']

    def x_swap_single_file(input_path, output_path):
        try:
            with open(input_path, 'r', newline='') as f:
                reader = csv.DictReader(f)
                rows = list(reader)
            
            x1 = [1, 2, 6, 7, 11, 12, 16, 17, 21, 22]
            x2 = [3, 4, 8, 9, 13, 14, 18, 19, 23, 24]
            
            for x1_val, x2_val in zip(x1, x2):
                swap_pairs = [(1, 3), (3, 1), (5, 7), (7, 5), (2, 2), (4, 4), (6, 6), (8, 8)]
                for y1, y2 in swap_pairs:
                    row_x1 = next((row for row in rows if row['X'] == str(x1_val) and row['Y'] == str(y1)), None)
                    row_x2 = next((row for row in rows if row['X'] == str(x2_val) and row['Y'] == str(y2)), None)
                    if row_x1 and row_x2:
                        swap_values(row_x1, row_x2)
            
            special_x = [0, 5, 10, 15, 20]
            for x in special_x:
                swap_pairs = [(1, 3), (5, 7)]
                for y1, y2 in swap_pairs:
                    row1 = next((row for row in rows if row['X'] == str(x) and row['Y'] == str(y1)), None)
                    row2 = next((row for row in rows if row['X'] == str(x) and row['Y'] == str(y2)), None)
                    if row1 and row2:
                        swap_values(row1, row2)
            
            with open(output_path, 'w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=rows[0].keys())
                writer.writeheader()
                writer.writerows(rows)
                
        except Exception as e:
            tqdm.write(f"X交换处理文件 {input_path} 时出错: {e}")
            raise

    def y_swap_single_file(input_path, output_path):
        try:
            with open(input_path, 'r', newline='') as f:
                reader = csv.DictReader(f)
                rows = list(reader)
            
            x1 = [5, 6, 7, 8, 9, 10, 11, 12, 13, 14]
            x2 = [15, 16, 17, 18, 19, 20, 21, 22, 23, 24]
            
            for x1_val, x2_val in zip(x1, x2):
                swap_pairs = [(2, 4), (6, 8), (4, 2), (8, 6), (1, 1), (3, 3), (5, 5), (7, 7)]
                for y1, y2 in swap_pairs:
                    row_x1 = next((row for row in rows if row['X'] == str(x1_val) and row['Y'] == str(y1)), None)
                    row_x2 = next((row for row in rows if row['X'] == str(x2_val) and row['Y'] == str(y2)), None)
                    if row_x1 and row_x2:
                        swap_values(row_x1, row_x2)
            
            special_x = [0, 1, 2, 3, 4]
            for x in special_x:
                swap_pairs = [(2, 4), (6, 8)]
                for y1, y2 in swap_pairs:
                    row1 = next((row for row in rows if row['X'] == str(x) and row['Y'] == str(y1)), None)
                    row2 = next((row for row in rows if row['X'] == str(x) and row['Y'] == str(y2)), None)
                    if row1 and row2:
                        swap_values(row1, row2)
            
            with open(output_path, 'w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=rows[0].keys())
                writer.writeheader()
                writer.writerows(rows)
                
        except Exception as e:
            tqdm.write(f"Y交换处理文件 {input_path} 时出错: {e}")
            raise

    def z_swap_single_file(input_path, output_path):
        try:
            df = pd.read_csv(input_path)
            swap_pairs = {1: 5, 2: 6, 3: 7, 4: 8}
            
            for x in df['X'].unique():
                x_rows = df[df['X'] == x].copy()
                
                for y in [1, 2, 3, 4]:
                    if y in swap_pairs:
                        swap_y = swap_pairs[y]
                        if (y in x_rows['Y'].values) and (swap_y in x_rows['Y'].values):
                            y_dir = x_rows.loc[x_rows['Y'] == y, 'Direction'].values[0]
                            y_mat = x_rows.loc[x_rows['Y'] == y, 'Material'].values[0]
                            swap_dir = x_rows.loc[x_rows['Y'] == swap_y, 'Direction'].values[0]
                            swap_mat = x_rows.loc[x_rows['Y'] == swap_y, 'Material'].values[0]
                            
                            df.loc[(df['X'] == x) & (df['Y'] == y), 'Direction'] = swap_dir
                            df.loc[(df['X'] == x) & (df['Y'] == y), 'Material'] = swap_mat
                            df.loc[(df['X'] == x) & (df['Y'] == swap_y), 'Direction'] = y_dir
                            df.loc[(df['X'] == x) & (df['Y'] == swap_y), 'Material'] = y_mat
            
            df.to_csv(output_path, index=False)
                
        except Exception as e:
            tqdm.write(f"Z交换处理文件 {input_path} 时出错: {e}")
            raise

    def process_file_sequence(input_path, output_path):
        try:
            temp_dir = os.path.join(os.path.dirname(output_path), "temp_processing")
            os.makedirs(temp_dir, exist_ok=True)
            
            temp_x_path = os.path.join(temp_dir, "X_" + os.path.basename(input_path))
            x_swap_single_file(input_path, temp_x_path)
            # tqdm.write(f"XYZ-X交换完成: {os.path.basename(input_path)}")
            
            temp_y_path = os.path.join(temp_dir, "Y_" + os.path.basename(input_path))
            y_swap_single_file(temp_x_path, temp_y_path)
            # tqdm.write(f"XYZ-Y交换完成: {os.path.basename(input_path)}")
            
            base_name = os.path.splitext(os.path.basename(input_path))[0]
            final_output = os.path.join(os.path.dirname(output_path), f"1110_{base_name}.csv")

            z_swap_single_file(temp_y_path, final_output)
            # tqdm.write(f"XYZ-Z交换完成: {os.path.basename(input_path)}")
            
            os.remove(temp_x_path)
            os.remove(temp_y_path)
            os.rmdir(temp_dir)
            
            return final_output
            
        except Exception as e:
            tqdm.write(f"处理序列失败: {e}")
            raise

    for filename in tqdm(os.listdir(input_dir)):
        if filename.endswith('.csv'):
            input_path = os.path.join(input_dir, filename)
            output_filename = f"1110_{filename}"
            output_path = os.path.join(output_dir, output_filename)
            
            # tqdm.write(f"开始处理XYZ: {filename}")
            final_output = process_file_sequence(input_path, output_path)
            # tqdm.write(f"XYZ处理完成: {os.path.basename(final_output)}")

def X_Y_swap_process(input_dir, output_dir):
    """处理X-Y正负交换 - 对应X-Y-swap.py"""
    os.makedirs(output_dir, exist_ok=True)
    
    def transform_direction(direction):
        """转换方向：3,90. ↔ 3,0."""
        if direction == "3, 90.":
            return "3, 0."
        elif direction == "3, 0.":
            return "3, 90."
        return direction

    def swap_values(row1, row2):
        """交换两个行的Direction_new和Material值"""
        row1['Direction_new'], row2['Direction_new'] = row2['Direction_new'], row1['Direction_new']
        row1['Material'], row2['Material'] = row2['Material'], row1['Material']

    def process_single_file(input_path, output_path):
        try:
            with open(input_path, 'r', newline='') as f:
                reader = csv.DictReader(f)
                rows = list(reader)
            
            # 添加Direction_new列并转换值
            for row in rows:
                row['Direction_new'] = transform_direction(row['Direction'])
            
            # 定义X1和X2组（原始值减1以匹配表格中的X）
            x1 = [1, 2, 3, 4, 7, 8, 9, 13, 14, 19]  # 原值：2,3,4,5,8,9,10,14,15,20
            x2 = [5, 10, 15, 20, 11, 16, 21, 17, 22, 23]  # 原值：6,11,16,21,12,17,22,18,23,24
            
            # 处理X1和X2组的交换
            for x1_val, x2_val in zip(x1, x2):
                # 定义交换规则
                swap_pairs = [
                    (1, 2), (2, 1),  # X1的Y=1和X2的Y=2，X1的Y=2和X2的Y=1
                    (3, 4), (4, 3),  # X1的Y=3和X2的Y=4，X1的Y=4和X2的Y=3
                    (5, 6), (6, 5),  # X1的Y=5和X2的Y=6，X1的Y=6和X2的Y=5
                    (7, 8), (8, 7)   # X1的Y=7和X2的Y=8，X1的Y=8和X2的Y=7
                ]
                
                for y1, y2 in swap_pairs:
                    # 查找对应行
                    row_x1 = next((row for row in rows if row['X'] == str(x1_val) and row['Y'] == str(y1)), None)
                    row_x2 = next((row for row in rows if row['X'] == str(x2_val) and row['Y'] == str(y2)), None)
                    
                    if row_x1 and row_x2:
                        swap_values(row_x1, row_x2)
            
            # 处理特殊X组的内部交换（原始值减1）
            special_x = [0, 6, 12, 18, 24]  # 原值：1,7,13,19,25
            for x in special_x:
                # 定义交换规则
                swap_pairs = [(1, 2), (3, 4), (5, 6), (7, 8)]
                
                for y1, y2 in swap_pairs:
                    row1 = next((row for row in rows if row['X'] == str(x) and row['Y'] == str(y1)), None)
                    row2 = next((row for row in rows if row['X'] == str(x) and row['Y'] == str(y2)), None)
                    
                    if row1 and row2:
                        swap_values(row1, row2)
            
            # 写入结果（用Direction_new替换原始Direction列）
            with open(output_path, 'w', newline='') as f:
                # 准备输出行，将Direction_new重命名为Direction
                output_rows = []
                for row in rows:
                    output_row = {
                        'Y': row['Y'],
                        'X': row['X'],
                        'Direction': row['Direction_new'],  # 使用转换后的方向
                        'Material': row['Material']
                    }
                    output_rows.append(output_row)
                
                writer = csv.DictWriter(f, fieldnames=['Y', 'X', 'Direction', 'Material'])
                writer.writeheader()
                writer.writerows(output_rows)
                    
            # tqdm.write(f"成功处理并保存: {output_path}")
            return True
                
        except Exception as e:
            tqdm.write(f"处理文件 {input_path} 时出错: {e}")
            return False

    for filename in tqdm(os.listdir(input_dir)):
        if filename.endswith('.csv'):
            input_path = os.path.join(input_dir, filename)
            output_filename = f"1102_{filename}"
            output_path = os.path.join(output_dir, output_filename)
            
            # tqdm.write(f"正在处理X-Y: {filename}")
            process_single_file(input_path, output_path)

def main():
    """主函数"""
    # 固定路径配置
    input_dir = r"/storage/d02/taoax/csv.2.2.17"
    output_base_dir = r"/storage/d02/taoax/csv.2.2.17_aug_XYZ_X_Y"
    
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
    tqdm.write("开始处理...")
    
    # 定义处理函数和对应的输出文件夹
    processors = {
        "X": X_swap_process,
        "Y": Y_swap_process,
        "Z": Z_swap_process,
        "XY": XY_swap_process,
        "XZ": XZ_swap_process,
        "YZ": YZ_swap_process,
        "XYZ": XYZ_swap_process,
        "X-Y": X_Y_swap_process
    }
    
    # 执行所有处理函数
    for folder_name, processor_func in processors.items():
        # output_folder = os.path.join(output_base_dir, folder_name)
        tqdm.write(f"\n开始处理 {folder_name}...")
        processor_func(input_dir, output_base_dir)
    
    tqdm.write(f"\n所有处理完成! 结果保存在: {output_base_dir}")

if __name__ == '__main__':
    main()