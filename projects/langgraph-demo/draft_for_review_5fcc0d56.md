# 散射体介电常数反演算法详细设计文档

| 文档版本 | 修改日期 | 修改人 | 备注 |
| :--- | :--- | :--- | :--- |
| v1.0.0 | 2023-10-27 | 算法架构组 | 初始版本，依据 PM 需求简报与物理算法描述编写 |

## 2.1 全局数据字典

本章节定义算法全局使用的核心物理量、配置参数及常量。所有变量命名遵循 Python `snake_case` 规范，物理常量遵循 `UPPER_CASE` 规范。数组形状（Shape）中 `N` 代表网格数量，`3` 代表矢量分量 $(x, y, z)$。

| 变量名 (Variable Name) | 符号 (Symbol) | 类型 (Type) | 形状 (Shape) | 物理含义与单位 | 备注 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `PERMEABILITY_VACUUM` | $\mu_0$ | `float` | `()` | 真空磁导率，$4\pi \times 10^{-7} \, \text{H/m}$ | 全局物理常量 |
| `SPEED_OF_LIGHT` | $c$ | `float` | `()` | 真空光速，$299792458 \, \text{m/s}$ | 全局物理常量 |
| `angular_frequency` | $\omega$ | `float` | `()` | 角频率，$\text{rad/s}$ | 配置加载 |
| `electric_field_incident` | $\mathbf{E^i}$ | `np.ndarray` | `(Nx, Ny, Nz, 3)` | 入射电场分布，复数 `complex128`，$\text{V/m}$ | 空间域 |
| `permittivity_relative_hyp` | $\epsilon_r^{hyp}$ | `np.ndarray` | `(Nx, Ny, Nz)` | 假设相对介电常数分布，`float64` 或 `complex128` | 空间域，无损耗为 float |
| `electric_field_total` | $\mathbf{E}$ | `np.ndarray` | `(Nx, Ny, Nz, 3)` | 全场电场分布，复数 `complex128`，$\text{V/m}$ | 空间域 |
| `current_density_induced` | $\mathbf{J}_{ind}$ | `np.ndarray` | `(Nx, Ny, Nz, 3)` | 感应电流密度，复数 `complex128`，$\text{A/m}^2$ | 空间域，$\mathbf{J} = -i\omega(\epsilon_r-1)\epsilon_0\mathbf{E}$ |
| `wave_vector_grid` | $\mathbf{k}$ | `np.ndarray` | `(Nkx, Nky, Nkz, 3)` | 波矢网格，复数 `complex128`，$\text{rad/m}$ | 谱域 |
| `current_spectrum_obs` | $\mathbf{\tilde{J}}_{ind}^{obs}$ | `np.ndarray` | `(Nkx, Nky, Nkz, 3)` | 观测感应源谱，复数 `complex128` | 谱域 |
| `current_spectrum_hyp` | $\mathbf{\tilde{J}}_{ind}^{hyp}$ | `np.ndarray` | `(Nkx, Nky, Nkz, 3)` | 假设感应源谱，复数 `complex128` | 谱域 |
| `light_cone_mask` | $M_{lc}$ | `np.ndarray` | `(Nkx, Nky, Nkz)` | 光锥掩码，布尔 `bool` | 满足 $|\mathbf{k}|=\omega/c$ 的位置为 True |
| `projection_operator` | $[\overline{\overline{I}}-\hat{k}\hat{k}]$ | `np.ndarray` | `(Nkx, Nky, Nkz, 3, 3)` | 横向投影算子，复数 `complex128` | 谱域张量 |
| `loss_value` | $\mathcal{L}$ | `float` | `()` | 当前迭代损失值，`float64` | 优化状态 |
| `convergence_flag` | - | `bool` | `()` | 收敛标志，`bool` | 优化状态 |

## 2.2 工程文件架构

依据规范 3.0 文件组织与 6.3 模块拆分，工程目录结构如下。禁止单一文件实现所有逻辑，必须严格解耦。

```text
project_root/
├── config/
│   ├── physics_config.yaml       # 物理模型与算法超参数配置 (规范 6.2)
│   ├── data_config.yaml          # 数据路径与 IO 配置
│   └── log_config.yaml           # 日志级别与输出路径配置
├── src/
│   ├── __init__.py
│   ├── solver/
│   │   ├── __init__.py
│   │   └── forward_em_solver.py  # 正向求解模块 (ES)
│   ├── optimizer/
│   │   ├── __init__.py
│   │   └── permittivity_optimizer.py # 反演优化模块 (POS)
│   ├── physics/
│   │   ├── __init__.py
│   │   ├── spectral_transform.py # 傅立叶变换与光锥处理
│   │   └── vector_operators.py   # 矢量算子 (投影算子等)
│   ├── data/
│   │   ├── __init__.py
│   │   └── field_io.py           # 场数据读写
│   └── utils/
│       ├── __init__.py
│       └── logger.py             # 统一日志接口 (规范 5.4)
├── test/
│   ├── test_spectral_transform.py # 谱变换测试 (规范 7)
│   └── test_vector_operators.py   # 矢量算子测试
├── logs/                          # 运行时日志存储
├── main.py                        # 程序入口
└── requirements.txt
```

**模块职责说明：**
1.  **`src/solver/`**: 封装电磁正演引擎，提供 `model_type` 接口以支持后续扩展（如 FDTD, FEM）。
2.  **`src/optimizer/`**: 封装迭代优化逻辑，超参数完全依赖 `config/` 文件。
3.  **`src/physics/`**: 纯数学物理计算，无状态，便于单元测试覆盖。
4.  **`src/data/`**: 负责二进制/文本场数据读写，隔离 IO 细节。
5.  **`config/`**: 所有魔法数字（Magic Numbers）必须在此定义，代码中禁止硬编码。

## 2.3 函数接口详细规格

本章节定义核心函数的输入输出规格、类型提示（Type Hints）及异常处理。所有函数必须包含文档字符串（Docstring）。

### 2.3.1 正向求解模块 (`src/solver/forward_em_solver.py`)

```python
def solve_forward_em(
    electric_field_incident: np.ndarray,
    permittivity_relative_hyp: np.ndarray,
    model_type: str = "born_approximation"
) -> Tuple[np.ndarray, np.ndarray]:
    """
    电磁正演求解器 (EM Solver, ES)。
    
    物理逻辑：
    基于输入入射场 $\mathbf{E^i}$ 和假设介电分布 $\epsilon_r^{hyp}$，计算全场 $\mathbf{E}_{hyp}$ 
    及感应源 $\mathbf{J}^{hyp}_{ind}$。
    公式：$\mathbf{J}_{ind}(\mathbf{r}) = -i\omega(\epsilon_r(\mathbf{r})-1)\epsilon_0\mathbf{E}(\mathbf{r})$
    
    参数:
        electric_field_incident (np.ndarray): 入射场，shape=(Nx, Ny, Nz, 3), dtype=complex128。
        permittivity_relative_hyp (np.ndarray): 假设介电常数，shape=(Nx, Ny, Nz), dtype=float64。
        model_type (str): 正演模型类型，预留接口 (规范 6.1)。
        
    返回:
        Tuple[np.ndarray, np.ndarray]: (electric_field_total, current_density_induced)
            - electric_field_total: 全场分布，shape=(Nx, Ny, Nz, 3), dtype=complex128。
            - current_density_induced: 感应源分布，shape=(Nx, Ny, Nz, 3), dtype=complex128。
            
    异常:
        ValueError: 当输入数组维度不匹配或形状不符合 (Nx, Ny, Nz, 3) 时抛出。
        
    日志:
        调用 utils.logger 记录求解开始与结束状态，禁止使用 print。
    """
    pass
```

### 2.3.2 物理计算工具模块 (`src/physics/spectral_transform.py`)

```python
def compute_observed_spectrum(
    electric_field_obs_surf: np.ndarray,
    magnetic_field_obs_surf: np.ndarray,
    wave_vector_grid: np.ndarray,
    surface_normal: np.ndarray
) -> np.ndarray:
    """
    基于闭合曲面测量值计算感应源谱的光锥横向分量。
    
    物理逻辑：
    实现核心物理公式：
    $$ \boxed{-i\omega\mu_0[\overline{ \overline{I}}-\hat k \hat k]\mathbf {\tilde{J}}_{ind}^{obs}(\mathbf k) =\iint\limits_{\Omega} e^{-i\mathbf{k}\mathbf r} \hat{n} \cdot \bigg\{ i\omega\mu_0\left[ I - \hat k \hat k  \right] \times \mathbf {H}^s_{obs}(\mathbf r)  - \mathbf {E}^s_{obs}(\mathbf r) \times \left[i\mathbf k \times   \overline {\overline I}\right]  \bigg\} \, dS} $$
    仅返回光锥 $|\mathbf{k}|=\omega/c$ 上的横向分量。
    
    参数:
        electric_field_obs_surf (np.ndarray): 曲面散射电场，shape=(N_surf, 3), dtype=complex128。
        magnetic_field_obs_surf (np.ndarray): 曲面散射磁场，shape=(N_surf, 3), dtype=complex128。
        wave_vector_grid (np.ndarray): 谱域波矢，shape=(Nkx, Nky, Nkz, 3), dtype=complex128。
        surface_normal (np.ndarray): 曲面法向量，shape=(N_surf, 3), dtype=float64。
        
    返回:
        np.ndarray: 光锥横向感应源谱，shape=(Nkx, Nky, Nkz, 3), dtype=complex128。
                   非光锥位置值为 0。
                   
    异常:
        DimensionError: 当曲面数据点数与法向量不匹配时抛出，包含具体 shape 信息。
    """
    pass
```

### 2.3.3 物理计算工具模块 (`src/physics/vector_operators.py`)

```python
def get_transverse_projection_operator(
    wave_vector_grid: np.ndarray
) -> np.ndarray:
    """
    计算横向投影算子 $[\overline{ \overline{I}}-\hat k \hat k]$。
    
    参数:
        wave_vector_grid (np.ndarray): 波矢网格，shape=(Nkx, Nky, Nkz, 3)。
        
    返回:
        np.ndarray: 投影张量，shape=(Nkx, Nky, Nkz, 3, 3), dtype=complex128。
    """
    pass
```

### 2.3.4 反演优化模块 (`src/optimizer/permittivity_optimizer.py`)

```python
def update_permittivity(
    permittivity_current: np.ndarray,
    spectrum_obs: np.ndarray,
    spectrum_hyp: np.ndarray,
    config: dict
) -> Tuple[np.ndarray, bool, float]:
    """
    介电调整算法 (Permittivity Optimization Solver, POS)。
    
    物理逻辑：
    对比观测谱与假设谱的差异，利用优化算法（如梯度下降）更新 $\epsilon_r^{hyp}$。
    超参数（学习率、迭代次数）从 config 读取，禁止硬编码。
    
    参数:
        permittivity_current (np.ndarray): 当前介电分布，shape=(Nx, Ny, Nz)。
        spectrum_obs (np.ndarray): 观测感应源谱，shape=(Nkx, Nky, Nkz, 3)。
        spectrum_hyp (np.ndarray): 假设感应源谱，shape=(Nkx, Nky, Nkz, 3)。
        config (dict): 优化器配置字典 (learning_rate, max_iterations, tolerance)。
        
    返回:
        Tuple[np.ndarray, bool, float]: (permittivity_new, convergence_flag, loss_value)
            - permittivity_new: 更新后的介电分布。
            - convergence_flag: 是否达到收敛条件。
            - loss_value: 当前谱差异损失 $\|\mathbf{\tilde{J}}^{obs} - \mathbf{\tilde{J}}^{hyp}\|^2$。
            
    异常:
        ValueError: 当谱数据形状不匹配时抛出。
    """
    pass
```

## 2.4 状态管理

为跟踪反演迭代过程，定义 `InversionState` 类进行管理。状态对象需在每次迭代中更新，并支持序列化以便断点续跑。

**类定义：`src/optimizer/state_manager.py`**

```python
class InversionState:
    """
    反演过程状态管理容器。
    """
    def __init__(self):
        self.iteration_count: int = 0                  # 当前迭代次数
        self.loss_history: List[float] = []            # 损失收敛曲线
        permittivity_current: np.ndarray = None        # 当前介电分布 (Nx, Ny, Nz)
        self.convergence_flag: bool = False            # 收敛标志
        self.best_permittivity: np.ndarray = None      # 历史最优解
        self.min_loss: float = float('inf')            # 历史最小损失
        
    def update(self, new_permittivity: np.ndarray, current_loss: float):
        """
        更新状态并检查收敛。
        逻辑：若 current_loss < self.min_loss，更新 best_permittivity。
        若 loss 变化率 < tolerance，设置 convergence_flag = True。
        """
        pass
        
    def save(self, path: str):
        """
        将状态保存为 .npz 文件，包含所有 ndarray 及标量。
        """
        pass
```

**状态流转逻辑：**
1.  **Init**: 初始化 $\epsilon_r^{hyp}$ 为均匀背景介质。
2.  **Loop**:
    *   调用 `solve_forward_em` 获取 $\mathbf{J}^{hyp}_{ind}$。
    *   调用 `compute_observed_spectrum` 获取谱分量。
    *   计算 Loss。
    *   调用 `update_permittivity` 更新 $\epsilon_r$。
    *   更新 `InversionState`。
3.  **Terminate**: 当 `convergence_flag` 为 `True` 或达到最大迭代次数。

## 2.5 配置管理

所有可调整参数必须外置到 `config/` 目录下的 YAML 文件中。代码通过 `ConfigManager` 类加载，确保修改配置无需改代码（规范 6.2）。

### 2.5.1 配置文件结构 (`config/physics_config.yaml`)

```yaml
# 物理常量配置
physics:
  angular_frequency: 2.4e9       # ω (rad/s), 示例值
  vacuum_permittivity: 8.854e-12 # ε0
  vacuum_permeability: 1.2566e-6 # μ0

# 网格与数据配置
grid:
  nx: 64
  ny: 64
  nz: 64
  dx: 0.01                     # 网格步长 (m)
  dy: 0.01
  dz: 0.01

# 优化器超参数 (POS 模块)
optimizer:
  type: "gradient_descent"     # 优化算法类型
  learning_rate: 0.001         # 学习率
  max_iterations: 1000         # 最大迭代次数
  tolerance: 1e-6              # 收敛阈值
  early_stopping_patience: 50  # 早停耐心值

# 日志配置
log:
  level: "INFO"
  file_path: "logs/inversion.log"
  format: "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
```

### 2.5.2 配置加载接口 (`src/utils/config_loader.py`)

```python
def load_config(config_path: str) -> dict:
    """
    加载 YAML 配置文件。
    
    参数:
        config_path (str): 配置文件绝对路径。
        
    返回:
        dict: 解析后的配置字典。
        
    异常:
        FileNotFoundError: 当配置文件不存在时抛出。
        YAMLError: 当配置文件格式错误时抛出。
    """
    pass
```

### 2.5.3 配置使用规范
1.  **禁止硬编码**: 代码中不得出现 `0.001` (学习率) 或 `1000` (迭代次数) 等魔法数字，必须通过 `config['optimizer']['learning_rate']` 访问。
2.  **类型检查**: 加载配置后需验证关键参数类型（如 `learning_rate` 必须为 `float` 且 `>0`）。
3.  **版本控制**: `physics_config.yaml` 需纳入 Git 版本管理，修改配置需提交 Commit 说明。

---
## 💻 代码师评估意见

【结论】: 不可以实现

【优点】:
1.  **工程架构规范清晰**：文档定义了标准的目录结构、模块职责分离（Solver, Optimizer, Physics, Data），符合现代软件工程的高内聚低耦合原则，便于维护和扩展。
2.  **数据字典详细**：全局变量定义了明确的变量名、符号、数据类型、数组形状（Shape）及物理单位，减少了编码时的歧义，有利于静态类型检查。
3.  **配置管理完善**：明确了配置与代码分离的原则，提供了 YAML 配置模板和加载接口规范，避免了硬编码，便于实验调参。
4.  **接口定义规范**：核心函数提供了详细的 Type Hints、Docstring、输入输出形状及异常处理说明，符合 Python 编程最佳实践。
5.  **状态管理机制**：设计了 `InversionState` 类用于管理迭代过程和支持断点续跑，体现了对长耗时算法任务的工程化考量。

【问题】:
1.  **核心反演梯度算法缺失（致命）**：
    *   在 `2.3.4 反演优化模块` 中，仅提到“利用优化算法（如梯度下降）更新”，但**未提供损失函数关于介电常数的梯度计算公式**（$\frac{\partial \mathcal{L}}{\partial \epsilon_r}$）。
    *   电磁反演通常需要通过伴随状态法（Adjoint State Method）或推导雅可比矩阵来计算梯度。没有具体的梯度推导公式或反向传播逻辑，`update_permittivity` 函数无法实现真正的物理驱动优化，只能写成无效的占位符。
2.  **正向求解物理模型模糊**：
    *   在 `2.3.1 正向求解模块` 中，`model_type="born_approximation"` 的具体数学实现未定义。
    *   玻恩近似下，$E_{total}$ 是近似等于 $E_{incident}$ 还是需要卷积格林函数？文档仅给出了 $J_{ind}$ 的定义公式，未给出从 $\epsilon_r$ 到 $E_{total}$ 的正向计算链路。如果 $E_{total} \approx E_{incident}$，则无需迭代求解全场；如果需要计算散射场，则缺少格林函数卷积或傅立叶域乘积的具体公式。
3.  **离散化积分实现细节缺失**：
    *   在 `2.3.2 物理计算工具模块` 中，核心公式包含曲面积分 $\iint_{\Omega} ... dS$。
    *   文档未说明如何将连续积分离散化为代码中的求和（例如：是否包含面积元权重 $ΔS$？曲面网格与体网格如何映射？）。直接照搬公式会导致量纲错误或数值发散。
4.  **谱域算子逆问题未说明**：
    *   `compute_observed_spectrum` 的公式左侧包含投影算子 $[\overline{ \overline{I}}-\hat k \hat k]$ 乘以常数。该投影算子在光锥上是奇异的（秩亏）。
    *   文档未说明如何从公式右侧的积分结果反解出 $\mathbf{\tilde{J}}_{ind}^{obs}$（是否需要伪逆？是否只取横向分量？）。直接实现公式会导致无法计算出正确的源谱。
5.  **FFT 与归一化约定不明**：
    *   涉及空间域与谱域变换（`spectral_transform.py`），文档未指定傅立叶变换的归一化系数（如 `1/N` 放在正变换还是逆变换）、坐标原点位置及频率轴排列顺序（`fftshift` 与否）。这将导致正反向变换无法匹配，算法无法收敛。

【建议】:
1.  **补充梯度推导章节**：在文档中增加“算法数学原理”章节，详细写出损失函数 $\mathcal{L}$ 对 $\epsilon_r$ 的偏导数推导过程，或直接给出伴随场方程和梯度更新公式。
2.  **明确正向模型公式**：针对 `born_approximation`，明确写出 $E_{total}(\mathbf{r})$ 的计算公式。例如：$E_{total} = E_{inc} + G * (\chi E_{inc})$ 或明确说明在弱散射假设下 $E_{total} \approx E_{inc}$。
3.  **定义离散化方案**：在 `compute_observed_spectrum` 接口说明中，补充离散求和公式，明确 $dS$ 如何处理（例如：`sum(val * area_weight)`）。
4.  **规范频域变换约定**：在 `src/physics/spectral_transform.py` 的文档中，明确指定使用的 FFT 库（如 `np.fft.fftn`）、归一化策略及 `fftshift` 的使用时机，确保空间域与谱域网格一一对应。
5.  **完善算子求逆逻辑**：说明在光锥面上如何处理投影算子的逆运算，或者明确 `compute_observed_spectrum` 返回的是否已经是解耦后的横向分量，避免实现时的数学错误。
