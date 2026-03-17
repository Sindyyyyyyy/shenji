# 规则演进引擎自动化测试框架

## 📋 概述

本测试框架用于验证 `rule_evolver_engine` 生成的规则代码质量，确保 LLM 使用正确的变量名和数据结构。

## 🏗️ 架构组件

### 1. AppManager (`app_manager.py`)
**功能**：Flask 应用生命周期管理
- ✅ 自动启动/停止/重启 web_app.py
- ✅ 健康检查（端口 5001）
- ✅ 进程管理（使用 psutil）
- ✅ 上下文管理器支持

**使用示例**：
```python
from test_framework.app_manager import AppManager

with AppManager() as manager:
    if manager.ensure_running():
        print("应用已就绪")
```

### 2. RuleEvolverClient (`api_client.py`)
**功能**：HTTP API 客户端封装
- ✅ 会话管理（创建/状态查询）
- ✅ 文件上传（政策文档）
- ✅ 分析流程控制（启动/对话/审批）
- ✅ 完整工作流支持

**API 端点**：
- `POST /api/session/create` - 创建新会话
- `POST /api/policy/upload` - 上传政策文件
- `POST /api/analysis/start` - 开始分析
- `POST /api/dialogue/send` - 发送对话
- `POST /api/dialogue/approve` - 审批生成的规则

### 3. CodeQualityAnalyzer (`code_analyzer.py`)
**功能**：静态代码质量分析
- ✅ 禁止变量检测（不存在的变量名）
- ✅ 硬编码列名检测（应使用 col_* 变量）
- ✅ 字典安全访问检查（profile.get() vs profile['key']）
- ✅ findings 格式验证（必须包含 6 个字段）
- ✅ 变量使用分析（AST 解析）

**检查项**：
```python
禁止变量白名单：customer_name, user_voltage, total_bill 等
预定义变量白名单：df, profile, col_energy, capacity, voltage 等
必要字段：item, policy_basis, finding, conclusion, bill_value, calculated_value
```

## 🧪 测试脚本

### test_basic.py
**用途**：验证三个核心组件是否正常工作

**运行方式**：
```bash
python rule_evolver_engine\test_framework\test_basic.py
```

**测试流程**：
1. 测试 CodeQualityAnalyzer（独立，无需服务）
2. 测试 AppManager（启动/健康检查）
3. 测试 RuleEvolverClient（API 连接）

**最近测试结果**：
- ✅ CodeQualityAnalyzer: 通过（成功检测出所有代码问题）
- ⚠️  AppManager: 应用启动成功，但需要更长启动时间
- ⏸️  RuleEvolverClient: 待测试（依赖应用运行）

## 📦 依赖要求

已添加到 `requirement.txt`：
```
requests==2.32.5  # HTTP 客户端
psutil==7.2.1     # 进程管理
```

## 🚧 待实现功能

### 下一步计划：
1. **测试用例管理器** (`test_case_manager.py`)
   - 加载测试用例文件（simple/medium/complex）
   - 管理测试数据和预期结果
   - 生成测试报告

2. **完整工作流测试** (`test_full_workflow.py`)
   - 端到端测试（上传文档 → 对话 → 生成规则 → 代码分析）
   - 支持批量测试多个政策文件
   - 生成详细的测试报告（HTML/JSON）

3. **测试用例库**
   - `test_cases/simple/` - 简单规则（单一条件判断）
   - `test_cases/medium/` - 中等复杂度（多条件组合）
   - `test_cases/complex/` - 复杂规则（跨月逻辑、深度计算）

## 📊 测试指标

### 代码质量评分标准
- **禁止变量**: 0 个 → 通过
- **硬编码列名**: 0 个 → 通过，1-3 个 → 警告
- **不安全访问**: 0 个 → 通过
- **findings 格式**: 100% 正确 → 通过
- **未知变量**: 0 个 → 通过

### 测试模式
1. **Direct Mode（最坏情况）**：
   - 一次性提供所有信息
   - 测试 LLM 首次生成能力
   - 不提供修正反馈

2. **Dialogue Mode（带反馈）**：
   - 模拟真实用户交互
   - 提供代码分析结果作为反馈
   - 测试自我修正能力

## 🔍 代码示例

### 使用代码分析器
```python
from test_framework.code_analyzer import CodeQualityAnalyzer

analyzer = CodeQualityAnalyzer()
report = analyzer.analyze(rule_code)

print(analyzer.generate_summary(report))
print(f"质量分数: {report['score']}/100")
```

### 使用 API 客户端
```python
from test_framework.api_client import RuleEvolverClient

client = RuleEvolverClient()

# 完整工作流
result = client.run_full_workflow(
    policy_file_path="test_cases/simple/峰谷平电价.md",
    initial_request="请生成峰谷平电价校验规则"
)

# 分析生成的代码
if result['success'] and result['final_code']:
    analyzer = CodeQualityAnalyzer()
    quality_report = analyzer.analyze(result['final_code'])
```

## 📝 注意事项

1. **应用启动时间**：AppManager 默认等待 5 秒，复杂环境可能需要更长时间
2. **端口占用**：确保 5001 端口未被占用
3. **虚拟环境**：测试前确保已激活虚拟环境并安装依赖
4. **网络要求**：LLM 模式需要外网访问 API（RULE 模式无需网络）

## 🎯 验证目标

通过本测试框架，我们要确保：
- ✅ LLM 理解并使用 CSV_SCHEMA.md 中定义的列名
- ✅ LLM 使用预定义的上下文变量（不自创变量）
- ✅ 生成的代码符合 auditor_agent.py 的执行环境
- ✅ findings 输出格式正确（包含所有必需字段）
- ✅ 使用安全的字典访问模式（避免 KeyError）

---

**更新时间**: 2026-01-22  
**状态**: 🟢 核心组件已完成，待构建完整测试套件
