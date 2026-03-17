# LLM多智能体电费审计系统 - 部署运行指南

## 📋 文档概述

本文档提供了 LLM 多智能体电费审计系统的完整部署和运行指南，帮助技术人员快速上手系统，包括环境搭建、数据准备、系统启动和故障排查等内容。

## 🚀 系统架构

本项目包含三个主要组件：

| 组件 | 描述 | 端口 | 核心功能 |
|------|------|------|----------|
| **主审计系统** | 执行电费审计任务，提供控制面板 | 5000 | LLM 智能体审计、动态规则引擎审计、报告生成 |
| **异常检测Web应用** | 可视化异常检测平台 | 5002 | 基于 Isolation Forest 的异常检测、深度诊断报告、PDF 导出 |
| **规则演进引擎** | 智能规则生成服务 | 5001 | 自动化规则开发、沙盒测试、规则管理 |

## 🔧 环境要求

### 基础环境
- **Python 3.8+**（推荐 Python 3.10 或 3.11）
- **操作系统**：Windows 10/11
- **内存**：8GB 以上
- **磁盘空间**：至少 2GB 可用空间

### 依赖包
- Flask：Web 框架
- pandas：数据处理
- numpy：数值计算
- playwright：PDF 生成（包含 Chromium 浏览器）
- 其他依赖详见 `requirement.txt`

### 可选环境
- **LLM API 密钥**：仅 LLM 模式需要
- **Office Word**：用于读取 Word 复核单（可选）

## 📦 快速部署步骤

### 步骤 1：准备项目文件

将项目文件解压到任意目录，例如：
```
C:\Projects\批量审计demo-异常1\
```

### 步骤 2：一键环境配置

双击运行项目根目录下的 **`setup.bat`** 文件，脚本会自动完成：

1. ✅ 检测 Python 环境
2. ✅ 创建虚拟环境 (`.venv`)
3. ✅ 安装所有依赖包
4. ✅ 自动安装 Playwright 浏览器内核

**预计耗时**：3-5分钟（取决于网络速度）

### 步骤 3：配置系统

编辑 `config.ini` 文件，设置运行模式：

#### 方式 A：规则引擎模式（推荐，无需API）
```ini
[SYSTEM_SETTINGS]
audit_mode = RULE
```

#### 方式 B：LLM 智能体模式（需要API密钥）
```ini
[SYSTEM_SETTINGS]
audit_mode = LLM
```

**注意**：使用 LLM 模式时，需要设置对应的环境变量（如 `vimsai_api_key`）并重启终端。

## 🎯 系统启动

### 启动主审计系统

在项目根目录执行：
```bash
python app.py
```

服务启动后，访问 **http://127.0.0.1:5000** 进入控制面板。

### 启动异常检测Web应用

在项目根目录执行：
```bash
python anomaly_detection_web/app.py
```

服务启动后，访问 **http://localhost:5002** 进入异常检测界面。

### 启动规则演进引擎

在项目根目录执行：
```bash
python rule_evolver_engine/web_app.py
```

服务启动后，访问 **http://localhost:5001** 进入规则管理界面。

## 📁 数据准备

### 输入数据结构

输入数据必须按照以下结构组织在 `input_data` 目录中：

```
input_data/
├── 客户1/
│   ├── 202401/
│   │   ├── 202401.csv        # 电费明细
│   │   └── 用户档案.csv       # 用户档案
│   ├── 202402/
│   │   └── ...
├── 客户2/
│   └── ...
```

### 转换后数据

系统还支持使用 `converted_data` 目录中的数据（由 `convert_to_input_format.py` 生成）：

1. **生成转换数据**：
   ```bash
   python convert_to_input_format.py
   ```

2. **在异常检测中使用**：
   - 启动异常检测Web应用
   - 在数据集选择界面选择 `转换后数据（converted_data）`

### 生成模拟数据

系统提供了模拟数据生成工具，用于快速创建测试数据：

```bash
# 生成1500个新用户数据
python generate_new_users.py
```

生成的数据会自动添加到 `converted_data` 目录中，包含多种用电类别（大工业用电、居民生活、农业灌溉、商业、非工业）。

## 📊 使用流程

### 主审计系统使用流程

1. **登录系统**：访问 http://127.0.0.1:5000
2. **数据管理**：在"数据管理"标签页上传或选择数据
3. **执行审计**：在"审计控制台"标签页选择审计模式并启动
4. **查看报告**：审计完成后，点击"查看报告"查看详细结果
5. **导出报告**：支持导出 HTML 和 Word 格式的报告

### 异常检测Web应用使用流程

1. **登录系统**：访问 http://localhost:5002
2. **选择数据集**：从预设列表选择或手动输入路径
3. **验证路径**：系统会自动验证数据集有效性
4. **执行检测**：点击"开始检测"按钮启动异常检测
5. **查看结果**：检测完成后，查看异常用户列表和详细诊断
6. **导出报告**：支持导出 HTML 和 PDF 格式的报告

## 🔍 系统维护

### 测试代码管理

所有测试代码已集中存放在 `test` 目录中，便于管理和维护：

```
test/
├── test_anomaly_detection.py       # 异常检测测试
├── test_real_world_rule.py         # 真实场景测试
├── test_with_positive_cases.py     # 阳性案例测试
└── ...
```

### 日志管理

- **系统日志**：控制面板的"详细日志输出"区域
- **LLM 上下文日志**：`output_reports/audit_context_log.txt`
- **异常检测日志**：`anomaly_detection_web/logs/`

### 定期维护

1. **知识库更新**：定期更新 `knowledge_base` 目录中的政策文件和理论电价标准
2. **数据备份**：定期备份 `input_data` 和 `output_reports` 目录
3. **依赖更新**：定期运行 `pip install -r requirement.txt --upgrade` 更新依赖包

## 🛠️ 故障排查

### 常见问题及解决方案

| 问题 | 原因 | 解决方案 |
|------|------|----------|
| **setup.bat 报错"未检测到 Python"** | Python 未安装或未添加到 PATH | 安装 Python 3.8+ 并勾选"Add Python to PATH" |
| **pip install 下载速度很慢** | 网络问题 | 使用国内镜像源：`pip install -r requirement.txt -i https://pypi.tuna.tsinghua.edu.cn/simple` |
| **LLM 模式报错"API 密钥未设置"** | 环境变量未设置或未生效 | 设置环境变量后重启终端，使用 `echo %vimsai_api_key%` 验证 |
| **PDF 导出失败** | Playwright 未正确安装 | 重新运行 `playwright install chromium` |
| **数据验证失败** | 数据格式不符合要求 | 检查数据结构是否符合 `客户ID/月份(YYYYMM)` 格式 |
| **异常检测Web应用无法访问** | 端口被占用 | 检查端口 5002 是否被占用，尝试重启服务 |

### 高级故障排查

1. **检查依赖版本**：
   ```bash
   pip list
   ```

2. **检查端口占用**：
   ```bash
   netstat -ano | findstr :5000
   netstat -ano | findstr :5002
   ```

3. **查看详细错误信息**：
   - 启动时添加 `--debug` 参数：`python app.py --debug`
   - 查看控制台输出的错误信息

## 📈 性能优化

### 系统性能优化

1. **使用 RULE 模式**：对于大规模数据，推荐使用 RULE 模式，无需 API 调用，速度更快
2. **启用缓存**：异常检测Web应用默认启用缓存，可提高重复检测的速度
3. **调整线程数**：在 `app.py` 中调整 `threaded` 参数

### 内存优化

1. **减少同时处理的客户数**：在审计任务中设置合理的批处理大小
2. **清理临时文件**：定期清理 `__pycache__` 和 `anomaly_detection_cache_*.pkl` 文件

## 📁 项目结构

```
批量审计demo-异常1/
├── app.py                    # 主审计系统入口
├── main_auditor.py           # 审计流程编排器
├── auditor_agent.py          # 智能体逻辑实现
├── llm_client.py             # LLM 通信封装
├── data_manager.py           # 数据管理器
├── export_reports.py         # 报告导出功能
├── comprehensive_visualizer.py # 异常检测可视化核心
├── config.ini                # 系统配置文件
├── requirement.txt           # Python 依赖列表
├── setup.bat                 # 一键环境配置脚本
├── test/                     # 测试代码目录
├── converted_data/           # 转换后的数据
├── anomaly_detection_web/     # 异常检测Web应用
├── rule_evolver_engine/       # 规则演进引擎
├── knowledge_base/           # 知识库
├── input_data/               # 输入数据
├── output_reports/           # 输出报告
└── templates/                # Flask HTML 模板
```

## 📞 技术支持

### 联系方式

- **技术文档**：`Docs/` 目录下的完整文档
- **用户手册**：`Docs/用户手册.html`
- **技术手册**：`Docs/技术手册.html`

### 版本信息

- **当前版本**：2.5 (Enhanced Edition)
- **更新日期**：2026-02-05
- **主要特性**：
  - ✅ 异常检测 Web 应用集成
  - ✅ 转换后数据支持
  - ✅ 1500 个模拟用户数据生成
  - ✅ 测试代码集中管理

## 📝 部署验证

部署完成后，请验证以下功能是否正常：

1. **环境验证**：
   - [ ] Python 环境正常
   - [ ] 所有依赖包已安装
   - [ ] Playwright Chromium 已安装

2. **服务验证**：
   - [ ] 主审计系统可正常启动（http://127.0.0.1:5000）
   - [ ] 异常检测Web应用可正常启动（http://localhost:5002）

3. **功能验证**：
   - [ ] 数据管理功能正常
   - [ ] 审计功能正常
   - [ ] 报告生成功能正常
   - [ ] 异常检测功能正常

## 🎉 部署成功

恭喜您成功部署 LLM 多智能体电费审计系统！

系统现已准备就绪，可以开始执行电费审计任务。如果您在使用过程中遇到任何问题，请参考本文档的故障排查部分，或联系技术支持。

**祝您审计工作顺利！**
