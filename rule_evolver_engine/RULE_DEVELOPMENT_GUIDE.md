# 规则演进智能体 (Rule Evolver Agent) 开发手册

本手册旨在为基于 OpenCode 框架的“规则演进智能体”提供核心上下文，指导其如何根据政策文件自动更新审计规则。

## 1. 审计系统架构概览
系统采用“双模驱动”机制：
- **RULE 模式**：由 `knowledge_base/dynamic_rules.json` 驱动的确定性规则引擎。
- **LLM 模式**：由多智能体协作处理复杂政策理解。

**你的任务**：作为规则演进智能体，你需要读取最新的政策文件（如代理购电价格表），并将其转化为 `dynamic_rules.json` 中的 Python 脚本块。

## 2. 目标文件规范：`dynamic_rules.json`
规则必须遵循以下 JSON 结构：
```json
{
  "id": "rule_unique_id",
  "name": "规则名称",
  "description": "自然语言描述",
  "priority": 10,
  "code": "Python 代码块"
}
```

### `code` 字段编写规范
代码块会被 `exec()` 执行，你可以访问以下上下文变量：
- `df`: 账单明细的 Pandas DataFrame。
- `profile`: 用户档案字典。
- `findings`: 结果列表，使用 `findings.append({...})` 输出。
- `total_energy`, `total_fee_yuan`, `billing_system`, `voltage` 等预处理变量。

## 3. 演进流程 (Evolution Loop)
1. **搜集与读取**：从 `knowledge_base/` 目录读取最新的 `.md` 或 `.json` 政策文件。
2. **差异分析**：对比现有规则与新政策，确定需要修改的 `id` 或新增规则。
3. **代码生成**：编写符合规范的 Python 审计逻辑。
4. **自动化测试**：调用 `test_rule_evolution.py` 运行沙箱测试。
5. **自我纠错**：根据测试输出的 Traceback 或逻辑错误提示，重新修正代码。
6. **持久化**：测试通过后，更新 `knowledge_base/dynamic_rules.json`。

## 4. 完整上下文变量字典 (Complete Variable Dictionary)

规则代码在执行时，可以直接访问以下所有预注入的变量。**请务必只使用这些变量，不要引用不存在的名称**。

### 4.1 核心数据源

| 变量名 | 类型 | 说明 | 示例/用法 |
|--------|------|------|-----------|
| `df` | pandas.DataFrame | 月度电费明细表（多行） | `df[col_energy].sum()` |
| `profile` | dict | 用户档案（单行，作为字典） | `profile.get('用电类别', '')` |
| `pd` | module | pandas模块引用 | `pd.to_numeric()`, `pd.DataFrame()` |

### 4.2 预处理的业务指标

| 变量名 | 类型 | 说明 | 示例值 |
|--------|------|------|--------|
| `capacity` | float | 变压器容量（kVA）| 1000.0 |
| `voltage` | str | 电压等级 | "10kV", "380V" |
| `total_energy` | float | 月度总电量（kWh）| 85812.0 |
| `total_fee_yuan` | float | 月度总电费（元）| 81706.17 |
| `base_fee_val` | float | 基本电费（元）| 9040.0 |
| `category` | str | 用电类别（标准化后）| "工商业用电", "居民生活用电" |
| `billing_system` | str | 计费方式（标准化后）| "两部制", "单一制" |
| `raw_category` | str | 用电类别（原始档案值）| "大工业用电" |
| `raw_system` | str | 计费方式（原始档案值）| "两部制" |
| `customer_id` | str | 客户编号 | "1021客户1" |

### 4.3 预匹配的DataFrame列名（模糊匹配后）

这些变量的值是**列名字符串**或**None**（如果该列不存在）。使用前务必检查是否为None。

| 变量名 | 可能匹配的列名 | 说明 |
|--------|----------------|------|
| `col_energy` | ['电量', '总电量', '计费电量'] | 电量列 |
| `col_price_dg` | ['代购（交易）电费电价', '电价', '代购电价'] | 代购电价列 |
| `col_fee_dg` | ['代购（交易）电费', '总电费', '代购电费'] | 代购电费列 |
| `col_price_sp` | ['输配电费电价', '输配电价'] | 输配电价列 |
| `col_price_xs` | ['上网环节线损电费电价', '上网环节线损电费'] | 线损电价列 |
| `col_price_xt` | ['系统运行费电价', '系统运行费'] | 系统运行费电价列 |
| `col_price_daigou` | ['代购（交易）电费电价', '代购（交易）电费'] | 代购电费电价列 |
| `col_fee_sp` | ['输配电费'] | 输配电费列 |
| `col_category_bill` | ['费用类别', '用电类别', '用电性质'] | 账单类别列 |
| `col_time_period` | ['时段类型', '时段'] | 时段列 |
| `col_metering_point` | ['计量点序号'] | 计量点列 |

**使用示例**：
```python
# 正确：先检查列是否存在
if col_energy:
    total = df[col_energy].sum()

# 错误：不检查直接使用
total = df[col_energy].sum()  # 如果col_energy是None会报错
```

### 4.4 配置与辅助数据

| 变量名 | 类型 | 说明 |
|--------|------|------|
| `rules_config` | dict | 全局规则配置 |
| `month_rules` | dict | 当月的规则配置 |
| `lookup_month` | str | 查找用的月份字符串（如"202401"）|
| `findings` | list | **输出容器**，用于存放审计发现 |

### 4.5 辅助函数（完整列表）

**仅允许使用以下函数**，其他任何函数都不存在于执行环境中：

| 函数名 | 参数 | 返回值 | 说明 |
|--------|------|--------|------|
| `get_col(df, names)` | df: DataFrame<br>names: list[str] | str 或 None | 从列名列表中找到第一个存在的列 |
| `load_kb_json(filename)` | filename: str | dict | 从knowledge_base/加载JSON文件 |

**使用示例**：
```python
# 加载理论电价标准
theoretical_fees = load_kb_json('理论输配电费.json')
price = theoretical_fees.get('202401+两部制+一般工商业10(20)千伏')

# 自定义列查找
custom_col = get_col(df, ['我的列名1', '我的列名2'])
```

### 4.6 算术运算规范（重要！）

**✅ 正确的做法 - 使用标准Python语法**：

```python
# 加法
total = value1 + value2 + value3
total = sum([value1, value2, value3])

# 乘法
result = quantity * price
result = energy * 0.001  # 单位转换

# 除法
ratio = numerator / denominator if denominator != 0 else 0

# 四舍五入
rounded = round(value, 2)

# 绝对值
diff = abs(actual - theoretical)
```

**❌ 错误的做法 - 使用不存在的函数**：

```python
# 以下函数都不存在，请勿使用！
total = calculate_sum(numbers=[a, b, c])  # ❌ 不存在
result = calculate_product(numbers=[x, y])  # ❌ 不存在
diff = calculate_difference(a, b)  # ❌ 不存在
```

**原则**：只使用Python内置的运算符（+, -, *, /, //, %, **）和标准函数（sum, abs, round, min, max等）。

### 4.6 重要：禁止使用的名称

以下变量名**不存在**，请勿在代码中使用：

❌ `customer_name`  
❌ `user_voltage`  
❌ `total_bill`  
❌ `energy_consumption`  
❌ `price`（太模糊，请使用具体的col_price_*）  
❌ `fee`（太模糊，请使用具体的col_fee_*）  

**如果政策需要使用的数据不在上述列表中，请明确指出，不要凭空创造变量名。**

## 5. 示例：新增代理购电价格校验
若政策更新了 2024年3月价格，你需要生成如下逻辑：
```python
prices = load_kb_json('理论代购电费.json')
current_price = prices.get(lookup_month, {}).get(voltage, 0)
# 执行校验逻辑并 append 到 findings
```
