# 规则演进引擎 - 部署指南

## 📦 独立部署说明

规则演进引擎设计为**独立部署**的服务，不依赖主审计系统，可部署在不同的服务器或局域网。

## 🗂️ 目录结构

```
rule_evolver_engine/
├── web_app.py                  # Flask Web 应用
├── rule_evolver.py             # 命令行版本
├── llm_client.py               # LLM 客户端（需从主目录复制）
├── test_rule_evolution.py      # 沙盒测试工具
├── RULE_DEVELOPMENT_GUIDE.md   # 规则开发指南
├── DEPLOYMENT.md               # 本文件
├── knowledge_base/             # 本地知识库
│   └── dynamic_rules.json      # 现有规则（需从主系统复制）
├── templates/
│   └── rule_evolver.html       # Web 界面
├── uploads/                    # 政策文件上传目录
├── sessions/                   # 会话数据目录
└── .opencode/                  # OpenCode 配置（可选）
```

## 📋 部署前准备

### 1. 复制必要文件

从主审计系统目录复制以下文件到规则演进引擎目录：

```bash
# 从主目录复制 LLM 客户端
copy ..\llm_client.py llm_client.py

# 从主目录复制规则文件到本地 knowledge_base
copy ..\knowledge_base\dynamic_rules.json knowledge_base\dynamic_rules.json

# 从主目录复制配置文件（或创建独立配置）
copy ..\config.ini ..\config.ini
```

### 2. 安装依赖

```bash
pip install Flask==3.1.2
pip install Werkzeug==3.1.5
pip install blinker==1.9.0
pip install openai==1.64.0
pip install pandas==2.3.3
```

### 3. 配置 LLM API

确保 `../config.ini` 中配置了有效的 LLM API：

```ini
[LLM_API_1]
api_key = your-api-key
base_url = https://your-llm-provider.com
model_name = qwen-plus-latest
```

## 🚀 启动服务

### Web 应用模式（推荐）

```bash
python web_app.py
```

服务将在 `http://0.0.0.0:5001` 启动。

### 命令行模式

```bash
python rule_evolver.py --policy knowledge_base/2025年9月代理购电价格.md
```

## 🔄 规则同步流程

### 从主系统获取最新规则

当主系统的规则更新后，需要手动同步：

```bash
# 在主系统服务器上
scp knowledge_base/dynamic_rules.json user@rule-evolver-server:/path/to/rule_evolver_engine/knowledge_base/

# 或通过共享目录
copy \\main-server\audit\knowledge_base\dynamic_rules.json knowledge_base\
```

### 将新规则部署到主系统

规则演进引擎生成的新规则需要手动审核后部署：

1. 在规则演进引擎中下载生成的规则 JSON
2. 人工审核规则逻辑和代码
3. 将规则合并到主系统的 `dynamic_rules.json`
4. 重启主审计系统以加载新规则

## 🔒 安全建议

1. **防火墙配置**：仅允许特定 IP 访问 5001 端口
2. **修改密钥**：将 `web_app.py` 中的 `app.secret_key` 改为随机值
3. **HTTPS**：生产环境使用 Nginx 反向代理启用 HTTPS
4. **访问控制**：添加用户认证机制

## 📝 维护说明

### 定期更新规则库

建议每月或每次政策更新时同步规则文件：

```bash
# 同步规则
python sync_rules.py --from main-server

# 验证规则完整性
python test_rule_evolution.py --validate
```

### 监控日志

查看服务运行日志：

```bash
tail -f rule_evolver_engine.log
```

## 🐛 故障排查

### 问题1：LLM 调用失败

**症状**：分析阶段显示"LLM 调用失败"

**解决**：
1. 检查 `config.ini` 中的 API 密钥
2. 测试网络连接：`curl https://your-llm-provider.com`
3. 查看 llm_client.py 日志输出

### 问题2：规则数量显示为 0

**症状**：AI 显示"当前系统已有 0 条规则"

**解决**：
1. 确认 `knowledge_base/dynamic_rules.json` 文件存在
2. 检查文件内容格式（键名应为 `dynamic_rules`）
3. 查看控制台 DEBUG 日志

### 问题3：代码生成失败

**症状**：代码生成阶段显示"无法通过测试"

**解决**：
1. 检查测试数据文件是否存在（需要 `../input_data/` 目录）
2. 查看错误日志了解具体错误
3. 手动在沙盒中测试生成的代码

## 📞 技术支持

如有问题，请查看：
- `RULE_DEVELOPMENT_GUIDE.md` - 规则开发指南
- `test_rule_evolution.py` - 测试工具源码
- 主审计系统的 `agents.md` - 系统架构说明
