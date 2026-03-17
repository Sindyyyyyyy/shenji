#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
规则演进引擎 Web 应用
提供交互式的规则开发界面
"""

import os
import sys
import json
import uuid
from datetime import datetime
from pathlib import Path
from flask import Flask, render_template, request, jsonify, send_file, session
from werkzeug.utils import secure_filename

# 添加父目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from llm_client import LLMClient
from test_rule_evolution import run_sandbox_test

# 明确指定 template 和 static 文件夹以避免 Flask 自动查找问题
template_dir = Path(__file__).parent / 'templates'
static_dir = Path(__file__).parent / 'static'

app = Flask(__name__, 
           template_folder=str(template_dir),
           static_folder=str(static_dir) if static_dir.exists() else None)
app.secret_key = 'rule-evolver-secret-key-2026'  # 生产环境应使用环境变量
app.config['UPLOAD_FOLDER'] = Path(__file__).parent / 'uploads'
app.config['SESSION_FOLDER'] = Path(__file__).parent / 'sessions'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB

# 确保目录存在
app.config['UPLOAD_FOLDER'].mkdir(exist_ok=True)
app.config['SESSION_FOLDER'].mkdir(exist_ok=True)

# 初始化 LLM 客户端
config_path = Path(__file__).parent.parent / "config.ini"
llm_client = LLMClient(config_path=str(config_path))

# 加载开发指南
guide_path = Path(__file__).parent / "RULE_DEVELOPMENT_GUIDE.md"
with open(guide_path, 'r', encoding='utf-8') as f:
    DEV_GUIDE = f.read()


class SessionManager:
    """会话管理器"""
    
    @staticmethod
    def create_session():
        """创建新会话"""
        session_id = str(uuid.uuid4())
        session_data = {
            'id': session_id,
            'created_at': datetime.now().isoformat(),
            'stage': 'upload',  # upload, analysis, dialogue, code_gen, review, done
            'policy_file': None,
            'policy_content': None,
            'conversation': [],
            'rule_proposal': None,
            'generated_code': None,
            'test_result': None
        }
        
        session_file = app.config['SESSION_FOLDER'] / f"{session_id}.json"
        with open(session_file, 'w', encoding='utf-8') as f:
            json.dump(session_data, f, ensure_ascii=False, indent=2)
        
        return session_id
    
    @staticmethod
    def load_session(session_id):
        """加载会话"""
        session_file = app.config['SESSION_FOLDER'] / f"{session_id}.json"
        if not session_file.exists():
            return None
        
        with open(session_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    @staticmethod
    def save_session(session_data):
        """保存会话"""
        session_id = session_data['id']
        session_file = app.config['SESSION_FOLDER'] / f"{session_id}.json"
        with open(session_file, 'w', encoding='utf-8') as f:
            json.dump(session_data, f, ensure_ascii=False, indent=2)


@app.route('/')
def index():
    """主页"""
    return render_template('rule_evolver.html')


@app.route('/api/session/create', methods=['POST'])
def create_session():
    """创建新会话"""
    session_id = SessionManager.create_session()
    session['rule_evolver_id'] = session_id
    return jsonify({'success': True, 'session_id': session_id})


@app.route('/api/policy/upload', methods=['POST'])
def upload_policy():
    """上传政策文件"""
    session_id = session.get('rule_evolver_id')
    if not session_id:
        return jsonify({'success': False, 'error': '会话不存在'}), 400
    
    if 'file' not in request.files:
        return jsonify({'success': False, 'error': '未上传文件'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'success': False, 'error': '文件名为空'}), 400
    
    if not file.filename.endswith('.md'):
        return jsonify({'success': False, 'error': '仅支持 .md 文件'}), 400
    
    # 保存文件
    filename = secure_filename(file.filename)
    filepath = app.config['UPLOAD_FOLDER'] / f"{session_id}_{filename}"
    file.save(filepath)
    
    # 读取内容
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 更新会话
    session_data = SessionManager.load_session(session_id)
    session_data['policy_file'] = filename
    session_data['policy_content'] = content
    session_data['stage'] = 'analysis'
    SessionManager.save_session(session_data)
    
    return jsonify({
        'success': True,
        'filename': filename,
        'content_preview': content[:500]
    })


@app.route('/api/analysis/start', methods=['POST'])
def start_analysis():
    """开始分析政策"""
    session_id = session.get('rule_evolver_id')
    if not session_id:
        return jsonify({'success': False, 'error': '会话不存在'}), 400
    
    session_data = SessionManager.load_session(session_id)
    if not session_data or not session_data.get('policy_content'):
        return jsonify({'success': False, 'error': '未上传政策文件'}), 400
    
    # 加载现有规则（从本地 knowledge_base 加载）
    rules_file = Path(__file__).parent / 'knowledge_base' / 'dynamic_rules.json'
    existing_rules = []
    if rules_file.exists():
        with open(rules_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
            # 注意：键名是 dynamic_rules 不是 rules
            existing_rules = data.get('dynamic_rules', [])
    else:
        print(f"警告: 规则文件不存在: {rules_file}")
        print(f"       请确保已将 dynamic_rules.json 复制到 rule_evolver_engine/knowledge_base/ 目录")
    
    print(f"[DEBUG] 成功加载 {len(existing_rules)} 条现有规则")
    
    existing_rule_names = [r.get('name', '') for r in existing_rules]
    
    # 提供3个完整的规则示例供参考
    rule_examples = existing_rules[:3] if len(existing_rules) >= 3 else existing_rules
    rule_examples_text = json.dumps(rule_examples, ensure_ascii=False, indent=2)
    
    # 加载CSV结构文档
    csv_schema_path = Path(__file__).parent / 'knowledge_base' / 'CSV_SCHEMA.md'
    csv_schema_doc = ""
    if csv_schema_path.exists():
        with open(csv_schema_path, 'r', encoding='utf-8') as f:
            csv_schema_doc = f.read()
    
    # 构造分析提示词
    prompt = f"""
## 你的角色
你是电力审计系统的规则开发专家，负责将电价政策转化为可执行的 Python 审计规则。

## 当前任务
分析新上传的政策文件，判断是否需要创建新的审计规则。

## 政策文件信息
**文件名**: {session_data['policy_file']}

**政策内容**（前5000字）:
```
{session_data['policy_content'][:5000]}
```

## 现有审计规则总览
当前系统已有 {len(existing_rules)} 条审计规则，包括：
{json.dumps(existing_rule_names, ensure_ascii=False, indent=2)}

## 现有规则示例（供参考）
以下是3条完整的现有规则示例，展示规则的结构和编写方式：

```json
{rule_examples_text}
```

## 数据结构说明（关键！必读）

{csv_schema_doc}

## 规则编写规范（重要！）

### 可用的预注入变量（完整列表）
规则代码执行时可以直接使用以下变量，**请勿使用列表之外的变量名**：

**核心数据源：**
- `df`: pandas DataFrame（月度电费明细，多行）
- `profile`: dict（用户档案，单行记录）
- `pd`: pandas模块引用

**预处理的业务指标：**
- `capacity`: float（变压器容量kVA）
- `voltage`: str（电压等级）
- `total_energy`: float（月度总电量kWh）
- `total_fee_yuan`: float（月度总电费元）
- `base_fee_val`: float（基本电费元）
- `category`: str（用电类别标准化）
- `billing_system`: str（计费方式标准化）
- `raw_category`: str（用电类别原始值）
- `raw_system`: str（计费方式原始值）
- `customer_id`: str（客户编号）

**预匹配的列名变量（值为列名字符串或None）：**
- `col_energy`: 电量列
- `col_price_dg`: 代购电价列
- `col_fee_dg`: 代购电费列
- `col_price_sp`: 输配电价列
- `col_price_xs`: 线损电价列
- `col_price_xt`: 系统运行费电价列
- `col_price_daigou`: 代购电费电价列
- `col_fee_sp`: 输配电费列
- `col_category_bill`: 账单类别列
- `col_time_period`: 时段类型列
- `col_metering_point`: 计量点序号列

**配置与输出：**
- `rules_config`: dict（全局规则配置）
- `month_rules`: dict（当月规则配置）
- `lookup_month`: str（月份字符串）
- `findings`: list（输出容器）

**辅助函数：**
- `get_col(df, names)`: 从列名列表找第一个存在的列
- `load_kb_json(filename)`: 加载knowledge_base中的JSON文件

### 规则输出格式
审计发现必须通过 `findings.append()` 添加，格式为：
```python
findings.append({{
    'item': '审计项名称',
    'policy_basis': '政策依据',
    'finding': '发现描述',
    'conclusion': '合规' 或 '存在风险',
    'bill_value': '账单值',
    'calculated_value': '理论值'
}})
```

## 你的分析任务
1. **理解政策要点**：提取政策中的关键审计点（如电价标准、计算公式、比例关系）
2. **对比现有规则**：判断这些审计点是否已被现有规则覆盖
3. **提出规则建议**：如需新建规则，用自然语言描述规则逻辑（不要写代码）

## 输出格式
请按以下 Markdown 格式输出：

### 政策摘要
[3-5句话概括政策核心内容，包括适用对象、主要规定等]

### 政策中的审计要点
[列出政策中需要审计的关键点，如：
- 峰谷分时电价比例是否符合 2.125:1.7:1:0.38
- 基本电费计算是否正确
- 政府性基金及附加是否准确
等]

### 与现有规则的对比
[说明：
- 哪些审计点已被现有规则覆盖（列出规则名）
- 哪些审计点是新的、未覆盖的]

### 建议的新规则
[如果需要新建规则，描述：
- **规则名称**：简洁描述性的名称
- **规则目的**：解决什么审计问题
- **审计逻辑**：详细说明如何检查（使用哪些变量、进行什么计算、什么情况算异常）
- **预期输出**：会产生什么样的审计发现]

如果不需要新建规则，请明确说明原因。
"""
    
    messages = [
        {"role": "system", "content": "你是一个电力审计专家，擅长分析政策并设计审计规则。"},
        {"role": "user", "content": prompt}
    ]
    
    response = llm_client.generate_completion(messages)
    
    if not response:
        return jsonify({'success': False, 'error': 'LLM 调用失败'}), 500
    
    # 保存分析结果
    session_data['conversation'].append({
        'role': 'assistant',
        'content': response,
        'timestamp': datetime.now().isoformat()
    })
    session_data['stage'] = 'dialogue'
    SessionManager.save_session(session_data)
    
    return jsonify({
        'success': True,
        'analysis': response
    })


@app.route('/api/dialogue/send', methods=['POST'])
def send_dialogue():
    """发送对话消息"""
    session_id = session.get('rule_evolver_id')
    if not session_id:
        return jsonify({'success': False, 'error': '会话不存在'}), 400
    
    data = request.get_json()
    user_message = data.get('message', '')
    
    if not user_message:
        return jsonify({'success': False, 'error': '消息为空'}), 400
    
    session_data = SessionManager.load_session(session_id)
    
    # 添加用户消息
    session_data['conversation'].append({
        'role': 'user',
        'content': user_message,
        'timestamp': datetime.now().isoformat()
    })
    
    # 构造对话历史
    messages = [
        {"role": "system", "content": "你是一个电力审计专家，正在与用户讨论新政策的审计规则设计。请根据用户的反馈修改你的建议。"}
    ]
    
    for msg in session_data['conversation']:
        messages.append({
            "role": msg['role'],
            "content": msg['content']
        })
    
    # 调用 LLM
    response = llm_client.generate_completion(messages)
    
    if not response:
        return jsonify({'success': False, 'error': 'LLM 调用失败'}), 500
    
    # 保存助手回复
    session_data['conversation'].append({
        'role': 'assistant',
        'content': response,
        'timestamp': datetime.now().isoformat()
    })
    SessionManager.save_session(session_data)
    
    return jsonify({
        'success': True,
        'response': response
    })


@app.route('/api/dialogue/approve', methods=['POST'])
def approve_proposal():
    """批准规则建议，开始生成代码"""
    session_id = session.get('rule_evolver_id')
    if not session_id:
        return jsonify({'success': False, 'error': '会话不存在'}), 400
    
    data = request.get_json()
    final_proposal = data.get('proposal', '')
    
    session_data = SessionManager.load_session(session_id)
    session_data['rule_proposal'] = final_proposal
    session_data['stage'] = 'code_gen'
    SessionManager.save_session(session_data)
    
    # 加载规则示例（从本地 knowledge_base 加载）
    rules_file = Path(__file__).parent / 'knowledge_base' / 'dynamic_rules.json'
    existing_rules = []
    if rules_file.exists():
        with open(rules_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
            # 注意：键名是 dynamic_rules 不是 rules
            existing_rules = data.get('dynamic_rules', [])
    else:
        print(f"警告: 规则文件不存在: {rules_file}")
        print(f"       请确保已将 dynamic_rules.json 复制到 rule_evolver_engine/knowledge_base/ 目录")
    
    print(f"[DEBUG] 代码生成阶段：加载了 {len(existing_rules)} 条规则作为示例")
    rule_examples = existing_rules[:2] if len(existing_rules) >= 2 else existing_rules
    
    # 加载CSV结构文档
    csv_schema_path = Path(__file__).parent / 'knowledge_base' / 'CSV_SCHEMA.md'
    csv_schema_doc = ""
    if csv_schema_path.exists():
        with open(csv_schema_path, 'r', encoding='utf-8') as f:
            csv_schema_doc = f.read()
    
    # 生成代码
    prompt = f"""
## 你的任务
根据 **原始政策文件** 和 **用户批准的规则建议**，生成完整的、可执行的 Python 审计代码。

## 原始政策文件内容（核心依据）
{session_data['policy_content'][:5000]}

## 用户批准的规则建议（设计指导）
{final_proposal}

## 数据结构说明（关键！）

{csv_schema_doc}

## 编写规范（严格遵守！）

### 1. 完整的预注入变量列表
`
**核心数据源：**
- `df`: pandas.DataFrame（月度电费明细，多行数据）
- `profile`: dict（用户档案，单行记录）
- `pd`: pandas模块引用

**预处理的业务指标：**
- `capacity`: float（变压器容量kVA）
- `voltage`: str（电压等级，如"10kV"）
- `total_energy`: float（月度总电量kWh）
- `total_fee_yuan`: float（月度总电费元）
- `base_fee_val`: float（基本电费元）
- `category`: str（用电类别，标准化后）
- `billing_system`: str（计费方式，"两部制"或"单一制"）
- `raw_category`: str（用电类别原始值）
- `raw_system`: str（计费方式原始值）
- `customer_id`: str（客户编号）

**预匹配的DataFrame列名（值为列名字符串或None）：**
- `col_energy`: 电量列
- `col_price_dg`: 代购电价列
- `col_fee_dg`: 代购电费列
- `col_price_sp`: 输配电价列
- `col_price_xs`: 线损电价列
- `col_price_xt`: 系统运行费电价列
- `col_price_daigou`: 代购电费电价列
- `col_fee_sp`: 输配电费列
- `col_category_bill`: 账单类别列
- `col_time_period`: 时段类型列
- `col_metering_point`: 计量点序号列

**配置与输出：**
- `rules_config`: dict（全局规则配置）
- `month_rules`: dict（当月规则配置）
- `lookup_month`: str（月份字符串，如"202401"）
- `findings`: list（输出容器，必须用append添加结果）

**辅助函数：**
- `get_col(df, names)`: 从列名列表找第一个存在的列
- `load_kb_json(filename)`: 从knowledge_base/加载JSON文件

### 2. 变量使用约束（极其重要！）

✅ **必须使用预匹配的列名变量**：
```python
# 正确：使用预匹配的列名变量
if col_energy:
    total = df[col_energy].sum()

# 错误：硬编码列名（不同批次可能不存在）
total = df['电量'].sum()  # 可能报错KeyError
```

✅ **必须安全访问profile字典**：
```python
# 正确：使用.get()方法
voltage = str(profile.get('电压等级', '未知'))

# 错误：直接索引（键可能不存在）
voltage = profile['电压等级']  # 可能报错KeyError
```

✅ **禁止使用不存在的变量名**：
❌ 不要使用：`customer_name`, `user_voltage`, `total_bill`, `price`, `fee` 等
✅ 必须使用上述列表中明确存在的变量

### 3. 输出格式（极其重要！必须使用英文字段名！）

**审计发现的字典结构必须使用以下英文字段名**（不要使用中文！）：

```python
findings.append({{
    'item': '审计项名称',              # ✅ 正确：使用 'item'
    'policy_basis': '政策依据',        # ✅ 正确：使用 'policy_basis'
    'finding': '发现描述',             # ✅ 正确：使用 'finding'
    'conclusion': '合规' 或 '存在风险', # ✅ 正确：使用 'conclusion'
    'bill_value': '账单值',            # ✅ 正确：使用 'bill_value'
    'calculated_value': '理论值'       # ✅ 正确：使用 'calculated_value'
}})
```

**错误示例（禁止使用中文字段名）**：
```python
# ❌ 错误：不要使用中文字段名
findings.append({{
    '审计项': '...',      # ❌ 应该是 'item'
    '政策依据': '...',    # ❌ 应该是 'policy_basis'
    '发现': '...',        # ❌ 应该是 'finding'
    '结论': '...',        # ❌ 应该是 'conclusion'
    '账单值': '...',      # ❌ 应该是 'bill_value'
    '理论值': '...'       # ❌ 应该是 'calculated_value'
}})
```

### 4. 代码示例（参考现有规则）

以下是系统中已有规则的代码示例，展示正确的编写风格：

```python
{rule_examples[0].get('code', '') if len(rule_examples) > 0 else '# 暂无示例'}
```

### 5. 算术运算规范（极其重要！必须遵守！）

**✅ 正确做法 - 使用标准Python语法**：
```python
# 加法：直接使用 + 或 sum()
total = value1 + value2 + value3
total = sum([value1, value2, value3])

# 乘法：直接使用 *
result = quantity * price

# 除法：直接使用 /
ratio = numerator / denominator if denominator != 0 else 0

# 其他：round(), abs(), min(), max()
rounded = round(value, 2)
diff = abs(actual - theoretical)
```

**❌ 错误做法 - 不要使用不存在的函数**：
```python
# 以下函数都不存在于执行环境，禁止使用！
total = calculate_sum(numbers=[a, b, c])  # ❌
result = calculate_product(numbers=[x, y])  # ❌
diff = calculate_difference(a, b)  # ❌
```

### 6. 编码最佳实践
- **列存在性检查**：使用列名变量前必须检查是否为None
- **异常处理**：用try-except包裹可能出错的代码
- **空值处理**：使用pd.to_numeric(..., errors='coerce').fillna(0)
- **字符串转数字**：profile字段可能是字符串，使用float()转换
- **单位转换**：注意"分/千瓦时"需要除以100转换为"元/千瓦时"

### 7. “无目标取值”兜底输出（必须）
当规则逻辑依赖“字段取值包含某关键词/枚举”（如“蓄冷”）时，必须加入兜底：
- 列存在，但没有任何记录匹配关键词时，仍然要输出 findings，以确保审计人员知道该规则已执行但无匹配数据。
- findings 的 conclusion 必须为 "合规"，但 finding 要明确说明“未出现目标取值，无法判断政策适用性”
- 同时记录到 missing_value_fields 列表中，格式如下：
# 规则内部必须维护该列表
missing_value_fields = []

missing_value_fields.append({{
    "field": "字段名或列名",
    "meaning": "未出现‘关键词’，无法判断政策适用性"
}})
注意：missing_value_fields 必须是一个 list，可包含多个 dict。

## 输出要求

请返回标准 JSON 格式（不要使用 Markdown 代码块包裹）：

{{
  "name": "规则名称",
  "description": "规则用途描述",
  "priority": 优先级数字(1-100，越大越优先),
  "code": "完整的Python代码（多行字符串）"
}}

**关键**：`code` 字段必须是可直接执行的 Python 代码字符串，使用真实换行符，不要用 \\n 转义。
"""
    
    messages = [
        {"role": "system", "content": "你是一个 Python 代码专家，擅长编写电力审计规则代码。"},
        {"role": "user", "content": prompt}
    ]
    
    response = llm_client.generate_completion(messages)
    
    if not response:
        return jsonify({'success': False, 'error': 'LLM 调用失败'}), 500
    
    # 解析 JSON
    rule_json = _extract_json_from_response(response)
    
    if not rule_json:
        return jsonify({'success': False, 'error': '无法解析生成的规则 JSON'}), 500
    
    # 清理代码
    if 'code' in rule_json:
        rule_json['code'] = _clean_code(rule_json['code'])
    # 测试代码
    test_csv = Path(__file__).parent.parent / "input_data" / "1021客户1" / "202401" / "202401.csv"
    profile_csv = Path(__file__).parent.parent / "input_data" / "1021客户1" / "202401" / "用户档案.csv"

    max_attempts = 5
    for attempt in range(1, max_attempts + 1):
        rule_str = json.dumps(rule_json, ensure_ascii=False)
        test_result = run_sandbox_test(rule_str, str(test_csv), str(profile_csv))
        
        if test_result.get('success'):
            # 补充缺失字段归一化
            test_result['missing_fields'] = _extract_missing_fields(test_result)
            
            # 生成逻辑说明（放在最终成功后，避免被修复覆盖）
            explanation_prompt = f"""
            请作为电力审计专家，将以下 Python 代码翻译成审计人员（非技术人员）能听懂的业务逻辑说明。
            
            代码内容：
            {rule_json['code']}
            
            要求：
            1. 使用序号列出审计步骤。
            2. 明确说明判断异常的标准（例如：当XX大于YY时，判定为异常）。
            3. 说明该规则使用了哪些关键业务指标（如电压、容量等）。
            4. 语言专业且简洁。
            """
            explanation_msg = [
                {"role": "system", "content": "你是一个擅长业务沟通的电力审计专家。"},
                {"role": "user", "content": explanation_prompt}
            ]
            explanation_res = llm_client.generate_completion(explanation_msg)

            rule_json['explanation'] = explanation_res
            # 测试成功
            session_data['generated_code'] = rule_json
            session_data['test_result'] = test_result
            SessionManager.save_session(session_data)
            return jsonify({
                'success': True,
                'rule': rule_json,
                'test_result': test_result,
                'attempts': attempt
            })
        else:
            # 测试失败，尝试修正
            if attempt < max_attempts:
                rule_json = _fix_code_with_llm(rule_json, test_result)
                if not rule_json:
                    break

    # 所有尝试都失败
    return jsonify({
        'success': False,
        'error': '代码生成失败，无法通过测试',
        'last_error': test_result.get('error', '')
    }), 500


@app.route('/api/code/update', methods=['POST'])
def update_code():
    """用户修改代码"""
    session_id = session.get('rule_evolver_id')
    if not session_id:
        return jsonify({'success': False, 'error': '会话不存在'}), 400
    
    data = request.get_json()
    updated_code = data.get('code', '')
    
    session_data = SessionManager.load_session(session_id)
    
    if not session_data.get('generated_code'):
        return jsonify({'success': False, 'error': '尚未生成代码'}), 400
    
    # 更新代码
    session_data['generated_code']['code'] = updated_code
    
    # 重新测试
    test_csv = Path(__file__).parent.parent / "input_data" / "1021客户1" / "202401" / "202401.csv"
    profile_csv = Path(__file__).parent.parent / "input_data" / "1021客户1" / "202401" / "用户档案.csv"
    rule_str = json.dumps(session_data['generated_code'], ensure_ascii=False)
    test_result = run_sandbox_test(rule_str, str(test_csv), str(profile_csv))
    # 如果发现使用了虚拟数据，且真实审计结果为0
    if test_result.get('success'):
        v_usage = test_result.get('virtual_usage', [])
        if v_usage and test_result.get('findings_count') == 0:
            # 这种情况说明：代码能跑，但因为没数据，啥也没算出来
            # 我们可以把这个信息返回给前端，甚至自动触发 LLM 修正
            test_result['warning'] = "警告：当前代码依赖虚拟字段运行，且未产生实际审计结论。请检查字段匹配逻辑。"
    # 归一化缺失字段
    test_result['missing_fields'] = _extract_missing_fields(test_result)
    #session_data['test_result'] = test_result
    SessionManager.save_session(session_data)
    
    return jsonify({
        'success': True,
        'test_result': test_result
    })


@app.route('/api/code/download', methods=['GET'])
def download_code():
    """下载最终规则"""
    session_id = session.get('rule_evolver_id')
    if not session_id:
        return jsonify({'success': False, 'error': '会话不存在'}), 400
    
    session_data = SessionManager.load_session(session_id)
    
    if not session_data.get('generated_code'):
        return jsonify({'success': False, 'error': '尚未生成代码'}), 400
    
    # 生成下载文件
    rule = session_data['generated_code']
    filename = f"rule_{rule.get('name', 'unnamed')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    filepath = app.config['SESSION_FOLDER'] / filename
    
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(rule, f, ensure_ascii=False, indent=2)
    
    return send_file(
        filepath,
        as_attachment=True,
        download_name=filename,
        mimetype='application/json'
    )


def _extract_json_from_response(response):
    """从 LLM 响应中提取 JSON"""
    if not response:
        return None
    
    try:
        return json.loads(response)
    except:
        pass
    
    import re
    json_match = re.search(r'```(?:json)?\s*(\{[\s\S]*?\})\s*```', response)
    if json_match:
        try:
            return json.loads(json_match.group(1))
        except:
            pass
    
    json_match = re.search(r'(\{[\s\S]*?("(name|code)"[\s\S]*?)\})', response)
    if json_match:
        try:
            return json.loads(json_match.group(1))
        except:
            pass
    
    return None


def _clean_code(code):
    """清理代码中的转义字符"""
    if not code:
        return code
    
    cleaned = code.replace('\\n', '\n')
    cleaned = cleaned.replace('\\t', '\t')
    cleaned = cleaned.replace("\\'", "'")
    cleaned = cleaned.replace('\\"', '"')
    
    return cleaned

def _extract_missing_fields(test_result):
    """从测试结果中提取缺失字段（兼容多种结构）"""
    if not test_result:
        return []
    missing = []
    v = test_result.get('virtual_usage', [])

    if isinstance(v, list):
        for item in v:
            name = None
            if isinstance(item, str):
                name = item
            elif isinstance(item, dict):
                for key in ('field', 'column', 'col', 'name', 'col_name', 'column_name', 'missing_field', 'missing_column'):
                    if key in item and item[key]:
                        name = str(item[key])
                        break
                if name is None:
                    name = json.dumps(item, ensure_ascii=False)
            else:
                name = str(item)
            
            if name and name not in missing:
                missing.append(name)
    elif isinstance(v, dict):
        for k in v.keys():
            if str(k) not in missing:
                missing.append(str(k))

    return missing

def _fix_code_with_llm(rule_json, test_result):
    """使用 LLM 修正代码"""
    prompt = f"""
## 任务
修正以下审计规则代码中的错误。

## 原始规则
```json
{json.dumps(rule_json, ensure_ascii=False, indent=2)}
```

## 错误信息
{test_result.get('error', '')}

## 错误堆栈
```
{test_result.get('traceback', '')}
```

## 要求
1. 分析错误原因并修正
2. 保持 name、description、priority 不变
3. 返回修正后的完整 JSON

输出格式：
{{
  "name": "...",
  "description": "...",
  "priority": ...,
  "code": "修正后的代码"
}}
"""
    
    messages = [
        {"role": "system", "content": "你是 Python 调试专家。"},
        {"role": "user", "content": prompt}
    ]
    
    response = llm_client.generate_completion(messages)
    
    if not response:
        return None
    
    fixed_rule = _extract_json_from_response(response)
    if fixed_rule and 'code' in fixed_rule:
        fixed_rule['code'] = _clean_code(fixed_rule['code'])
    
    return fixed_rule


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5001)
