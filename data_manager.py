# data_manager.py

import os
import pandas as pd
import configparser
import json
from werkzeug.utils import secure_filename


class DataManager:
    """
    负责管理文件路径、读取数据和管理知识库元数据。
    """
    METADATA_FILE = "knowledge_base_metadata.json"
    PROMPT_CONFIG_FILE = "prompt_config.json"  # 提示词配置文件

    def __init__(self, config_path="config.ini"):
        self.config_path = config_path
        self.config = configparser.ConfigParser()
        if not self.config.read(config_path, encoding='utf-8'):
            raise FileNotFoundError(f"未找到配置文件: {config_path}")

        self.kb_dir = self.config['PATHS']['KNOWLEDGE_BASE_DIR']
        self.input_dir = self.config['PATHS']['INPUT_DATA_DIR']
        self.output_dir = self.config['PATHS']['OUTPUT_REPORT_DIR']

        # 确保目录存在
        os.makedirs(self.kb_dir, exist_ok=True)
        os.makedirs(self.input_dir, exist_ok=True)
        os.makedirs(self.output_dir, exist_ok=True)

        self.kb_metadata = self._load_kb_metadata()
        self.prompt_templates = self._load_prompt_templates()
        self._sync_kb_metadata()

        # --- 知识库元数据管理 ---

    def _load_kb_metadata(self):
        """加载知识库元数据文件"""
        meta_path = os.path.join(self.kb_dir, self.METADATA_FILE)
        if os.path.exists(meta_path):
            try:
                with open(meta_path, 'r', encoding='utf-8') as f:
                    content = ''.join(f.readlines())
                    return json.loads(content)
            except Exception as e:
                print(f"加载知识库元数据失败: {e}")
                return self._create_default_metadata()

        return self._create_default_metadata()

    def _create_default_metadata(self):
        """创建默认的元数据，确保必选文件存在"""
        default_meta = {}

        core_files = {
            "特殊行业电费规则.md": {
                "description": "电动汽车、蓄冷、污水处理等特殊行业的电价政策。",
                "applicable_types": ["工商业", "特殊行业"],
                "usage_tier": "mandatory",
                "is_selector_input": False
            },
            "广东省 第三监管周期输配电价表P020230515609052875117.pdf": {
                "description": "工商业用户输配电价标准。",
                "applicable_types": ["工商业"],
                "usage_tier": "mandatory",
                "is_selector_input": False
            },
            "广州市电价价目表.md": {
                "description": "居民生活和农业生产用电的目录电价。",
                "applicable_types": ["居民", "农业"],
                "usage_tier": "optional",
                "is_selector_input": False
            }
        }

        for filename in os.listdir(self.kb_dir):
            if filename == self.METADATA_FILE or filename.startswith('.'):
                continue

            is_core_file = False
            for core_filename, core_data in core_files.items():
                if filename == core_filename:
                    default_meta[core_filename] = core_data
                    is_core_file = True
                    break

            if not is_core_file and filename.endswith(('.md', '.csv', '.txt', '.pdf')):
                default_meta[filename] = {
                    "description": f"新发现的文件 {filename}。",
                    "applicable_types": ["未知"],
                    "usage_tier": "optional",
                    "is_selector_input": False
                }

        return default_meta

    def _save_kb_metadata(self):
        """保存当前知识库元数据到文件"""
        meta_path = os.path.join(self.kb_dir, self.METADATA_FILE)
        self.kb_metadata = {
            k: v for k, v in self.kb_metadata.items()
            if os.path.exists(os.path.join(self.kb_dir, k)) or k == self.METADATA_FILE
        }
        with open(meta_path, 'w', encoding='utf-8') as f:
            json.dump(self.kb_metadata, f, ensure_ascii=False, indent=2)

    def _sync_kb_metadata(self):
        """同步文件系统和元数据：删除不存在的文件，添加新文件"""
        current_files = set(os.listdir(self.kb_dir))

        keys_to_remove = [f for f in self.kb_metadata if f not in current_files and f != self.METADATA_FILE]
        for f in keys_to_remove:
            del self.kb_metadata[f]
            print(f"同步: 移除元数据中不存在的文件 {f}")

        for f in current_files:
            if f not in self.kb_metadata and f != self.METADATA_FILE and not f.startswith('.') and f.endswith(
                    ('.md', '.csv', '.txt', '.pdf')):
                self.kb_metadata[f] = {
                    "description": f"新上传的政策文件 {f}，请编辑描述和适用类型。",
                    "applicable_types": ["未知"],
                    "usage_tier": "optional",
                    "is_selector_input": False
                }
                print(f"同步: 添加新文件 {f} 到元数据")

        self._save_kb_metadata()

    def update_kb_file_metadata(self, filename, description, applicable_types, usage_tier, is_selector_input):
        """更新单个文件的元数据"""

        if filename in self.kb_metadata:

            if usage_tier not in ["mandatory", "optional", "disabled"]:
                usage_tier = "optional"

            self.kb_metadata[filename].update({
                "description": description,
                "applicable_types": applicable_types,
                "usage_tier": usage_tier,
                "is_selector_input": is_selector_input
            })
            self._save_kb_metadata()
            return True
        return False

    def get_kb_list_with_metadata(self):
        """获取所有知识库文件及其元数据"""
        self._sync_kb_metadata()
        return [{"filename": k, **v} for k, v in self.kb_metadata.items() if k != self.METADATA_FILE]

    # --- 知识库内容加载 ---

    def def_get_kb_content(self, filename):
        """根据文件名获取单个知识库文件的内容"""
        filepath = os.path.join(self.kb_dir, filename)
        if not os.path.exists(filepath):
            return None

        content = None
        try:
            if filename.endswith('.csv'):
                df = pd.read_csv(filepath, dtype=str)
                content = df.to_markdown(index=False)
            elif filename.endswith(('.md', '.txt', '.pdf')):
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = ''.join(f.readlines())
        except Exception as e:
            print(f"读取知识库文件 {filename} 失败: {e}")
            return None
        return content

    def get_all_kb_policies(self):
        """加载所有知识库中的政策文件及其元数据"""
        kb_content = {}
        self._sync_kb_metadata()

        for filename, metadata in self.kb_metadata.items():
            if filename == self.METADATA_FILE:
                continue

            content = self.def_get_kb_content(filename)

            if content is not None:
                kb_content[filename] = {
                    "content": content,
                    "metadata": metadata
                }

        return kb_content

    # --- 文件上传和删除 ---

    def upload_kb_file(self, file_storage):
        """处理文件上传"""
        filename = secure_filename(file_storage.filename)
        filepath = os.path.join(self.kb_dir, filename)

        if os.path.exists(filepath):
            return False, "文件已存在，请先删除或重命名。"

        if not filename.lower().endswith(('.md', '.csv', '.txt', '.pdf')):
            return False, "不支持的文件类型。仅支持 .md, .csv, .txt, .pdf。"

        file_storage.save(filepath)
        self._sync_kb_metadata()
        return True, filename

    def delete_kb_file(self, filename):
        """删除知识库文件及其元数据"""

        protected_files = [
            "特殊行业电费规则.md",
            "广东省 第三监管周期输配电价表P020230515609052875117.pdf",
            self.METADATA_FILE
        ]
        if filename in protected_files:
            return False, f"文件 {filename} 是系统核心文件，禁止删除。"

        filepath = os.path.join(self.kb_dir, filename)
        if os.path.exists(filepath):
            os.remove(filepath)
            if filename in self.kb_metadata:
                del self.kb_metadata[filename]
                self._save_kb_metadata()
            return True, f"文件 {filename} 已成功删除。"
        return False, "文件不存在。"

    # --- 提示词模板管理 ---

    def _get_prompt_config_path(self):
        return os.path.join(self.kb_dir, self.PROMPT_CONFIG_FILE)

    def _load_prompt_templates(self):
        """加载提示词模板文件"""
        config_path = self._get_prompt_config_path()
        if os.path.exists(config_path):
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    content = ''.join(f.readlines())
                    return json.loads(content)
            except Exception as e:
                print(f"加载提示词配置文件失败: {e}")

        # 默认提示词模板（此处应与 prompt_config.json 保持一致，但为了完整性，此处保留默认结构）
        return {
            "KB_FILTER_SYSTEM": "...",  # 实际内容应来自 prompt_config.json
            "KB_FILTER_USER": "...",
            "AUDIT_SYSTEM": "...",
            "AUDIT_USER_TASK": "...",
            "REVIEW_SYSTEM": "...",
            "CONSISTENCY_SYSTEM": "...",
            "PROFILE_SYSTEM": "...",
            "SUMMARY_SYSTEM": "..."
        }

    def get_prompt_templates(self):
        """获取所有提示词模板"""
        return self.prompt_templates

    def update_prompt_template(self, template_key, content):
        """更新单个提示词模板"""
        if template_key in self.prompt_templates:
            self.prompt_templates[template_key] = content
            self._save_prompt_templates()
            return True
        return False

    def _save_prompt_templates(self):
        """保存当前提示词模板到文件"""
        config_path = self._get_prompt_config_path()
        try:
            with open(config_path, 'w', encoding='utf-8') as f:
                json.dump(self.prompt_templates, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            print(f"保存提示词配置文件失败: {e}")
            return False

    # --- 月度输入数据加载 (鲁棒性增强) ---

    def get_monthly_input_data(self, customer_id, month_str):
        """
        获取指定客户和月份的输入数据。
        """
        data_path = os.path.join(self.input_dir, customer_id, month_str)
        if not os.path.exists(data_path):
            print(f"错误: 未找到客户 {customer_id}, 月份 {month_str} 的输入数据路径: {data_path}")
            return None

        monthly_data = {}
        user_profile_markdown = None

        for filename in os.listdir(data_path):
            filepath = os.path.join(data_path, filename)

            # 假设单个用户档案文件名为 '用户档案.csv'
            if filename.lower() == '用户档案.csv':
                try:
                    df = pd.read_csv(filepath, dtype=str)

                    # 增强鲁棒性：筛选掉所有空行
                    df_cleaned = df.dropna(how='all')

                    if len(df_cleaned) < 1:
                        print(f"警告: 用户档案.csv 预期至少有一行有效数据。跳过。")
                        continue

                    # 进行转置和格式化 (取第一行作为档案)
                    df_row = df_cleaned.iloc[0]
                    df_transposed = df_row.to_frame().reset_index()
                    df_transposed.columns = ['字段', '值']

                    user_profile_markdown = df_transposed.to_markdown(index=False)
                    continue
                except Exception as e:
                    print(f"读取用户档案文件失败: {e}")
                    continue

            try:
                if filename.endswith('.csv'):
                    df = pd.read_csv(filepath, dtype=str)
                    monthly_data[filename] = df.to_markdown(index=False)
                elif filename.endswith(('.md', '.pdf')):
                    with open(filepath, 'r', encoding='utf-8') as f:
                        monthly_data[filename] = ''.join(f.readlines())
            except Exception as e:
                print(f"读取输入数据文件 {filename} 失败: {e}")

        if user_profile_markdown:
            monthly_data['user_profile_markdown'] = user_profile_markdown

        if 'user_profile_markdown' not in monthly_data:
            return None

        return monthly_data

    def get_monthly_raw_data(self, customer_id, month_str, batch_path=None):
        """
        获取指定客户和月份的原始 DataFrame 数据，用于规则引擎。
        """
        base_dir = batch_path if batch_path else self.input_dir
        
        # 兼容性处理：如果 customer_id 是 "客户2" 这种简写，尝试匹配
        actual_customer_dir = customer_id
        if not os.path.exists(os.path.join(base_dir, customer_id)):
            if os.path.exists(base_dir):
                for d in os.listdir(base_dir):
                    if customer_id in d:
                        actual_customer_dir = d
                        break

        data_path = os.path.join(base_dir, actual_customer_dir, month_str)
        if not os.path.exists(data_path):
            print(f"DataManager: 未找到路径 {data_path}")
            return None

        raw_data = {
            'bill_data': None,
            'user_profile': None
        }

        for filename in os.listdir(data_path):
            filepath = os.path.join(data_path, filename)
            # 统一处理 CSV 文件
            if filename.endswith('.csv'):
                try:
                    # 使用 utf-8-sig 处理可能存在的 BOM
                    df = pd.read_csv(filepath, dtype=str, encoding='utf-8-sig').dropna(how='all')
                    if filename.lower() == '用户档案.csv':
                        if not df.empty:
                            raw_data['user_profile'] = df.iloc[0].to_dict()
                    else:
                        # 可能是电费明细 (202401.csv 等)
                        raw_data['bill_data'] = df
                except Exception as e:
                    # 尝试 gbk 编码
                    try:
                        df = pd.read_csv(filepath, dtype=str, encoding='gbk').dropna(how='all')
                        if filename.lower() == '用户档案.csv':
                            if not df.empty:
                                raw_data['user_profile'] = df.iloc[0].to_dict()
                        else:
                            raw_data['bill_data'] = df
                    except Exception as e2:
                        print(f"读取文件 {filename} 失败: {e2}")

        return raw_data

    def get_all_audit_targets(self):
        """遍历输入目录，获取所有待审计的客户和月份组合"""
        targets = []
        if not os.path.exists(self.input_dir):
            return targets

        for customer_id in os.listdir(self.input_dir):
            customer_path = os.path.join(self.input_dir, customer_id)
            if os.path.isdir(customer_path):
                for month_str in os.listdir(customer_path):
                    month_path = os.path.join(customer_path, month_str)
                    if os.path.isdir(month_path):
                        targets.append((customer_id, month_str))
        return targets

    def get_output_path(self, customer_id, month_str, filename):
        """获取报告的完整输出路径，并确保目录存在"""
        output_path = os.path.join(self.output_dir, customer_id, month_str)
        os.makedirs(output_path, exist_ok=True)
        return os.path.join(output_path, filename)
