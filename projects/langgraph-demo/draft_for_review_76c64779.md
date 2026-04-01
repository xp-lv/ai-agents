# 散射体介电常数反演算法工程详细设计文档

**版本**: 2.0  
**状态**: 评审中  
**密级**: 内部公开  

---

## 1. 算法数学原理

本章节旨在为代码实现提供直接的数学依据，消除推导歧义。所有公式中的变量符号与第 2.1 节“全局数据字典”中的变量名严格对应。

### 1.1 正向模型与离散化 (Forward Model & Discretization)

正向求解器（EM Solver）用于根据假设的介电分布计算感应源。

**1.1.1 感应源计算**
在空间网格点 $\mathbf{r}_n$ 处，感应电流密度 $\mathbf{J}_{ind}$ 定义为：
$$ \mathbf{J}_{ind}(\mathbf{r}_n) = -i \omega \epsilon_0 (\epsilon_r(\mathbf{r}_n) - 1) \mathbf{E}_{total}(\mathbf{r}_n) $$
其中：
*   $\omega$: 角频率 (标量)
*   $\epsilon_0$: 真空介电常数 (标量)
*   $\epsilon_r(\mathbf{r}_n)$: 相对介电常数分布 (`permittivity_dist`)
*   $\mathbf{E}_{total}(\mathbf{r}_n)$: 总电场分布 (`electric_field_total`)

**1.1.2 玻恩近似 (Born Approximation)**
在 `born_approximation` 模式下，为降低计算复杂度，假设散射场远小于入射场，总场近似为入射场：
$$ \mathbf{E}_{total}(\mathbf{r}_n) \approx \mathbf{E}_{incident}(\mathbf{r}_n) $$
此时，`electric_field_total` 直接由输入 `electric_field_inc` 赋值，无需迭代求解积分方程。

**1.1.3 空间离散化**
积分区域 $\Omega$ 离散化为 $N_x \times N_y \times N_z$ 的网格。面积元 $dS$ 在离散求和中体现为网格体积元 $\Delta V = \Delta x \Delta y \Delta z$ 或表面网格面积 $\Delta S_{grid}$。
在计算空间傅立叶变换时，离散求和公式为：
$$ \tilde{\mathbf{J}}(\mathbf{k}_m) = \sum_{n=1}^{N} \mathbf{J}_{ind}(\mathbf{r}_n) e^{-i \mathbf{k}_m \cdot \mathbf{r}_n} \Delta V $$
代码实现中，$\Delta V$ 作为权重系数 `voxel_volume` 乘入变换结果，确保量纲一致。

### 1.2 频域变换约定 (Spectral Transform Conventions)

模块 `src/physics/spectral_transform.py` 需严格遵守以下约定：

1.  **归一化系数**: 采用非归一化 FFT，逆变换时除以 $N$。
    *   Forward: $\tilde{f}(\mathbf{k}) = \sum f(\mathbf{r}) e^{-i \mathbf{k} \cdot \mathbf{r}}$
    *   Inverse: $f(\mathbf{r}) = \frac{1}{N} \sum \tilde{f}(\mathbf{k}) e^{i \mathbf{k} \cdot \mathbf{r}}$
2.  **坐标原点**: 使用 `fftshift` 将零频分量移至数组中心，确保空间域与谱域网格一一对应。
3.  **光锥投影算子**:
    对于波矢 $\mathbf{k}$，横向投影算子 $\mathbf{P}(\mathbf{k}) = \mathbf{I} - \hat{k}\hat{k}^T$。
    为避免奇异值问题，当 $|\mathbf{k}| \to 0$ 时，设定 $\mathbf{P}(\mathbf{0}) = \mathbf{0}$。
    代码中需提取满足 $|\mathbf{k}| = \omega/c$ 的壳层数据，容差为 `k_tolerance`。

### 1.3 损失函数与梯度推导 (Loss & Gradient)

**1.3.1 损失函数**
优化目标是最小化假设感应源与观测感应源在光锥面上的横向分量差异：
$$ \mathcal{L} = \frac{1}{2} \sum_{\mathbf{k} \in \text{Cone}} \left\| \mathbf{P}(\mathbf{k}) \tilde{\mathbf{J}}_{hyp}(\mathbf{k}) - \mathbf{P}(\mathbf{k}) \tilde{\mathbf{J}}_{obs}(\mathbf{k}) \right\|^2 $$

**1.3.2 梯度计算 (伴随场法)**
损失函数对介电常数 $\epsilon_r(\mathbf{r}_n)$ 的偏导数推导如下：
$$ \frac{\partial \mathcal{L}}{\partial \epsilon_r(\mathbf{r}_n)} = \text{Re} \left\{ \mathbf{E}_{total}^*(\mathbf{r}_n) \cdot \mathbf{J}_{adjoint}(\mathbf{r}_n) \right\} \cdot (-i \omega \epsilon_0) $$
其中 $\mathbf{J}_{adjoint}(\mathbf{r}_n)$ 为伴随源，由谱域残差反变换得到：
1.  计算谱域残差：$\Delta \tilde{\mathbf{J}}(\mathbf{k}) = \mathbf{P}(\mathbf{k}) (\tilde{\mathbf{J}}_{hyp}(\mathbf{k}) - \tilde{\mathbf{J}}_{obs}(\mathbf{k}))$
2.  逆傅立叶变换至空间域：$\mathbf{J}_{adjoint}(\mathbf{r}) = \mathcal{F}^{-1} \{ \Delta \tilde{\mathbf{J}}(\mathbf{k}) \}$

此公式直接指导 `src/optimizer/permittivity_optimizer.py` 中的 `compute_gradient` 函数实现。

---

## 2. 系统详细设计

### 2.1 全局数据字典

所有变量命名遵循 Python PEP8 规范（蛇形命名法）。

| 变量名 (Variable Name) | 数学符号 | 数据类型 (Type) | 维度 (Shape) | 描述 |
| :--- | :--- | :--- | :--- | :--- |
| `permittivity_dist` | $\epsilon_r(\mathbf{r})$ | `np.complex128` | `(Nx, Ny, Nz)` | 相对介电常数分布网格 |
| `electric_field_inc` | $\mathbf{E}^i(\mathbf{r})$ | `np.complex128` | `(Nx, Ny, Nz, 3)` | 入射电场分量 (x,y,z) |
| `electric_field_total` | $\mathbf{E}(\mathbf{r})$ | `np.complex128` | `(Nx, Ny, Nz, 3)` | 计算得到的总电场 |
| `induced_current_obs` | $\mathbf{J}_{ind}^{obs}$ | `np.complex128` | `(Nx, Ny, Nz, 3)` | 观测反推的感应源 (空间域) |
| `induced_current_hyp` | $\mathbf{J}_{ind}^{hyp}$ | `np.complex128` | `(Nx, Ny, Nz, 3)` | 假设介电分布下的感应源 |
| `spectral_current_obs` | $\tilde{\mathbf{J}}_{ind}^{obs}$ | `np.complex128` | `(Nx, Ny, Nz, 3)` | 观测感应源的谱域表示 |
| `spectral_current_hyp` | $\tilde{\mathbf{J}}_{ind}^{hyp}$ | `np.complex128` | `(Nx, Ny, Nz, 3)` | 假设感应源的谱域表示 |
| `k_grid` | $\mathbf{k}$ | `np.float64` | `(Nx, Ny, Nz, 3)` | 波矢网格坐标 |
| `loss_value` | $\mathcal{L}$ | `np.float64` | `()` | 当前迭代损失标量 |
| `gradient_permittivity` | $\nabla_{\epsilon_r} \mathcal{L}$ | `np.complex128` | `(Nx, Ny, Nz)` | 介电常数梯度 |
| `config_params` | - | `dict` | - | 加载的配置参数字典 |

### 2.2 工程文件架构

遵循模块化设计，配置与代码分离。

```text
project_root/
├── config/
│   ├── simulation.yaml       # 物理仿真参数 (频率，网格大小)
│   ├── optimizer.yaml        # 优化器参数 (学习率，迭代次数)
│   └── logging.yaml          # 日志配置
├── src/
│   ├── __init__.py
│   ├── physics/
│   │   ├── __init__.py
│   │   ├── forward_solver.py # 正向求解 (ES)
│   │   └── spectral_transform.py # 频域变换与投影
│   ├── optimizer/
│   │   ├── __init__.py
│   │   └── permittivity_optimizer.py # 介电更新 (POS)
│   ├── data/
│   │   ├── __init__.py
│   │   └── data_loader.py    # 观测数据加载
│   └── utils/
│       ├── __init__.py
│       └── logger.py         # 日志封装
├── tests/
│   ├── test_spectral.py      # 频域变换单元测试
│   └── test_gradient.py      # 梯度校验单元测试
├── main.py                   # 入口脚本
└── requirements.txt
```

### 2.3 函数接口详细规格

#### 2.3.1 物理模块 (`src/physics/`)

**函数**: `compute_induced_current`
**文件**: `src/physics/forward_solver.py`
**描述**: 根据介电分布和电场计算感应源 $\mathbf{J}_{ind}$。
```python
def compute_induced_current(permittivity_dist, electric_field_total, frequency, voxel_volume):
    """
    计算感应电流密度分布。
    
    依据公式：J_ind = -i * omega * epsilon_0 * (epsilon_r - 1) * E_total
    
    Args:
        permittivity_dist (np.ndarray): 相对介电常数分布，Shape (Nx, Ny, Nz)
        electric_field_total (np.ndarray): 总电场分布，Shape (Nx, Ny, Nz, 3)
        frequency (float): 工作频率 (Hz)
        voxel_volume (float): 网格单元体积 (m^3)
        
    Returns:
        np.ndarray: 感应电流密度，Shape (Nx, Ny, Nz, 3)
        
    Raises:
        ValueError: 当输入数组形状不匹配时，记录具体 Shape 信息。
    """
    # 实现逻辑需包含形状校验与日志记录
    pass
```

**函数**: `project_light_cone`
**文件**: `src/physics/spectral_transform.py`
**描述**: 执行傅立叶变换并提取光锥面上的横向分量。
```python
def project_light_cone(spatial_data, k_grid, frequency, use_fftshift=True):
    """
    空间域到谱域变换，并应用光锥投影算子。
    
    依据公式：P(k) = I - k_hat * k_hat^T, 其中 |k| = omega/c
    
    Args:
        spatial_data (np.ndarray): 空间域数据，Shape (Nx, Ny, Nz, 3)
        k_grid (np.ndarray): 波矢网格，Shape (Nx, Ny, Nz, 3)
        frequency (float): 工作频率 (Hz)
        use_fftshift (bool): 是否执行频移，从配置文件读取默认值
        
    Returns:
        np.ndarray: 投影后的谱域数据，Shape (Nx, Ny, Nz, 3)
        
    Logs:
        INFO: 记录光锥面提取的波矢数量。
        ERROR: 当检测到奇异值 (|k|≈0) 时记录警告。
    """
    # 实现逻辑需包含归一化系数处理
    pass
```

#### 2.3.2 优化模块 (`src/optimizer/`)

**函数**: `update_permittivity`
**文件**: `src/optimizer/permittivity_optimizer.py`
**描述**: 根据梯度更新介电常数分布。
```python
def update_permittivity(current_permittivity, gradient, learning_rate, iteration):
    """
    执行梯度下降更新介电常数。
    
    依据公式：epsilon_new = epsilon_old - lr * gradient
    
    Args:
        current_permittivity (np.ndarray): 当前介电分布，Shape (Nx, Ny, Nz)
        gradient (np.ndarray): 损失函数梯度，Shape (Nx, Ny, Nz)
        learning_rate (float): 学习率超参数
        iteration (int): 当前迭代次数
        
    Returns:
        np.ndarray: 更新后的介电分布，Shape (Nx, Ny, Nz)
        
    Raises:
        ValueError: 当 learning_rate <= 0 时抛出异常。
    """
    # 实现逻辑需包含边界约束 (如 epsilon_r >= 1)
    pass
```

**函数**: `compute_gradient`
**文件**: `src/optimizer/permittivity_optimizer.py`
**描述**: 计算损失函数对介电常数的梯度。
```python
def compute_gradient(electric_field_total, adjoint_source, frequency):
    """
    利用伴随场法计算梯度。
    
    依据公式：grad = Re{ E_total* · J_adjoint } * (-i * omega * epsilon_0)
    
    Args:
        electric_field_total (np.ndarray): 正向计算的全场，Shape (Nx, Ny, Nz, 3)
        adjoint_source (np.ndarray): 伴随源场，Shape (Nx, Ny, Nz, 3)
        frequency (float): 工作频率 (Hz)
        
    Returns:
        np.ndarray: 梯度分布，Shape (Nx, Ny, Nz)
    """
    pass
```

### 2.4 状态管理

优化过程的状态需持久化或内存管理，以便断点续训或监控。

1.  **优化状态对象 (`OptimizerState`)**:
    *   `current_iteration`: int, 当前迭代步数。
    *   `loss_history`: list[float], 记录每一步的 `loss_value`。
    *   `best_permittivity`: np.ndarray, 记录历史最优解。
    *   `convergence_flag`: bool, 是否满足收敛条件。
2.  **收敛判据**:
    *   相对损失变化率：$|\mathcal{L}_{t} - \mathcal{L}_{t-1}| / \mathcal{L}_{t-1} < \text{tolerance}$。
    *   最大迭代次数：`current_iteration` >= `max_iterations`。
3.  **检查点机制**:
    *   每 `checkpoint_interval` 次迭代，将 `OptimizerState` 及 `permittivity_dist` 序列化保存至 `./checkpoints/`。

### 2.5 配置管理

所有魔法数字（Magic Numbers）必须外置至 `config/` 目录，禁止硬编码。

1.  **配置文件结构 (`config/simulation.yaml`)**:
    ```yaml
    physics:
      frequency: 2.4e9        # Hz
      epsilon_0: 8.854e-12    # F/m
      use_born_approximation: true
      voxel_size: 0.01        # m
    spectral:
      use_fftshift: true
      k_tolerance: 1e-6       # 光锥匹配容差
    optimizer:
      learning_rate: 0.01
      max_iterations: 1000
      convergence_tolerance: 1e-4
    logging:
      level: INFO
      file_path: logs/run.log
    ```
2.  **加载机制**:
    *   使用 `pyyaml` 库加载。
    *   在 `main.py` 启动时一次性加载，并通过依赖注入传递给各模块。
    *   代码中通过 `config_params['physics']['frequency']` 访问。

---

## 3. 测试用例设计

依据规范 7 测试规范，设计以下核心单元测试。

### 3.1 频域变换一致性测试 (`test_spectral.py`)
*   **用例名称**: `test_fft_roundtrip`
*   **目的**: 验证傅立叶变换与逆变换的数值一致性。
*   **步骤**:
    1.  生成随机复数场 `field_random` (Shape: 10x10x10x3)。
    2.  执行 `project_light_cone` (Forward)。
    3.  执行逆变换 (Inverse)。
    4.  计算 `np.allclose(original, recovered, atol=1e-6)`。
*   **预期**: 返回 `True`，误差在浮点数精度范围内。

### 3.2 投影算子奇异性测试 (`test_spectral.py`)
*   **用例名称**: `test_projection_singularities`
*   **目的**: 验证 $|\mathbf{k}| \approx 0$ 时的处理逻辑。
*   **步骤**:
    1.  构造包含零频分量的 `k_grid`。
    2.  输入全 1 张量。
    3.  检查输出在零频位置的值。
*   **预期**: 零频位置输出为 0，无 `NaN` 或 `Inf` 产生，日志记录警告。

### 3.3 梯度校验测试 (`test_gradient.py`)
*   **用例名称**: `test_gradient_check`
*   **目的**: 验证伴随法计算的梯度与有限差分法近似梯度的一致性。
*   **步骤**:
    1.  选取单点 $\epsilon_r(\mathbf{r}_0)$。
    2.  计算解析梯度 $g_{analytic}$ (伴随法)。
    3.  计算数值梯度 $g_{numeric} \approx (\mathcal{L}(\epsilon+\delta) - \mathcal{L}(\epsilon-\delta)) / 2\delta$。
    4.  比较相对误差。
*   **预期**: 相对误差 $< 1\%$。

### 3.4 异常处理测试 (`test_optimizer.py`)
*   **用例名称**: `test_shape_mismatch_exception`
*   **目的**: 验证维度不匹配时的错误信息规范性。
*   **步骤**:
    1.  传入 Shape 不匹配的 `permittivity` 和 `electric_field` 给 `compute_induced_current`。
    2.  捕获 `ValueError`。
*   **预期**: 异常信息包含 `Expected shape ... got ...` 具体数值。

---

**文档结束**

---
## 💻 代码师评估意见

【结论】: 不可以实现

【优点】:
1.  **数学原理清晰**：第 1 章提供了明确的公式推导，包括正向模型、频域变换约定、损失函数及梯度推导，消除了算法核心的数学歧义。
2.  **数据定义规范**：2.1 节“全局数据字典”详细定义了变量名、数据类型、维度（Shape）和物理含义，有利于统一代码中的数组操作。
3.  **工程结构合理**：2.2 节文件架构清晰，模块化设计（physics, optimizer, data, utils）符合 Python 工程最佳实践；2.5 节配置管理方案具体，避免了硬编码。
4.  **测试设计完善**：第 3 章涵盖了数值一致性、奇异性、梯度校验和异常处理，为代码质量提供了明确的验收标准。
5.  **接口文档化意识强**：2.3 节提供了函数签名的详细规格（Args, Returns, Raises），包含 docstring 风格的描述。

【问题】:
1.  **缺失关键逆变换接口**：
    *   1.3.2 节梯度计算明确指出需要“逆傅立叶变换至空间域”得到伴随源 `adjoint_source`。
    *   2.3.1 节仅定义了正向变换 `project_light_cone`，**未定义逆变换函数接口**（如 `inverse_spectral_transform`）。 coder 无法得知逆变换是否也需要 `fftshift`、归一化系数如何处理、是否涉及光锥掩膜的反操作，这会导致正逆变换不匹配，物理结果错误。
2.  **波矢网格（K-grid）生成逻辑缺失**：
    *   2.1 节数据字典中有 `k_grid`，2.3.1 节函数需要输入 `k_grid`。
    *   文档**未提供 `k_grid` 的生成函数或计算公式**。FFT 后的频率坐标与 `voxel_size`、`Nx, Ny, Nz` 及 `fftshift` 紧密相关。若代码实现者自行猜测公式（如 $2\pi/L$ 还是 $1/L$，坐标原点偏移），会导致光锥投影位置错误，算法无法收敛。
3.  **非玻恩近似（Full-wave）逻辑空白**：
    *   1.1.2 节仅说明了 `born_approximation` 模式下 `electric_field_total` 的取值。
    *   若配置 `use_born_approximation: false`，文档**未说明如何求解全波正向问题**（即如何由 `permittivity_dist` 和 `electric_field_inc` 计算 `electric_field_total`）。这通常涉及积分方程求解（如 CG-FFT），缺失此逻辑会导致代码在非玻恩模式下无法运行。
4.  **数据加载接口缺失**：
    *   2.1 节定义了 `induced_current_obs`，2.2 节有 `data_loader.py`。
    *   但 2.3 节**未定义数据加载函数的接口**（输入路径、文件格式、返回格式）。代码无法知道如何获取观测数据，导致主流程无法启动。
5.  **主控流程（Main Loop）未定义**：
    *   文档分散定义了各个模块函数，但**缺少主程序 `main.py` 的执行流程图或伪代码**。
    *   例如：`compute_gradient` 需要的 `adjoint_source` 是在循环内即时计算的，还是预计算的？`loss_value` 由谁计算（无 `compute_loss` 函数接口）？收敛判断由谁触发？这些控制逻辑缺失会导致模块集成困难。
6.  **物理常数定义不全**：
    *   1.2 节光锥投影用到 $|\mathbf{k}| = \omega/c$。2.5 节配置文件中定义了 `epsilon_0`，但**未定义光速 `c` 或磁导率 `mu_0`**。虽然可由 $\epsilon_0$ 推导，但工程上应显式配置以避免精度或理解偏差。
7.  **损失函数接口缺失**：
    *   1.3.1 节定义了损失函数公式，2.4 节提到记录 `loss_value`，但 2.3 节**未定义 `compute_loss` 函数接口**。优化器如何获取损失值以判断收敛？

【建议】:
1.  **补充频域逆变换接口**：在 `src/physics/spectral_transform.py` 中增加 `inverse_spectral_transform` 函数规格，明确归一化系数（$1/N$）、`ifftshift` 的使用以及与正向变换的配对关系。
2.  **增加网格生成工具函数**：在 `src/physics/` 或 `src/utils/` 中增加 `generate_k_grid(voxel_size, shape, frequency)` 函数规格，给出具体的离散频率坐标计算公式，确保与 FFT 输出顺序严格对应。
3.  **明确全波求解策略**：若支持非玻恩近似，需补充正向求解器（Forward Solver）的详细设计（如迭代求解积分方程的伪代码）；若仅支持玻恩近似，应在配置中锁定该选项或在文档中注明“当前版本仅支持玻恩近似”。
4.  **完善数据加载接口**：在 `src/data/data_loader.py` 中定义 `load_observed_data` 函数，明确输入文件格式（如 `.npy`, `.mat`）、数据预处理步骤及返回数据的 Shape 校验。
5.  **添加主流程伪代码**：在 2.4 节或新增章节中，提供 `main.py` 的优化循环伪代码，明确各模块函数的调用顺序、数据传递流向及收敛判断逻辑。
6.  **补充损失函数接口**：增加 `compute_loss(spectral_current_hyp, spectral_current_obs, k_grid, frequency)` 函数规格，以便优化器调用。
7.  **完善配置项**：在 `config/simulation.yaml` 示例中显式添加 `speed_of_light` 或 `mu_0`，并在代码中通过常量类统一管理物理常数。
