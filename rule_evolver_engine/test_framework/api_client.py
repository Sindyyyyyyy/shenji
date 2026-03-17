#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
规则演进引擎 API 客户端
封装所有 HTTP API 调用
"""

import requests
import json
from pathlib import Path
from typing import Dict, Optional, Any


class RuleEvolverClient:
    """规则演进引擎 API 客户端"""
    
    def __init__(self, base_url: str = 'http://localhost:5001'):
        """
        初始化客户端
        
        Args:
            base_url: API 基础URL
        """
        self.base_url = base_url.rstrip('/')
        self.session = requests.Session()
        self.current_session_id: Optional[str] = None
    
    def create_session(self) -> Dict[str, Any]:
        """
        创建新的规则开发会话
        
        Returns:
            响应数据字典
        """
        url = f'{self.base_url}/api/session/create'
        response = self.session.post(url)
        response.raise_for_status()
        
        data = response.json()
        if data.get('success'):
            self.current_session_id = data.get('session_id')
            print(f"[API] ✅ 创建会话成功: {self.current_session_id}")
        else:
            print(f"[API] ❌ 创建会话失败: {data.get('error')}")
        
        return data
    
    def upload_policy(self, file_path: str, session_id: Optional[str] = None) -> Dict[str, Any]:
        """
        上传政策文件
        
        Args:
            file_path: 政策文件路径
            session_id: 会话ID，如果为None则使用当前会话
            
        Returns:
            响应数据字典
        """
        if session_id is None:
            session_id = self.current_session_id
        
        if session_id is None:
            raise ValueError("未指定会话ID且当前没有活动会话")
        
        url = f'{self.base_url}/api/policy/upload'
        
        file_path = Path(file_path)
        if not file_path.exists():
            raise FileNotFoundError(f"政策文件不存在: {file_path}")
        
        # 需要手动设置 session cookie
        cookies = {'session': session_id}
        
        with open(file_path, 'rb') as f:
            files = {'file': (file_path.name, f, 'text/markdown')}
            response = self.session.post(url, files=files, cookies=cookies)
        
        response.raise_for_status()
        data = response.json()
        
        if data.get('success'):
            print(f"[API] ✅ 上传政策文件成功: {file_path.name}")
        else:
            print(f"[API] ❌ 上传失败: {data.get('error')}")
        
        return data
    
    def start_analysis(self, session_id: Optional[str] = None) -> Dict[str, Any]:
        """
        开始分析政策
        
        Args:
            session_id: 会话ID，如果为None则使用当前会话
            
        Returns:
            响应数据字典，包含分析结果
        """
        if session_id is None:
            session_id = self.current_session_id
        
        if session_id is None:
            raise ValueError("未指定会话ID且当前没有活动会话")
        
        url = f'{self.base_url}/api/analysis/start'
        cookies = {'session': session_id}
        
        print(f"[API] 🔍 正在分析政策...")
        response = self.session.post(url, cookies=cookies)
        response.raise_for_status()
        
        data = response.json()
        
        if data.get('success'):
            print(f"[API] ✅ 分析完成")
            analysis = data.get('analysis', '')
            if len(analysis) > 200:
                print(f"[API] 分析结果（前200字）: {analysis[:200]}...")
            else:
                print(f"[API] 分析结果: {analysis}")
        else:
            print(f"[API] ❌ 分析失败: {data.get('error')}")
        
        return data
    
    def send_dialogue(self, message: str, session_id: Optional[str] = None) -> Dict[str, Any]:
        """
        发送对话消息（用于反馈和修改建议）
        
        Args:
            message: 对话消息
            session_id: 会话ID，如果为None则使用当前会话
            
        Returns:
            响应数据字典
        """
        if session_id is None:
            session_id = self.current_session_id
        
        if session_id is None:
            raise ValueError("未指定会话ID且当前没有活动会话")
        
        url = f'{self.base_url}/api/dialogue/send'
        cookies = {'session': session_id}
        
        print(f"[API] 💬 发送对话: {message[:50]}...")
        response = self.session.post(url, json={'message': message}, cookies=cookies)
        response.raise_for_status()
        
        data = response.json()
        
        if data.get('success'):
            reply = data.get('response', '')
            if len(reply) > 200:
                print(f"[API] ✅ 回复（前200字）: {reply[:200]}...")
            else:
                print(f"[API] ✅ 回复: {reply}")
        else:
            print(f"[API] ❌ 对话失败: {data.get('error')}")
        
        return data
    
    def approve_proposal(self, proposal: str = None, session_id: Optional[str] = None) -> Dict[str, Any]:
        """
        批准规则建议并生成代码
        
        Args:
            proposal: 最终的规则建议文本，如果为None则使用LLM分析的建议
            session_id: 会话ID，如果为None则使用当前会话
            
        Returns:
            响应数据字典，包含生成的规则代码
        """
        if session_id is None:
            session_id = self.current_session_id
        
        if session_id is None:
            raise ValueError("未指定会话ID且当前没有活动会话")
        
        url = f'{self.base_url}/api/dialogue/approve'
        cookies = {'session': session_id}
        
        # 如果没有提供proposal，使用空字符串（API会使用分析阶段的建议）
        if proposal is None:
            proposal = ""
        
        print(f"[API] ✅ 批准规则建议，开始生成代码...")
        response = self.session.post(url, json={'proposal': proposal}, cookies=cookies)
        response.raise_for_status()
        
        data = response.json()
        
        if data.get('success'):
            rule = data.get('rule', {})
            attempts = data.get('attempts', 1)
            print(f"[API] ✅ 代码生成成功（尝试次数: {attempts}）")
            print(f"[API] 规则名称: {rule.get('name')}")
            print(f"[API] 优先级: {rule.get('priority')}")
            
            test_result = data.get('test_result', {})
            if test_result.get('success'):
                print(f"[API] ✅ 沙箱测试通过")
            else:
                print(f"[API] ⚠️  沙箱测试失败: {test_result.get('error')}")
        else:
            print(f"[API] ❌ 代码生成失败: {data.get('error')}")
            print(f"[API] 最后的错误: {data.get('last_error')}")
        
        return data
    
    def update_code(self, code: str, session_id: Optional[str] = None) -> Dict[str, Any]:
        """
        更新规则代码（用于手动修改后重新测试）
        
        Args:
            code: 修改后的代码
            session_id: 会话ID，如果为None则使用当前会话
            
        Returns:
            响应数据字典
        """
        if session_id is None:
            session_id = self.current_session_id
        
        if session_id is None:
            raise ValueError("未指定会话ID且当前没有活动会话")
        
        url = f'{self.base_url}/api/code/update'
        cookies = {'session': session_id}
        
        print(f"[API] 🔄 更新代码并重新测试...")
        response = self.session.post(url, json={'code': code}, cookies=cookies)
        response.raise_for_status()
        
        data = response.json()
        
        if data.get('success'):
            test_result = data.get('test_result', {})
            if test_result.get('success'):
                print(f"[API] ✅ 代码更新成功，测试通过")
            else:
                print(f"[API] ⚠️  代码更新成功，但测试失败: {test_result.get('error')}")
        else:
            print(f"[API] ❌ 更新失败: {data.get('error')}")
        
        return data
    
    def get_session_status(self, session_id: Optional[str] = None) -> Dict[str, Any]:
        """
        获取会话状态
        
        Args:
            session_id: 会话ID，如果为None则使用当前会话
            
        Returns:
            会话状态字典
        """
        if session_id is None:
            session_id = self.current_session_id
        
        if session_id is None:
            raise ValueError("未指定会话ID且当前没有活动会话")
        
        url = f'{self.base_url}/api/session/status'
        cookies = {'session': session_id}
        
        response = self.session.get(url, cookies=cookies)
        response.raise_for_status()
        
        return response.json()
    
    def download_code(self, session_id: Optional[str] = None) -> bytes:
        """
        下载最终规则文件
        
        Args:
            session_id: 会话ID，如果为None则使用当前会话
            
        Returns:
            规则文件的二进制内容
        """
        if session_id is None:
            session_id = self.current_session_id
        
        if session_id is None:
            raise ValueError("未指定会话ID且当前没有活动会话")
        
        url = f'{self.base_url}/api/code/download'
        cookies = {'session': session_id}
        
        print(f"[API] 📥 下载规则文件...")
        response = self.session.get(url, cookies=cookies)
        response.raise_for_status()
        
        print(f"[API] ✅ 下载成功")
        return response.content
    
    def run_full_workflow(self, policy_file: str, mode: str = 'direct') -> Dict[str, Any]:
        """
        运行完整的规则生成工作流
        
        Args:
            policy_file: 政策文件路径
            mode: 'direct' 直接生成，或 'dialogue' 先反馈再生成
            
        Returns:
            包含所有步骤结果的字典
        """
        results = {
            'policy_file': policy_file,
            'mode': mode,
            'steps': {}
        }
        
        try:
            # 1. 创建会话
            results['steps']['create_session'] = self.create_session()
            
            # 2. 上传政策
            results['steps']['upload_policy'] = self.upload_policy(policy_file)
            
            # 3. 分析政策
            results['steps']['analysis'] = self.start_analysis()
            
            # 4. 根据模式执行
            if mode == 'dialogue':
                # 发送反馈建议
                feedback = "请确保使用预匹配的列名变量（如col_energy），不要硬编码列名。"
                results['steps']['dialogue'] = self.send_dialogue(feedback)
            
            # 5. 批准并生成代码
            results['steps']['generate'] = self.approve_proposal()
            
            # 检查是否成功
            if results['steps']['generate'].get('success'):
                results['success'] = True
                results['generated_rule'] = results['steps']['generate'].get('rule')
            else:
                results['success'] = False
                results['error'] = results['steps']['generate'].get('error')
        
        except Exception as e:
            results['success'] = False
            results['error'] = str(e)
            print(f"[API] ❌ 工作流执行出错: {e}")
        
        return results


if __name__ == '__main__':
    # 简单测试
    print("=== API 客户端测试 ===\n")
    
    client = RuleEvolverClient()
    
    print("1. 测试创建会话...")
    result = client.create_session()
    print(f"   结果: {result}\n")
    
    if result.get('success'):
        print("测试成功！客户端可以正常与API通信。")
    else:
        print("测试失败！请确保Flask应用正在运行。")
    
    print("\n=== 测试完成 ===")
