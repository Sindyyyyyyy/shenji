# llm_client.py

import os
import openai
import configparser
import time 
import random
from itertools import cycle
import json
from functools import reduce # ### 新增部分 ###: 导入 reduce 用于更优雅地计算乘积

class LLMClient:
    """
    封装LLM API的客户端，支持多配置滚动切换和重试机制。
    """
    def __init__(self, config_path="config.ini"):
        self.config = configparser.ConfigParser()
        if not self.config.read(config_path, encoding='utf-8'):
            raise FileNotFoundError(f"未找到配置文件: {config_path}")

        self.api_configs = []
        
        # 1. 确定所有需要加载的 API 配置部分名称
        config_sections_to_load = []
        
        # 1.1 检查主/遗留配置 [LLM_API]
        if 'LLM_API' in self.config:
            config_sections_to_load.append('LLM_API')
            
        # 1.2 扫描所有以 [LLM_API_] 开头的备用配置
        for section in self.config.sections():
            # 确保不重复添加主配置
            if section != 'LLM_API' and section.startswith('LLM_API_'):
                config_sections_to_load.append(section)

        # 2. 遍历并加载所有确定的配置
        for section_name in config_sections_to_load:
            api_section = self.config[section_name]
            
            api_key_env_var = api_section.get('LLM_API_KEY_ENV_VAR')
            api_key = os.getenv(api_key_env_var)
            
            if not api_key:
                print(f"警告: 环境变量 {api_key_env_var} 未设置。跳过配置 [{section_name}]。")
                continue
            
            # 获取 Base URL (支持直接填写的 URL 或环境变量名)
            base_url = api_section.get('LLM_BASE_URL')
            # 如果配置值看起来像环境变量占位符 ${VAR} 或直接是环境变量名，则尝试获取
            if base_url.startswith('${') and base_url.endswith('}'):
                env_var_name = base_url[2:-1]
                base_url = os.getenv(env_var_name)
            elif os.getenv(base_url): # 兼容直接写变量名的情况
                base_url = os.getenv(base_url)

            if not base_url:
                print(f"警告: 无法获取 Base URL 配置 [{section_name}]。")
                continue

            # 存储配置信息
            config_entry = {
                'name': section_name,
                'client': openai.OpenAI(
                    api_key=api_key,
                    base_url=base_url,
                    default_headers={"x-auditor-agent": "true"}
                ),
                'model_name': api_section.get('MODEL_NAME')
            }
            self.api_configs.append(config_entry)

        if not self.api_configs:
            raise ValueError("未找到任何有效的 LLM API 配置。请检查 config.ini 和环境变量。")
        
        # 3. 初始化 API 循环器
        # 使用 random.shuffle 打乱顺序，避免每次启动都从第一个 API 开始
        random.shuffle(self.api_configs)
        self.api_cycle = cycle(self.api_configs)
        self.current_config = next(self.api_cycle)
        self.model_name = self.current_config['model_name'] # 初始模型名，可能会在运行时切换

        print(f"LLMClient 初始化成功。共加载 {len(self.api_configs)} 个 API 配置。")
        print(f"初始使用配置: {self.current_config['name']} ({self.current_config['model_name']})")

    def _switch_to_next_api(self):
        """
        切换到下一个 API 配置，并等待 8 秒。
        """
        WAIT_TIME = 8
        print(f"--- API 调用失败，等待 {WAIT_TIME} 秒后切换到下一个 API ---")
        time.sleep(WAIT_TIME)
        
        self.current_config = next(self.api_cycle)
        self.model_name = self.current_config['model_name']
        print(f"--- 切换 API 配置至: {self.current_config['name']} ({self.model_name}) ---")
        return self.current_config

    # --- 步骤 1: 定义我们本地的、完全精确的计算函数 ---
    # 这是一个简单的 Python 函数，它能准确地计算数字列表的和。
    # 模型的“眼睛”会看到这个函数的描述（docstring），从而理解它的功能。
    def calculate_sum(self, numbers: list[float]) -> float:
        """
        计算一个数字列表的总和。

        Args:
            numbers: 一个包含浮点数或整数的列表。

        Returns:
            列表中所有数字的总和。
        """
        result = sum(numbers)
        return result

        # ### 新增部分 ###: 定义新的乘法函数
    def calculate_product(self, numbers: list[float]) -> float:
        """
        计算一个数字列表的乘积。

        Args:
            numbers: 一个包含浮点数或整数的列表。

        Returns:
            列表中所有数字的乘积。如果列表为空，返回 1。
        """
        if not numbers:
            return 1.0  # 空列表的乘积在数学上定义为1
        # 使用 reduce 函数计算列表中所有元素的乘积
        return reduce(lambda x, y: x * y, numbers)

    # --- 步骤 2: 为模型描述我们的函数（工具） ---
    # 我们需要用特定的 JSON 格式告诉模型我们有什么工具可用。
    # 'description' 字段非常重要，模型会根据它来判断何时使用这个工具。

    def generate_completion(self, messages):
        """
        调用LLM API生成文本，实现失败即切换的循环尝试机制。
        :param messages: OpenAI格式的消息列表。
        :return: LLM的响应文本。
        """
        # 最大尝试次数设置为 API 数量的两倍，以确保至少循环尝试两次所有配置
        MAX_TOTAL_ATTEMPTS = len(self.api_configs) * 2 
        
        # 初始等待 1 秒 (避免连续请求过快)
        time.sleep(1) 
        
        for attempt in range(MAX_TOTAL_ATTEMPTS):
            
            client = self.current_config['client']
            model = self.current_config['model_name']
            api_name = self.current_config['name']
            
            try:
                completion = client.chat.completions.create(
                    model=model,
                    messages=messages,
                    tools=[
                        {
                            "type": "function",
                            "function": {
                                "name": "calculate_sum",
                                "description": "用于计算一组数字的总和。当需要将多个费用或数值相加时使用此函数。",
                                "parameters": {
                                    "type": "object",
                                    "properties": {
                                        "numbers": {
                                            "type": "array",
                                            "description": "需要相加的数字列表，例如 [10.5, 20.0, -5.2]",
                                            "items": {"type": "number"}
                                        }
                                    },
                                    "required": ["numbers"],
                                },
                            }
                        },
                        # ### 新增部分 ###: 这是新添加的乘法工具描述
                        {
                            "type": "function",
                            "function": {
                                "name": "calculate_product",
                                "description": "用于计算一组数字的乘积。当需要将多个数值（如折扣率、倍数、税率等）相乘时使用此函数。",
                                "parameters": {
                                    "type": "object",
                                    "properties": {
                                        "numbers": {
                                            "type": "array",
                                            "description": "需要相乘的数字列表，例如 [100, 1.05, 0.9]",
                                            "items": {"type": "number"}
                                        }
                                    },
                                    "required": ["numbers"],
                                },
                            }
                        }
                    ],
                    # tool_choice="none",
                    temperature=0.0 # 审计任务应使用低温度以确保确定性
                )

                response_message = completion.choices[0].message

                # 检查模型是否决定调用工具
                if response_message.tool_calls:

                    # # 将模型的回复（包含工具调用请求）先存入消息历史
                    # messages.append(response_message)

                    # ***【核心修改点 1】***
                    # 创建一个列表，用于存放每个工具调用的执行结果
                    tool_outputs = []

                    # ***【核心修改点 2】***
                    # 遍历模型请求的每一个工具调用
                    for tool_call in response_message.tool_calls:
                        function_name = tool_call.function.name
                        function_args = json.loads(tool_call.function.arguments)

                        statement = ""  # 初始化 statement 变量
                        numbers = function_args.get('numbers', [])  # 安全地获取 numbers

                        # 根据函数名，调用我们本地对应的函数
                        if function_name == "calculate_sum":
                            function_response = self.calculate_sum(numbers)
                            statement = (
                                f"调用加法工具对 {numbers} 求和，"
                                f"得到的结果是 {function_response} 。"
                            )

                            # # 将这个调用的结果存入 tool_outputs 列表
                            # tool_outputs.append({
                            #     "tool_call_id": tool_call.id,
                            #     "role": "tool",
                            #     "name": function_name,
                            #     "content": str(function_response),  # 结果必须是字符串
                            # })
                        # 如果有其他函数，可以在这里添加 elif function_name == "other_function": ...
                        elif function_name == "calculate_product":
                            function_response = self.calculate_product(numbers)
                            statement = (
                                f"调用乘法工具对 {numbers} 求积，"
                                f"得到的结果是 {function_response} 。"
                            )
                        if statement:
                            tool_outputs.append(statement)

                    full_statement = "\n".join(tool_outputs)

                    # ***【核心修改点 3】***
                    # 将所有工具调用的结果一次性地追加到消息历史中
                    messages.append({"role": "user", "content": full_statement})

                    # 第二次调用：发送包含所有函数结果的消息历史，让模型生成最终答案
                    completion2 = client.chat.completions.create(
                        model=model,
                        messages=messages,
                        temperature=0.0  # 审计任务应使用低温度以确保确定性
                    )

                    return completion2.choices[0].message.content

                else:
                    # 如果模型没有调用工具，直接打印它的回答
                    return response_message.content

            except openai.APIError as e:
                error_message = str(e)
                print(f"LLM调用失败 ({api_name}, 尝试 {attempt + 1}/{MAX_TOTAL_ATTEMPTS}): {error_message}")
                
                # 失败，立即切换到下一个 API
                if attempt < MAX_TOTAL_ATTEMPTS - 1:
                    self._switch_to_next_api()
                    continue
                else:
                    # 达到总尝试次数上限
                    print("所有 API 均失败，达到最大尝试次数。")
                    return None
            
            except Exception as e:
                # 捕获其他异常，如连接错误等
                print(f"LLM调用失败 ({api_name}): {e}")
                
                if attempt < MAX_TOTAL_ATTEMPTS - 1:
                    self._switch_to_next_api()
                    continue
                else:
                    print("所有 API 均失败，达到最大尝试次数。")
                    return None
                    
        return None
