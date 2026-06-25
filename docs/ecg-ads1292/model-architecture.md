# 模型结构细节（CNN + Transformer + DANN）

> design.md 第 8 节的展开。给出层配置、维度、损失与训练超参，作为实现蓝图（暂不含代码）。
> 输入：`[B, 2, 5000]`（batch × 2通道(I,II) × 10s@500Hz）。输出：多标签异常概率 + (训练时)域判别。

---

## 1. 总体结构

```
输入 [B, 2, 5000]
  │
  ├─► CNN Stem ───────────► 下采样 + 局部 QRS 特征
  │     [B, 64, ~625]
  │
  ├─► 残差卷积块 × N ──────► 多尺度形态特征
  │     [B, 256, ~78]
  │
  ├─► 投影 + 位置编码 ─────► 序列 [B, 78, d_model=256]
  │
  ├─► Transformer Encoder × L ► 长程节律建模
  │     [B, 78, 256]
  │
  ├─► 全局池化 (mean+max) ──► 特征向量 z [B, 512]
  │     │
  │     ├─► 任务头 ─────────► 多标签 logits [B, C]  (sigmoid)
  │     │
  │     └─► GRL → 域判别头 ─► 域 logits [B, D]   (仅训练)
```

- 主干 = CNN（局部形态）+ Transformer（长程节律），ECG 分类主流强架构
- DANN = 梯度反转层 (GRL) + 域判别器，对抗"数据集指纹"，仅训练时启用，推理移除

---

## 2. CNN Stem + 残差块

### 2.1 Stem（快速下采样）
| 层 | 配置 | 输出 |
|---|---|---|
| Conv1d | k=15, s=2, c=64, pad=7 | [B,64,2500] |
| BN + GELU | — | — |
| MaxPool1d | k=3, s=2 | [B,64,1250] |

> 大卷积核（k=15）在 500Hz 下覆盖约 30ms，适合捕捉 QRS 上升沿形态。

### 2.2 残差卷积块（ResNet1D 风格）
每个 stage 含 2~3 个残差块，stage 间步长 2 下采样、通道翻倍：

| Stage | 通道 | blocks | 下采样后长度 |
|---|---|---|---|
| 1 | 64 | 2 | 1250 |
| 2 | 128 | 2 | 625 |
| 3 | 256 | 2 | 313 |
| 4 | 256 | 2 | 157 |

单个残差块：
```
x → Conv1d(k=7,pad=3) → BN → GELU → Dropout
  → Conv1d(k=7,pad=3) → BN → (+shortcut) → GELU
```
- shortcut 在通道/步长变化时用 1×1 Conv 对齐
- Dropout 0.1~0.2

---

## 3. 序列化 + Transformer Encoder

### 3.1 投影与位置编码
- 残差输出 `[B, 256, T≈157]` → 转置为序列 `[B, T, 256]`（T 个 token，d_model=256）
- 加**可学习位置编码**或正弦位置编码
- 可选前置 `[CLS]` token 用于聚合（或用池化，见 §4）

### 3.2 Encoder 层
| 超参 | 值 |
|---|---|
| 层数 L | 4（中等规模起步，可调 6） |
| d_model | 256 |
| 注意力头数 | 8 |
| FFN 维度 | 1024（4×d_model） |
| 激活 | GELU |
| Dropout | 0.1 |
| 归一化 | Pre-LN（训练更稳） |

标准 Transformer encoder 层：MHSA → 残差+LN → FFN → 残差+LN。

---

## 4. 池化与任务头

- **全局池化**：mean-pool 与 max-pool 拼接 → `z ∈ [B, 512]`（比单一池化更鲁棒）
- **任务头**：`Linear(512→256) → GELU → Dropout → Linear(256→C)` → **sigmoid**（多标签）
- C = 目标类别数（design.md 第 4 节）

---

## 5. DANN 分支（域对抗）

### 5.1 梯度反转层 (GRL)
- 前向：恒等 `y = x`
- 反向：梯度乘 `-λ`（反转并缩放）
- 效果：主干被训练得**让域判别器无法分辨来源**，从而学跨域不变特征

### 5.2 域判别头
- 输入：池化特征 `z`（经 GRL）
- 结构：`Linear(512→256) → GELU → Dropout → Linear(256→D)`
- D = 训练数据集来源数（PTB-XL / MIT-BIH / CinC / Chapman / Georgia / Ningbo …）
- 损失：交叉熵（域分类）

### 5.3 λ 调度（关键）
训练初期主干特征未成形，过强对抗会破坏收敛 → **λ 从 0 渐增**：
```
λ(p) = 2 / (1 + exp(-γ·p)) − 1,   p = 训练进度 ∈ [0,1], γ≈10
```

---

## 6. 损失函数

```
L_total = L_task + λ · L_domain
```

### 6.1 任务损失（多标签 + 类别不平衡 + 标签缺失）
- **逐类 BCE-with-logits**；类别不平衡用 **pos_weight** 或 **Focal Loss**
- **标签缺失 mask**（dataset-processing.md §5）：某数据集未覆盖的类别不计入损失
```
L_task = Σ_c mask_c · BCE(logit_c, y_c) / Σ_c mask_c
```

### 6.2 域损失
- 交叉熵，仅对有明确来源的样本（实测微调阶段可把 ADS1292 作为额外域）

---

## 7. 训练超参（起步基线）

| 超参 | 值 |
|---|---|
| 优化器 | AdamW，weight_decay 1e-4 |
| 学习率 | 1e-3，cosine 衰减 + warmup（前 5% steps） |
| Batch | 128（按显存调） |
| Epochs | 50~100，早停（监控 val 宏平均 F1） |
| 正则 | Dropout 0.1~0.2、weight decay、数据增强（design.md 7.2） |
| 混合精度 | AMP 开启 |
| 类不平衡 | pos_weight / Focal / 重采样 |

> 采样：每个 batch **跨数据集混合**（domain-balanced sampling），避免某数据集主导，也让域判别器有效。

---

## 8. 微调（ADS1292）

- 加载多源预训练权重
- **冻结早期 CNN，仅微调高层 + 任务头**（小数据防过拟合），或全量小学习率微调
- 把 ADS1292 作为新域加入 DANN（域数 D+1），进一步对齐
- 学习率取预训练的 1/10 量级

---

## 9. 规模与演进

- 起步：上述配置约 **5~15M 参数**，云端推理无压力
- 上台阶：换 6 层 encoder / 更宽通道；或走自监督预训练（ST-MEM/CLOCS）再微调（design.md 7.4）
- 端侧需求出现时：知识蒸馏压缩为小模型
