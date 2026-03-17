# Cline AI 开发者指南 - LLM多智能体电费审计系统

本指南旨在帮助 Cline (或类似的 AI 编程助手) 快速理解本项目架构、核心逻辑及开发规范，以便高效执行代码修改、功能扩展或故障排除任务。

注意，除了本文档外，文档维护.md 中记载的所有文档也需要阅读并维护。

## 1. 项目核心架构 (Architecture Overview)

本项目包含两个子系统：

### 1.1 主审计系统

基于 **Flask** 的 Web 应用，核心逻辑由 **LLM 多智能体 (Multi-Agent)** 与 **增强型确定性规则引擎 (Rule Engine)** 双模驱动，支持 **HTML 和 Word 文档导出**。

### 核心模块职责

- **`app.py`**: Web 接口层。处理路由、异步任务启动、状态轮询及报告渲染。
- **`main_auditor.py`**: 流程编排层。管理 `run_batch_audit_loop`（批量审计循环），实现**双模分发**、**自我纠错机制**及**导航报告生成**。
- **`auditor_agent.py`**: 逻辑实现层。包含 **LLM 智能体逻辑**（Prompt 构造、JSON 解析）与 **动态脚本规则引擎**（支持 15+ 项深度指标校验，逻辑由 `dynamic_rules.json` 驱动）。
- **`data_manager.py`**: 数据管理层。处理文件路径、知识库元数据同步、Prompt 模板加载。
- **`export_reports.py`**: 报告导出引擎。负责将动态报告转换为独立的 HTML 或 Word 文件，并统一应用 **仿宋_GB2312** 字体。
- **`comprehensive_visualizer.py`**: 异常检测可视化引擎。生成 V6.8 深度诊断报告，支持 8 维度雷达图、全量置信度分布及微观证据链。
- **`pdf_generator.py`**: 标准版PDF报告生成器。使用matplotlib直接生成PDF，A4横向，最小字体6.5pt，适合电子阅读。
- **`pdf_generator_v2.py`**: 专业版PDF报告生成器。扩大画布（16x11英寸），横向布局，最小字体10.5pt，显示全年12个月完整数据，适合数据分析。
- **`pdf_generator_v3_detailed.py`**: 详细审计版PDF报告生成器（⭐推荐归档）。纵向A4格式，包含详细目录、审计说明和核查清单，适合正式报告和打印装订。

### 1.2 规则演进引擎 (`rule_evolver_engine/`)

**独立部署**的智能规则生成服务，设计用于跨网络/跨服务器部署：

#### 核心模块

- **`web_app.py`**: Flask Web 应用（端口 5001），提供5阶段交互式规则开发界面。
- **`rule_evolver.py`**: 命令行版本，快速生成规则的 CLI 工具。
- **`llm_client.py`**: LLM 客户端副本（从主目录复制）。
- **`test_rule_evolution.py`**: 沙盒测试工具，自动验证生成的规则代码。
- **`knowledge_base/dynamic_rules.json`**: 本地规则副本（独立维护）。

#### 设计原则

- ✅ **完全独立**：不依赖主审计系统的任何文件
- ✅ **独立部署**：可部署在不同的服务器或局域网
- ✅ **本地存储**：维护自己的 knowledge_base 副本
- ✅ **手动同步**：规则更新需人工审核后部署

详见：`rule_evolver_engine/DEPLOYMENT.md`

## 2. 核心开发规范 (Development Standards)

### 2.0 双模运行机制 (Dual-Mode)

系统支持 `LLM` 和 `RULE` 两种模式，通过 `config.ini` 中的 `audit_mode` 切换：

- **RULE 模式**：离线运行，基于 `knowledge_base/dynamic_rules.json` 中的 Python 脚本块执行深度审计。**无需 API Key**，逻辑与代码完全解耦。支持通过 Web 界面进行规则的自然语言描述维护和代码实时编辑。
- **LLM 模式**：在线运行，利用多智能体协作处理复杂政策理解和跨月逻辑一致性。

### 2.1 报告字体标准 (Font Standard)

所有导出的报告（HTML/Word）必须统一使用 **仿宋_GB2312** 字体。

- **HTML**: 通过 CSS `font-family: '仿宋_GB2312', 'FangSong', serif;` 实现。
- **Word**: 通过 `export_reports.py` 中的 `_set_font` 方法，利用 `docx.oxml.ns.qn` 设置东亚字体。

### 2.2 结构化输出与解析

系统依赖 LLM 输出特定格式的 Markdown，并使用 `auditor_agent.py` 中的 `_parse_markdown_report_to_json` 方法进行解析。

- **修改 Prompt 时**：如果修改了 `AUDIT_USER_TASK` 中的 Markdown 标题或表格结构，**必须**同步更新解析器逻辑。

### 2.3 配置文件管理

- **`config.ini`**: 存储 API 配置、运行模式及审计开关。
- **`knowledge_base/`**: 存放所有核心配置，包括 `rules_config.json` 和理论电价标准文件。

## 3. 常见开发任务指南

### 如何扩展规则引擎指标？

1. **Web 界面方式 (推荐)**：在控制面板的“规则引擎管理”标签页中，点击“添加新规则”，填写名称、优先级、自然语言描述及 Python 脚本逻辑。
2. **手动方式**：在 `knowledge_base/dynamic_rules.json` 中追加新的规则对象。
3. 在 `code` 字段中编写 Python 审计逻辑，利用注入的 `df`, `profile`, `theoretical_fees` 等上下文。
4. 确保逻辑通过 `findings.append()` 输出结果。详见 `动态规则生成说明书.md`。

### 如何使用异常检测模块 (V6.8)？

1. **命令行方式**：执行 `python comprehensive_visualizer.py`。
   - 若需强制重新运行检测逻辑（不使用缓存），请使用：`python comprehensive_visualizer.py --no-cache`。
   - 支持行业筛选：`python comprehensive_visualizer.py --industries "学校" "商场"`
   - 查看可用行业：`python comprehensive_visualizer.py --list-industries`
   - 模块已实现模板解耦，支持不运行检测直接利用缓存生成报告。
2. **Web界面方式**（推荐）：执行 `python anomaly_detection_web/app.py`，访问 http://localhost:5002
   - 支持通过Web界面选择数据集
   - 支持勾选11种细分行业进行精确检测
   - 实时查看检测进度
   - 在线查看HTML报告或导出PDF
3. **查看报告**：
   - **HTML报告**：打开 `anomaly_comprehensive_report.html`
   - **PDF报告（标准版）**：执行 `python pdf_generator.py` 生成A4横向PDF
   - **PDF报告（专业版，推荐）**：执行 `python pdf_generator_v2.py` 生成16x11英寸大画布PDF
4. **PDF版本对比**：
   - **标准版**：紧凑布局，6.5pt字体，月度表显示8个月，文件约0.36MB
   - **专业版**：扩大画布，≥10.5pt标准字体，显示全年12个月，文件约0.5-0.6MB，适合打印
5. **可视化配置**：
   - **全量展示**：系统默认展示 1100+ 客户的全量分布，不再限制异常显示数量。
   - **8特征对齐**：雷达图自动适配 `feature_engineering.py` 中的 8 个核心特征。
   - **证据链穿透**：报告自动生成数字化特征表、月度偏差图、负荷曲线对比（含 P25-P75 阴影）及峰谷分布对比。
6. **算法调优**：
   - 修改 `isolation_forest_detector.py` 中的 `contamination` 参数调整异常比例。
   - 修改 `feature_engineering.py` 增加或调整年度画像特征。
7. **业务对齐**：确保 `clustering_algorithms.py` 中的属性分类逻辑与最新的电价政策一致。

### 如何调试 LLM 调用？

- 查看 `output_reports/audit_context_log.txt`，记录了完整的 Prompt 和返回结果。

## 4. 给 Cline 的特别提醒

- **路径处理**: 始终使用 `os.path.join` 以确保在 Windows 环境下的兼容性。
- **UI 简洁性**: 主界面 (`index.html`) 应保持简洁，下载功能统一引导至导航报告页。
- **异步安全**: `app.py` 中的审计任务是异步运行的，修改代码后需注意线程安全。
- **数据整理**: 新增 `convert_excel_to_csv.py` 工具，支持从Excel+Word混合数据源自动整理为标准CSV格式。
- **DOC文件处理**: 系统现在支持从Word复核单中提取峰平谷电量数据，完善数据整合能力。

---

<!-- END ContextStream -->
