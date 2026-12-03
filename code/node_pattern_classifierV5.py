import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import Dataset, DataLoader
import pandas as pd
import numpy as np
import os
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
import matplotlib.pyplot as plt
from tqdm import *
import itertools
import time
import seaborn as sns
import torch.nn.functional as F


torch.manual_seed(42)
np.random.seed(42)


class NodePatternDataset(Dataset):
    def __init__(self, input_dir, output_dir, ref_grid_path, transform=None):
        """
        input_dir: 位移场 CSV 文件夹（每文件 4096 行）
        output_dir: 标签 CSV 文件夹
        ref_grid_path: 参考网格 CSV 路径（4096 行，含 X_Ref, Y_Ref, Z_Ref）
        transform: 额外的数据增强（作用于最终的位移场）
        """
        self.input_dir = input_dir
        self.output_dir = output_dir
        self.transform = transform

        self.input_files = sorted([f for f in os.listdir(input_dir) if f.endswith('.csv')])
        self.output_files = sorted([f for f in os.listdir(output_dir) if f.endswith('.csv')])

        # 加载参考网格
        ref_df = pd.read_csv(ref_grid_path)
        ref_coords = ref_df[['X_Initial', 'Y_Initial', 'Z_Initial']].values  # (4096, 3)
        self.ref_grid_tensor = torch.FloatTensor(ref_coords).permute(1, 0)  # (3, 4096)

        # 推断网格形状
        assert self.ref_grid_tensor.shape[1] == 4096, "Expected 4096 points"
        self.H = self.W = 64

    def __len__(self):
        return len(self.input_files)

    def __getitem__(self, idx):
        if torch.is_tensor(idx):
            idx = idx.tolist()

        # === 1. 加载位移场 ===
        input_path = os.path.join(self.input_dir, self.input_files[idx])
        input_df = pd.read_csv(input_path)

        if input_df.isnull().any().any():
            tqdm.write("error:input include nan")
            tqdm.write(f"{self.input_files[idx]}")
            exit(-1)

        # 自动兼容新旧列名
        def get_disp_col(df, base):
            return df[f"{base}_new"] if f"{base}_new" in df.columns else df[base]

        disp_x = get_disp_col(input_df, 'X_Disp_Total').values
        disp_y = get_disp_col(input_df, 'Y_Disp_Total').values
        disp_z = get_disp_col(input_df, 'Z_Disp_Total').values

        disp = torch.stack([
            torch.FloatTensor(disp_x),
            torch.FloatTensor(disp_y),
            torch.FloatTensor(disp_z)
        ], dim=0)  # shape: (3, 4096)

        # === 2. 计算绝对位置 ===
        P_def = self.ref_grid_tensor + disp  # (3, 4096)

        # === 3. 质心中心化 ===
        centroid = P_def.mean(dim=1, keepdim=True)  # (3, 1)
        P_centered = P_def - centroid  # (3, 4096)

        # === 4. 还原为中心化后的位移场 ===
        disp_centered_flat = P_centered - self.ref_grid_tensor  # (3, 4096)

        # reshape 为 (3, 64, 64)
        disp_centered = disp_centered_flat.view(3, self.H, self.W)  # (3, 64, 64)

        # === 5. 加载标签 ===
        output_path = os.path.join(self.output_dir, self.output_files[idx])
        output_df = pd.read_csv(output_path)
        y = torch.LongTensor(output_df['Pattern'].values)

        # === 6. 应用额外 transform（如归一化、旋转等）===
        if self.transform:
            disp_centered = self.transform(disp_centered)

        return disp_centered, y, self.output_files[idx]


class NodePatternClassifier(nn.Module):
    def __init__(self, input_dim=3, hidden_dim=512, num_classes=16):
        super(NodePatternClassifier, self).__init__()

        # 卷积特征提取层
        self.features = nn.Sequential(
            # Block 1: 64x64 -> 32x32
            nn.Conv2d(input_dim, 64, kernel_size=3, padding=1),
            nn.BatchNorm2d(64),
            nn.ReLU(),
            nn.Conv2d(64, 64, kernel_size=3, padding=1),
            nn.BatchNorm2d(64),
            nn.ReLU(),
            nn.MaxPool2d(kernel_size=2, stride=2),

            # Block 2: 32x32 -> 16x16
            nn.Conv2d(64, 128, kernel_size=3, padding=1),
            nn.BatchNorm2d(128),
            nn.ReLU(),
            nn.Conv2d(128, 128, kernel_size=3, padding=1),
            nn.BatchNorm2d(128),
            nn.ReLU(),
            nn.MaxPool2d(kernel_size=2, stride=2),

            # Block 3: 16x16 -> 8x8
            nn.Conv2d(128, 256, kernel_size=3, padding=1),
            nn.BatchNorm2d(256),
            nn.ReLU(),
            nn.Conv2d(256, 256, kernel_size=3, padding=1),
            nn.BatchNorm2d(256),
            nn.ReLU(),
            nn.MaxPool2d(kernel_size=2, stride=2),

            # Block 4: 8x8 -> 4x4
            nn.Conv2d(256, 512, kernel_size=3, padding=1),
            nn.BatchNorm2d(512),
            nn.ReLU(),
            nn.Conv2d(512, 512, kernel_size=3, padding=1),
            nn.BatchNorm2d(512),
            nn.ReLU(),

            # 使用自适应池化层，确保输出尺寸为 4x4
            nn.AdaptiveAvgPool2d((4, 4))
        )

        # 分类器
        self.classifier = nn.Sequential(
            nn.Dropout(0.6),  # 增加了Dropout率以防止过拟合
            nn.Linear(512 * 4 * 4, hidden_dim * 2),  # 增加了输入和输出维度
            nn.ReLU(),

            nn.Dropout(0.6),
            nn.Linear(hidden_dim * 2, hidden_dim),  # 增加了一个全连接层
            nn.ReLU(),

            nn.Linear(hidden_dim, 25 * num_classes),
            nn.Unflatten(1, (25, num_classes))  # 将输出重塑为 25 x num_classes
        )

    def forward(self, x):
        x = self.features(x)
        x = x.view(x.size(0), -1)  # 展平特征图
        x = self.classifier(x)
        return x


# 定义一个基本的残差块
class BasicBlock(nn.Module):
    expansion = 1

    def __init__(self, in_channels, out_channels, stride=1, downsample=None):
        super(BasicBlock, self).__init__()
        self.conv1 = nn.Conv2d(in_channels, out_channels, kernel_size=3, stride=stride, padding=1, bias=False)
        self.bn1 = nn.BatchNorm2d(out_channels)
        self.relu = nn.ReLU(inplace=True)
        self.conv2 = nn.Conv2d(out_channels, out_channels, kernel_size=3, stride=1, padding=1, bias=False)
        self.bn2 = nn.BatchNorm2d(out_channels)
        self.downsample = downsample

    def forward(self, x):
        identity = x
        out = self.conv1(x)
        out = self.bn1(out)
        out = self.relu(out)
        out = self.conv2(out)
        out = self.bn2(out)
        if self.downsample is not None:
            identity = self.downsample(x)
        out += identity
        out = self.relu(out)
        return out

# 定义一个瓶颈残差块
class Bottleneck(nn.Module):
    expansion = 4

    def __init__(self, in_channels, out_channels, stride=1, downsample=None):
        super(Bottleneck, self).__init__()
        self.conv1 = nn.Conv2d(in_channels, out_channels, kernel_size=1, bias=False)
        self.bn1 = nn.BatchNorm2d(out_channels)
        self.conv2 = nn.Conv2d(out_channels, out_channels, kernel_size=3, stride=stride, padding=1, bias=False)
        self.bn2 = nn.BatchNorm2d(out_channels)
        self.conv3 = nn.Conv2d(out_channels, out_channels * self.expansion, kernel_size=1, bias=False)
        self.bn3 = nn.BatchNorm2d(out_channels * self.expansion)
        self.relu = nn.ReLU(inplace=True)
        self.downsample = downsample

    def forward(self, x):
        identity = x
        out = self.conv1(x)
        out = self.bn1(out)
        out = self.relu(out)
        out = self.conv2(out)
        out = self.bn2(out)
        out = self.relu(out)
        out = self.conv3(out)
        out = self.bn3(out)
        if self.downsample is not None:
            identity = self.downsample(x)
        out += identity
        out = self.relu(out)
        return out


class ResNetNodePatternClassifier(nn.Module):
    def __init__(self, block, layers, input_dim=3, hidden_dim=512, num_classes=16):
        super(ResNetNodePatternClassifier, self).__init__()

        self.in_channels = 64
        self.num_classes = num_classes

        # 根据输入分辨率调整初始层
        # 对于 64x64 输入，我们希望减少初始的下采样率
        # 原始 ResNet: conv1(stride=2) + maxpool(stride=2) = 总共 4 倍下采样
        # 64 / 4 = 16. 这可能太小。
        self.conv1 = nn.Conv2d(input_dim, self.in_channels, kernel_size=3, stride=1, padding=1, bias=False) # 保持尺寸不变
        self.bn1 = nn.BatchNorm2d(self.in_channels)
        self.relu = nn.ReLU(inplace=True)
        self.maxpool = nn.MaxPool2d(kernel_size=2, stride=2, padding=0) # 64 -> 32
        # 经过 conv1, maxpool 后尺寸变为 32x32
        # 这样 layer1 接收 32x32
        # layer2 (stride=2): 16x16
        # layer3 (stride=2): 8x8
        # layer4 (stride=2): 4x4
        # 最终经过 AdaptiveAvgPool2d((4,4)) 后，依然是 4x4


        # ResNet的4个阶段
        self.layer1 = self._make_layer(block, 64, layers[0])
        self.layer2 = self._make_layer(block, 128, layers[1], stride=2)
        self.layer3 = self._make_layer(block, 256, layers[2], stride=2)
        self.layer4 = self._make_layer(block, 512, layers[3], stride=2)

        # 自适应平均池化，输出固定为 4x4
        self.avgpool = nn.AdaptiveAvgPool2d((4, 4))

        # 分类器
        self.classifier = nn.Sequential(
            nn.Dropout(0.6),
            nn.Linear(512 * block.expansion * 4 * 4, hidden_dim * 2),
            nn.ReLU(),

            nn.Dropout(0.6),
            nn.Linear(hidden_dim * 2, hidden_dim),
            nn.ReLU(),

            nn.Linear(hidden_dim, 25 * num_classes),
            nn.Unflatten(1, (25, num_classes))
        )

        # 权重初始化
        for m in self.modules():
            if isinstance(m, nn.Conv2d):
                nn.init.kaiming_normal_(m.weight, mode='fan_out', nonlinearity='relu')
            elif isinstance(m, nn.BatchNorm2d):
                nn.init.constant_(m.weight, 1)
                nn.init.constant_(m.bias, 0)

    # 辅助函数，用于构建残差层
    def _make_layer(self, block, out_channels, blocks, stride=1):
        downsample = None
        if stride != 1 or self.in_channels != out_channels * block.expansion:
            downsample = nn.Sequential(
                nn.Conv2d(self.in_channels, out_channels * block.expansion,
                          kernel_size=1, stride=stride, bias=False),
                nn.BatchNorm2d(out_channels * block.expansion),
            )

        layers = []
        layers.append(block(self.in_channels, out_channels, stride, downsample))
        self.in_channels = out_channels * block.expansion
        for _ in range(1, blocks):
            layers.append(block(self.in_channels, out_channels))

        return nn.Sequential(*layers)

    def forward(self, x):
        x = self.conv1(x)
        x = self.bn1(x)
        x = self.relu(x)
        x = self.maxpool(x) # MaxPool2d 仅在 `input_resolution=64` 情况下会执行下采样

        x = self.layer1(x)
        x = self.layer2(x)
        x = self.layer3(x)
        x = self.layer4(x)

        x = self.avgpool(x)
        x = x.view(x.size(0), -1)
        x = self.classifier(x)
        return x

# 训练函数
def train_model(model, train_loader, val_loader, criterion, optimizer, num_epochs=50, device='cpu', save_path=None, patience=20):
    """
    训练模型并返回训练过程中的损失和准确率，包含早停机制
    """
    model.to(device)
    train_losses = []
    val_losses = []
    train_accuracies = []
    val_accuracies = []

    best_val_acc = 0.0
    
    # --- 早停机制初始化 ---
    best_val_loss = float('inf') #用于记录最小的验证损失
    patience_counter = 0         # 用于记录连续没有提升的次数
    best_epoch = -1  # 记录最佳模型出现的 epoch
    early_stop_epoch = None  # 记录早停发生的 epoch
    # --------------------

    for epoch in range(num_epochs):
        model.train()
        running_loss = 0.0
        correct_train = 0
        total_train = 0

        # 训练阶段
        for inputs, labels, _ in tqdm(train_loader, desc=f"Epoch {epoch + 1}/{num_epochs} [Train]", leave=False):
            inputs, labels = inputs.to(device), labels.to(device)

            optimizer.zero_grad()
            outputs = model(inputs) 
            loss = criterion(outputs.view(-1, outputs.size(-1)), labels.view(-1))
            loss.backward()
            optimizer.step()

            running_loss += loss.item() * inputs.size(0)

            # tqdm.write(f'running loss:{running_loss:.4f}')
            # print(loss.item())

            _, predicted = torch.max(outputs, dim=2)
            correct_train += (predicted == labels).sum().item()
            total_train += labels.numel()

        epoch_train_loss = running_loss / len(train_loader.dataset)
        epoch_train_acc = correct_train / total_train
        train_losses.append(epoch_train_loss)
        train_accuracies.append(epoch_train_acc)

        # 验证阶段
        model.eval()
        val_loss = 0.0
        correct_val = 0
        total_val = 0
        with torch.no_grad():
            for inputs, labels, _ in tqdm(val_loader, desc=f"Epoch {epoch + 1}/{num_epochs} [Val]", leave=False):
                inputs, labels = inputs.to(device), labels.to(device)
                outputs = model(inputs)
                loss = criterion(outputs.view(-1, outputs.size(-1)), labels.view(-1))
                val_loss += loss.item() * inputs.size(0)

                _, predicted = torch.max(outputs, dim=2)
                correct_val += (predicted == labels).sum().item()
                total_val += labels.numel()

        epoch_val_loss = val_loss / len(val_loader.dataset)
        epoch_val_acc = correct_val / total_val
        val_losses.append(epoch_val_loss)
        val_accuracies.append(epoch_val_acc)

        tqdm.write(f'Epoch [{epoch + 1}/{num_epochs}] '
                   f'Train Loss: {epoch_train_loss:.4f}, Train Acc: {epoch_train_acc:.4f} | '
                   f'Val Loss: {epoch_val_loss:.4f}, Val Acc: {epoch_val_acc:.4f}')

        # 保存最佳模型 (基于准确率)
        if epoch_val_acc > best_val_acc:
            best_val_acc = epoch_val_acc
            best_epoch = epoch
            if save_path:
                torch.save(model.state_dict(), os.path.join(save_path, 'best_model.pth'))
                tqdm.write(f"→ 发现最佳准确率，已保存模型。")

        # 更新学习率
        if hasattr(optimizer, 'scheduler'):
            optimizer.scheduler.step()

        # --- 早停机制逻辑 (基于 Loss) ---
        # 如果当前验证损失小于历史最佳损失，说明模型还在优化
        if epoch_val_loss < best_val_loss:
            best_val_loss = epoch_val_loss
            patience_counter = 0 # 重置计数器
        else:
            # 如果验证损失没有下降
            patience_counter += 1
            tqdm.write(f"Early Stopping Counter: {patience_counter}/{patience}")
            
            if patience_counter >= patience:
                early_stop_epoch = epoch
                tqdm.write(f"验证集损失连续 {patience} 个 Epoch 未下降，触发早停机制。")
                break # 跳出 epoch 循环
        # ----------------------------

    # 绘制训练曲线
    plt.figure(figsize=(12, 5))
    plt.subplot(1, 2, 1)
    plt.plot(train_losses, label='Train Loss')
    plt.plot(val_losses, label='Val Loss')
    # 标注 early stopping 点
    if early_stop_epoch is not None:
        plt.subplot(1, 2, 1)
        plt.scatter(early_stop_epoch, val_losses[early_stop_epoch], marker='x')
        plt.text(early_stop_epoch, val_losses[early_stop_epoch],
                 ' Early Stop', fontsize=9)
        plt.axvline(x=early_stop_epoch, linestyle='--')

    # 标注 best model 点（用 val loss 对齐）
    if best_epoch != -1:
        plt.subplot(1, 2, 1)
        plt.scatter(best_epoch, val_losses[best_epoch], marker='o')
        plt.text(best_epoch, val_losses[best_epoch],
                 ' Best Acc', fontsize=9)
        plt.axvline(x=best_epoch, linestyle=':')
    plt.title('Loss Curve')
    plt.xlabel('Epoch')
    plt.ylabel('Loss')
    plt.legend([
        'Train Loss',
        'Val Loss',
        'Early Stop',
        'Best Model'
    ])

    plt.subplot(1, 2, 2)
    plt.plot(train_accuracies, label='Train Accuracy')
    plt.plot(val_accuracies, label='Val Accuracy')
    # Early stopping
    if early_stop_epoch is not None:
        plt.subplot(1, 2, 2)
        plt.scatter(early_stop_epoch, val_accuracies[early_stop_epoch], marker='x')
        plt.text(early_stop_epoch, val_accuracies[early_stop_epoch],
                 ' Early Stop', fontsize=9)
        plt.axvline(x=early_stop_epoch, linestyle='--')

    # Best model
    if best_epoch != -1:
        plt.subplot(1, 2, 2)
        plt.scatter(best_epoch, val_accuracies[best_epoch], marker='o')
        plt.text(best_epoch, val_accuracies[best_epoch],
                 ' Best Acc', fontsize=9)
        plt.axvline(x=best_epoch, linestyle=':')
    plt.title('Accuracy Curve')
    plt.xlabel('Epoch')
    plt.ylabel('Accuracy')
    plt.legend([
        'Train Loss',
        'Val Loss',
        'Early Stop',
        'Best Model'
    ])
    plt.tight_layout()
    if save_path:
        plt.savefig(os.path.join(save_path, 'training_curves.png'))
    plt.show()

    return train_losses, val_losses, train_accuracies, val_accuracies


# 预测函数
def evaluate_model(model, test_coordinate_dir, test_pattern_dir, device='cpu', save_pth=None, save_csv=False):
    """
    评估模型在测试集上的性能，并保存每个样本的预测结果为CSV文件。
    保存的CSV文件包含一个从0开始的ID序号列。
    """
    model.to(device)
    model.eval()

    # 创建用于保存预测结果的文件夹
    prediction_csv_dir = None
    if save_pth:
        model.load_state_dict(torch.load(save_pth, map_location=device))
        tqdm.write(f"→ 加载模型权重: {save_pth}")

        if save_csv:
            base_save_dir = os.path.dirname(save_pth)
            prediction_csv_dir = os.path.join(base_save_dir, 'predictions')
            os.makedirs(prediction_csv_dir, exist_ok=True)
            tqdm.write(f"→ 预测结果CSV将保存至: {prediction_csv_dir}")


    # 创建测试数据集
    test_dataset = NodePatternDataset(test_coordinate_dir, test_pattern_dir, r"/home/daify/surface_network/node_classifier/node_classifier/reference.csv")
    # 确保 batch_size=1 以便逐个文件处理和保存
    test_loader = DataLoader(test_dataset, batch_size=1, shuffle=False, num_workers=0)

    all_labels = []
    all_predictions = []
    inference_times = []

    with torch.no_grad():
        # 循环中接收文件名
        for inputs, labels, filenames in tqdm(test_loader, desc="Testing"):
            inputs, labels = inputs.to(device), labels.to(device)

            torch.cuda.synchronize()
            start_time = time.time()
            outputs = model(inputs)
            _, predicted = torch.max(outputs, dim=2)  # (batch=1, 25)

            torch.cuda.synchronize()
            end_time = time.time()
            elapsed_time = end_time - start_time
            inference_times.append(elapsed_time)

            # 保存预测结果到CSV文件

            if prediction_csv_dir:
                # 因为batch_size=1，filenames是一个只含一个元素的元组
                current_filename = filenames[0]
                # 将预测张量转换为NumPy数组
                prediction_values = predicted.cpu().numpy().flatten()

                # 【改动】创建DataFrame时添加从0开始的'ID'列
                prediction_df = pd.DataFrame({
                    'X': np.arange(len(prediction_values)),
                    'Pattern': prediction_values
                })

                # 构建完整的保存路径并保存
                output_csv_path = os.path.join(prediction_csv_dir, current_filename)
                prediction_df.to_csv(output_csv_path, index=False)

            all_labels.append(labels.cpu().numpy().flatten())
            all_predictions.append(predicted.cpu().numpy().flatten())

    # 合并所有批次
    all_labels = np.concatenate(all_labels)
    all_predictions = np.concatenate(all_predictions)

    inference_times = inference_times[20:]

    # 计算指标
    accuracy = accuracy_score(all_labels, all_predictions)
    inference_times = np.array(inference_times)
    report = classification_report(
        all_labels,
        all_predictions,
        digits=4,
        zero_division=0
    )
    cm = confusion_matrix(all_labels, all_predictions)

    plt.figure(figsize=(8, 5))

    plt.hist(
        inference_times,
        bins=10,
        alpha=0.7
    )
    sns.kdeplot(inference_times, color='red', label="KDE")
    plt.xlabel("Inference Time (seconds)")
    plt.ylabel("Density")
    plt.title("Inference Time Distribution")
    plt.legend()
    plt.show()


    sorted_times = np.sort(inference_times)
    cdf = np.arange(1, len(sorted_times) + 1) / len(sorted_times)

    p50 = np.percentile(inference_times, 50)
    p95 = np.percentile(inference_times, 95)
    p99 = np.percentile(inference_times, 99)

    plt.figure(figsize=(8, 5))
    plt.plot(sorted_times, cdf * 100)

    plt.axvline(p50, linestyle='--', label=f'p50={p50:.4f}s')
    plt.axvline(p95, linestyle='--', label=f'p95={p95:.4f}s')
    plt.axvline(p99, linestyle='--', label=f'p99={p99:.4f}s')

    plt.legend()
    plt.ylabel("Cumulative Percentage (%)")
    plt.xlabel("Inference Time (seconds)")
    plt.title("CDF of Inference Time")
    # plt.grid(True)

    plt.show()

    tqdm.write(f"\n=== 测试集性能 ===")
    tqdm.write(f"整体准确率: {accuracy:.4f}")
    tqdm.write(f"\n分类报告:\n{report}")

    # 绘制混淆矩阵
    plt.figure(figsize=(10, 8))
    plt.imshow(cm, interpolation='nearest', cmap=plt.cm.Blues)
    plt.title(f'Confusion Matrix, accuracy:{accuracy:.4f}')
    plt.colorbar()
    tick_marks = np.arange(len(set(all_labels)))
    plt.xticks(tick_marks, tick_marks, rotation=45)
    plt.yticks(tick_marks, tick_marks)
    plt.ylabel('True Label')
    plt.xlabel('Predicted Label')

    # 在每个格子中显示数字
    thresh = cm.max() / 2.
    for i, j in itertools.product(range(cm.shape[0]), range(cm.shape[1])):
        plt.text(j, i, format(cm[i, j], 'd'),
                 horizontalalignment="center",
                 color="white" if cm[i, j] > thresh else "black")

    plt.tight_layout()
    if save_pth:
        save_dir = os.path.dirname(save_pth)
        plt.savefig(os.path.join(save_dir, 'confusion_matrix.png'))
    plt.show()

    return accuracy, report, cm, inference_times


# 主函数
def main():
    # 配置参数
    input_dir = r'/storage/d02/daify/surface/dataset/dataset_20260419/train/coordinate'  # 训练输入文件目录（节点坐标）
    output_dir = r'/storage/d02/daify/surface/dataset/dataset_20260419/train/pattern'  # 训练输出文件目录（模式标签）
    val_input_dir = r'/storage/d02/daify/surface/dataset/dataset_20260419/val/coordinate'  # 验证输入文件目录
    val_output_dir = r'/storage/d02/daify/surface/dataset/dataset_20260419/val/pattern'  # 验证输出文件目录
    test_input_dir = r'/storage/d02/daify/surface/dataset/dataset_28000-29999/coordinate'  # 测试输入文件目录
    test_output_dir = r'/storage/d02/daify/surface/dataset/dataset_28000-29999/pattern'  # 测试输出文件目录

    batch_size = 64
    learning_rate = 0.0001
    num_epochs = 200
    hidden_dim = 2048
    num_classes = 16
    info = "空"

    folder = None
    for idx in itertools.count():
        folder = os.path.join(r"/storage/d02/daify/surface_inverse_design/test", str(idx))
        if not os.path.exists(folder):
            os.makedirs(folder)
            break

    # 检查CUDA是否可用
    device = torch.device('cuda:3' if torch.cuda.is_available() else 'cpu')
    tqdm.write(f'使用设备: {device}')

    # 创建数据集
    train_dataset = NodePatternDataset(input_dir, output_dir, r"/home/daify/surface_network/node_classifier/node_classifier/reference.csv")
    train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True, num_workers=4, prefetch_factor=1)

    val_dataset = NodePatternDataset(val_input_dir, val_output_dir, r"/home/daify/surface_network/node_classifier/node_classifier/reference.csv")
    val_loader = DataLoader(val_dataset, batch_size=batch_size, shuffle=False, num_workers=4, prefetch_factor=1)

    # 初始化模型
    # model = NodePatternClassifier(input_dim=3, hidden_dim=hidden_dim, num_classes=num_classes)

    # model = ResNetNodePatternClassifier(BasicBlock, [3, 4, 6, 3], input_dim=3, hidden_dim=hidden_dim,
    #                                     num_classes=num_classes)
    model = ResNetNodePatternClassifier(BasicBlock, [2, 2, 2, 2], input_dim=3, hidden_dim=hidden_dim,
                                        num_classes=num_classes)
    # model = ResNetNodePatternClassifier(BasicBlock, [1, 1, 1, 1], input_dim=3, hidden_dim=hidden_dim,
    #                                     num_classes=num_classes)

    # 定义损失函数和优化器
    criterion = nn.CrossEntropyLoss()
    optimizer = optim.Adam(model.parameters(), lr=learning_rate, weight_decay=1e-4)

    # 添加学习率调度器
    # scheduler = optim.lr_scheduler.StepLR(optimizer, step_size=20, gamma=0.5)
    scheduler = optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=num_epochs // 2, eta_min=learning_rate / 100)
    optimizer.scheduler = scheduler  # 绑定到 optimizer 便于 train_model 调用

    # 训练模型
    train_losses, val_losses, train_accuracies, val_accuracies = train_model(
        model, train_loader, val_loader, criterion, optimizer,
        num_epochs=num_epochs, device=device, save_path=folder
    )

    # 评估模型
    test_accuracy, test_report, test_cm, test_inference_times = evaluate_model(
        model, test_input_dir, test_output_dir,
        device=device, save_pth=os.path.join(folder, 'best_model.pth')
    )

    print("train loss : ", train_losses)
    print("val loss : ", val_losses)
    print("train acc : ", train_accuracies)
    print("val acc : ", val_accuracies)

    # 保存最终报告
    report_path = os.path.join(folder, 'test_report.txt')
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write(f"训练位移数据:{input_dir}\n")
        f.write(f"训练模式类别:{output_dir}\n")
        f.write(f"验证位移数据:{val_input_dir}\n")
        f.write(f"验证模式类别:{val_output_dir}\n")
        f.write(f"测试位移数据:{test_input_dir}\n")
        f.write(f"测试模式类别:{test_output_dir}\n")
        f.write(f"batch_size:{batch_size}\n")
        f.write(f"learning_rate:{learning_rate}\n")
        f.write(f"num_epochs:{num_epochs}\n")
        f.write(f"hidden_dim:{hidden_dim}\n")
        f.write(f"备注:{info}\n\n")
        f.write(f"测试准确率: {test_accuracy:.4f}\n\n")
        f.write("分类报告:\n")
        f.write(test_report)
        f.write("\n\n混淆矩阵:\n")
        f.write(str(test_cm))
        f.write(f"\n train loss : {train_losses} \n")
        f.write(f"val loss :  {val_losses} \n")
        f.write(f"train acc : {train_accuracies} \n")
        f.write(f"val acc : {val_accuracies} \n")
    tqdm.write(f"→ 测试报告已保存至: {report_path}")

def visualize_feature_maps(model, input_tensor, layer_idx=0, num_maps=16):
    activation = {}

    def hook_fn(module, input, output):
        activation['feat'] = output.detach()

    hook = model.features[layer_idx].register_forward_hook(hook_fn)

    model.eval()
    with torch.no_grad():
        _ = model(input_tensor)

    feat_maps = activation['feat'][0]
    fig, axes = plt.subplots(4, 4, figsize=(8,8))

    for i, ax in enumerate(axes.flat):
        if i >= num_maps:
            break

        ax.imshow(
            feat_maps[i].cpu(),
            cmap='viridis'
        )

        ax.set_title(f'Feature {i}')
        ax.axis('off')

    plt.tight_layout()
    plt.show()

    hook.remove()


def eval_trained_model():
    test_input_dir = r'/storage/d03/daify/surface_inverse_design/dataset_28000-29999/coordinate'  # 测试输入文件目录
    test_output_dir = r'/storage/d03/daify/surface_inverse_design/dataset_28000-29999/pattern'  # 测试输出文件目录

    hidden_dim = 2048
    num_classes = 16

    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    tqdm.write(f'使用设备: {device}')
    model = NodePatternClassifier(input_dim=3, hidden_dim=hidden_dim, num_classes=num_classes)

    test_accuracy, test_report, test_cm, test_inference_times = evaluate_model(
        model, test_input_dir, test_output_dir,
        device=device, save_pth=r"D:\storage\d03\daify\surface_inverse_design\test\48\best_model.pth"

    )
    time_df = pd.DataFrame({
        "inference_time": test_inference_times
    })
    time_df.to_csv(r"D:\storage\d03\daify\surface_inverse_design\test\48\inference_times_0515.csv", index=False)


def show_feature():
    hidden_dim = 2048
    num_classes = 16
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    test_input_dir = r'/storage/d03/daify/surface_inverse_design/dataset_28000-29999/coordinate'  # 测试输入文件目录
    test_output_dir = r'/storage/d03/daify/surface_inverse_design/dataset_28000-29999/pattern'  # 测试输出文件目录
    save_pth = r"D:\storage\d03\daify\surface_inverse_design\test\48\best_model.pth"
    test_dataset = NodePatternDataset(test_input_dir, test_output_dir,
                                      r"/home/daify/surface_network/node_classifier/node_classifier/reference.csv")

    model = NodePatternClassifier(input_dim=3, hidden_dim=hidden_dim, num_classes=num_classes)
    model.to(device)
    model.load_state_dict(torch.load(save_pth, map_location=device))
    sample, label, _ = test_dataset[2]

    visualize_feature_maps(
        model,
        sample.unsqueeze(0).to(device),
        layer_idx=0
    )


class GradCAM:
    """
    Grad-CAM: Gradient-weighted Class Activation Mapping
    用于可视化模型在做出预测时关注的输入区域。
    """

    def __init__(self, model, target_layer):
        self.model = model
        self.target_layer = target_layer
        self.feature_maps = None
        self.gradients = None

        # 注册钩子
        self.target_layer.register_forward_hook(self._save_feature_maps)
        # 使用 register_full_backward_hook 兼容新版 PyTorch
        self.target_layer.register_full_backward_hook(self._save_gradients)

    def _save_feature_maps(self, module, input, output):
        self.feature_maps = output.detach()

    def _save_gradients(self, module, grad_in, grad_out):
        self.gradients = grad_out[0].detach()

    def __call__(self, x, class_idx, region_idx=12):
        """
        生成 Grad-CAM 热力图

        Args:
            x (Tensor): 输入张量，形状为 (1, C, H, W)
            class_idx (int): 目标类别的索引
            region_idx (int): 目标区域的索引 (0-24)，默认为中心区域 12

        Returns:
            Tensor: Grad-CAM 热力图, 形状为 (H, W)
        """
        # 1. 前向传播
        output = self.model(x)  # (1, 25, 16)

        # 如果没有指定 class_idx，则使用预测概率最高的类别
        if class_idx is None:
            class_idx = output[0, region_idx].argmax().item()

        # 2. 获取目标得分并反向传播
        self.model.zero_grad()
        target_score = output[0, region_idx, class_idx]
        target_score.backward()

        # 3. 计算权重 (alpha)
        # self.gradients: (1, Channels, H_feat, W_feat)
        weights = torch.mean(self.gradients, dim=(2, 3), keepdim=True)  # (1, C, 1, 1)

        # 4. 计算 CAM
        # self.feature_maps: (1, Channels, H_feat, W_feat)
        cam = torch.sum(weights * self.feature_maps, dim=1).squeeze(0)  # (H_feat, W_feat)
        cam = F.relu(cam)  # 只关心有正向激活作用的特征

        # 5. 上采样到原始图像大小并归一化
        cam = F.interpolate(cam.unsqueeze(0).unsqueeze(0),
                            size=(x.shape[2], x.shape[3]),
                            mode='bilinear',
                            align_corners=False)
        cam = cam.squeeze()
        cam = (cam - cam.min()) / (cam.max() - cam.min())  # 归一化到 [0, 1]

        return cam, class_idx


# ==============================================================================
#  2. 新增：可视化分析函数
# ==============================================================================

def visualize_filters(model, layer_idx=0, num_filters=16, save_path=None):
    """
    可视化指定卷积层的卷积核权重。
    特别适用于第一个卷积层，以了解模型学习到的基础模式。
    """
    print(f"--- 正在可视化第 {layer_idx} 层 (Conv2d) 的卷积核 ---")

    # 提取指定层的权重
    try:
        weights = model.features[layer_idx].weight.data.cpu()
        # 权重形状: (out_channels, in_channels, kernel_H, kernel_W)
    except (IndexError, AttributeError):
        print(f"错误：无法在索引 {layer_idx} 处找到卷积层。请检查模型结构。")
        return

    # 由于输入是3通道（X,Y,Z位移），每个滤波器也是3通道
    # 我们可以将这3个通道视为RGB来可视化
    num_filters = min(num_filters, weights.shape[0])

    # 计算网格布局
    num_cols = 4
    num_rows = (num_filters + num_cols - 1) // num_cols

    fig, axes = plt.subplots(num_rows, num_cols, figsize=(10, 2.5 * num_rows))
    axes = axes.flatten()

    for i in range(num_filters):
        filt = weights[i]  # (in_channels, H, W) -> (3, 3, 3)

        # 归一化每个通道到 [0, 1] 以便显示
        filt_normalized = (filt - filt.min()) / (filt.max() - filt.min())

        ax = axes[i]
        ax.imshow(filt_normalized.permute(1, 2, 0))  # 转换为 (H, W, C) 格式
        ax.set_title(f'Filter {i}')
        ax.set_xticks([])
        ax.set_yticks([])

    # 隐藏多余的子图
    for j in range(num_filters, len(axes)):
        axes[j].axis('off')

    plt.suptitle(f'Convolutional Filters of Layer {layer_idx}', fontsize=16)
    plt.tight_layout(rect=[0, 0.03, 1, 0.95])
    if save_path:
        plt.savefig(os.path.join(save_path, 'filters_visualization.png'))
    plt.show()


def visualize_hierarchical_feature_maps(model, input_tensor, layer_indices, num_maps=16, save_path=None):
    """
    可视化模型不同层级输出的特征图（激活）。
    """
    print(f"--- 正在可视化层级特征图，目标层: {layer_indices} ---")

    activations = {}

    def get_activation(name):
        def hook(model, input, output):
            activations[name] = output.detach()

        return hook

    # 注册钩子
    hooks = []
    for layer_idx in layer_indices:
        try:
            layer = model.features[layer_idx]
            hooks.append(layer.register_forward_hook(get_activation(f'layer_{layer_idx}')))
        except IndexError:
            print(f"警告：索引 {layer_idx} 超出范围，已跳过。")

    # 前向传播以触发钩子
    model.eval()
    with torch.no_grad():
        _ = model(input_tensor.unsqueeze(0))

    # 移除钩子
    for hook in hooks:
        hook.remove()

    # 绘图
    for layer_idx in layer_indices:
        if f'layer_{layer_idx}' not in activations:
            continue

        feat_maps = activations[f'layer_{layer_idx}'][0]  # (Channels, H, W)
        num_maps_to_show = min(num_maps, feat_maps.shape[0])

        num_cols = 4
        num_rows = (num_maps_to_show + num_cols - 1) // num_cols

        fig, axes = plt.subplots(num_rows, num_cols, figsize=(10, 2.5 * num_rows))
        axes = axes.flatten()

        for i in range(num_maps_to_show):
            ax = axes[i]
            ax.imshow(feat_maps[i].cpu().numpy(), cmap='viridis')
            ax.set_title(f'Map {i}')
            ax.axis('off')

        for j in range(num_maps_to_show, len(axes)):
            axes[j].axis('off')

        plt.suptitle(f'Feature Maps of Layer {layer_idx}', fontsize=16)
        plt.tight_layout(rect=[0, 0.03, 1, 0.95])
        if save_path:
            plt.savefig(os.path.join(save_path, f'feature_maps_layer_{layer_idx}.png'))
        plt.show()


def run_visual_analysis():
    """
    主函数，用于加载模型并执行各种可视化分析。
    """
    # --- 配置 ---
    model_path = r"/storage/d03/daify/surface_inverse_design/test/48/best_model.pth"  # 修改为你的模型路径
    test_input_dir = r'/storage/d03/daify/surface_inverse_design/dataset_28000-29999/coordinate'
    test_output_dir = r'/storage/d03/daify/surface_inverse_design/dataset_28000-29999/pattern'
    ref_grid_path = r"/home/daify/surface_network/node_classifier/node_classifier/reference.csv"
    save_dir = r"D:\文档\曲面逆向设计\图片\样本6"  # 将可视化结果保存在模型同目录下

    if not os.path.exists(save_dir):
        os.mkdir(save_dir)

    hidden_dim = 2048
    num_classes = 16
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')

    # --- 加载模型和数据 ---
    print(f"使用设备: {device}")
    model = NodePatternClassifier(input_dim=3, hidden_dim=hidden_dim, num_classes=num_classes)
    model.load_state_dict(torch.load(model_path, map_location=device))
    model.to(device)
    model.eval()
    print("模型加载成功！")

    test_dataset = NodePatternDataset(test_input_dir, test_output_dir, ref_grid_path)
    # 随机选择一个样本进行分析
    # sample_idx = np.random.randint(0, len(test_dataset))
    sample_idx = 6
    sample_input, sample_label, sample_name = test_dataset[sample_idx]
    sample_input = sample_input.to(device)
    print(f"已选择样本: {sample_name} (索引: {sample_idx})")

    # --- 1. 卷积核响应可视化 ---
    # 通常只看第一层，因为它学习的是最基础的特征
    visualize_filters(model, layer_idx=0, num_filters=16, save_path=save_dir)

    # --- 2. 特征图层级可视化分析 ---
    # 选择不同深度的层进行观察，例如：
    # 0: 第一个卷积层
    # 6: 第一个 block 的输出
    # 11: 第二个 block 的输出
    # 16: 最后一个卷积层
    # 注意：这些索引需要根据你的 NodePatternClassifier 模型结构来确定
    print(model.features)  # 打印结构以确认索引
    hierarchical_layers = [0, 6, 11, 16]
    visualize_hierarchical_feature_maps(model, sample_input, hierarchical_layers, save_path=save_dir)

    # --- 3. Grad-CAM 分析 ---
    print("--- 正在执行 Grad-CAM 分析 ---")
    # 选择最后一个卷积层作为目标层
    target_layer_for_grad_cam = model.features[16]
    grad_cam = GradCAM(model, target_layer=target_layer_for_grad_cam)

    # 对中心区域 (region_idx=12) 进行分析
    # class_idx=None 会让 GradCAM 自动选择预测概率最高的类别
    cam, predicted_class = grad_cam(sample_input.unsqueeze(0), class_idx=None, region_idx=12)
    cam = cam.cpu().numpy()

    true_class = sample_label[12].item()
    print(f"中心区域 (Region 12) - 真实类别: {true_class}, 模型预测类别: {predicted_class}")

    # 可视化 Grad-CAM
    # 计算位移场的模长作为背景
    disp_magnitude = torch.sqrt(torch.sum(sample_input.cpu() ** 2, dim=0)).numpy()

    plt.figure(figsize=(12, 5))
    plt.subplot(1, 2, 1)
    plt.imshow(disp_magnitude, cmap='gray')
    plt.title("Input Displacement Magnitude")
    plt.axis('off')

    plt.subplot(1, 2, 2)
    plt.imshow(disp_magnitude, cmap='gray')
    plt.imshow(cam, cmap='jet', alpha=0.5)  # 将热力图叠加在背景上
    plt.title(f'Grad-CAM (True: {true_class}, Pred: {predicted_class})')
    plt.axis('off')

    plt.tight_layout()
    if save_dir:
        plt.savefig(os.path.join(save_dir, f'grad_cam_sample_{sample_idx}.png'))
    plt.show()



if __name__ == '__main__':
    # 选择要执行的操作
    main()  # 运行完整的训练和评估流程
    # eval_trained_model() # 只运行评估
    # show_feature() # 运行旧的特征图可视化

    # 新增：运行全面的可视化分析
    # run_visual_analysis()