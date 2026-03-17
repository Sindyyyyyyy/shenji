#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
端到端测试脚本
测试完整的规则生成流程并验证代码质量
"""

import sys
import os
import json
import time
from datetime import datetime

# 添加父目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from test_framework.app_manager import AppManager
from test_framework.api_client import RuleEvolverClient
from test_framework.code_analyzer import CodeQualityAnalyzer


def print_section(title):
    """打印分节标题"""
    print("\n" + "="*70)
    print(f"  {title}")
    print("="*70)


def test_rule_generation(policy_file, test_name="峰谷平电价校验"):
    """
    测试规则生成流程
    
    Args:
        policy_file: 政策文件路径
        test_name: 测试名称
        
    Returns:
        测试结果字典
    """
    print_section(f"🧪 测试: {test_name}")
    
    result = {
        'test_name': test_name,
        'policy_file': policy_file,
        'timestamp': datetime.now().isoformat(),
        'success': False,
        'stages': {},
        'code_quality': None,
        'final_code': None,
        'errors': []
    }
    
    try:
        client = RuleEvolverClient()
        
        # 阶段 1: 创建会话
        print("\n📝 阶段 1/5: 创建会话")
        session_data = client.create_session()
        if not session_data or 'session_id' not in session_data:
            result['errors'].append('会话创建失败')
            return result
        
        session_id = session_data['session_id']
        print(f"✅ 会话创建成功: {session_id[:8]}...")
        result['stages']['create_session'] = 'success'
        
        # 阶段 2: 上传政策文件
        print("\n📤 阶段 2/5: 上传政策文件")
        if not os.path.exists(policy_file):
            result['errors'].append(f'政策文件不存在: {policy_file}')
            return result
        
        upload_result = client.upload_policy(policy_file, session_id)
        if not upload_result or not upload_result.get('success'):
            result['errors'].append('文件上传失败')
            return result
        
        print(f"✅ 文件上传成功")
        result['stages']['upload_policy'] = 'success'
        
        # 阶段 3: 开始分析
        print("\n🔍 阶段 3/5: 开始政策分析")
        analysis_result = client.start_analysis(session_id)
        if not analysis_result or not analysis_result.get('success'):
            result['errors'].append('分析启动失败')
            return result
        
        print(f"✅ 分析已启动")
        result['stages']['start_analysis'] = 'success'
        
        # 等待分析完成
        print("⏳ 等待 LLM 分析...")
        time.sleep(3)
        
        # 阶段 4: 发送初始请求
        print("\n💬 阶段 4/5: 发送规则生成请求")
        initial_request = """请为这个政策生成审计规则。

要求：
1. 使用预定义的列名变量（col_energy, col_price_*, col_fee_*）访问 DataFrame
2. 使用 profile.get() 方法安全访问用户档案
3. 使用预处理变量（capacity, voltage, category, total_energy 等）
4. 每个 findings.append() 必须包含全部 6 个字段：item, policy_basis, finding, conclusion, bill_value, calculated_value

请生成完整的 Python 代码。"""
        
        dialogue_result = client.send_dialogue(initial_request, session_id)
        if not dialogue_result or not dialogue_result.get('success'):
            result['errors'].append('对话发送失败')
            return result
        
        print(f"✅ LLM 响应已接收")
        result['stages']['send_dialogue'] = 'success'
        
        # 从对话响应中提取代码
        llm_response = dialogue_result.get('response', '')
        
        # 提取代码块（假设在```python...```中）
        import re
        code_match = re.search(r'```python\s*\n(.*?)\n```', llm_response, re.DOTALL)
        if not code_match:
            # 尝试无标记的代码块
            code_match = re.search(r'```\s*\n(.*?)\n```', llm_response, re.DOTALL)
        
        if not code_match:
            result['errors'].append('无法从响应中提取代码')
            print(f"⚠️  响应内容: {llm_response[:500]}...")
            return result
        
        generated_code = code_match.group(1)
        if not generated_code:
            result['errors'].append('提取的代码为空')
            return result
        
        print(f"✅ 代码已生成 ({len(generated_code)} 字符)")
        result['final_code'] = generated_code
        
        # 阶段 5: 代码质量分析
        print("\n🔬 阶段 5/5: 代码质量分析")
        analyzer = CodeQualityAnalyzer()
        quality_report = analyzer.analyze(generated_code)
        
        print(analyzer.generate_summary(quality_report))
        result['code_quality'] = quality_report
        result['stages']['code_analysis'] = 'success'
        
        # 判断测试是否通过
        result['success'] = quality_report['all_passed']
        
        if result['success']:
            print("\n🎉 测试通过！生成的代码质量合格。")
        else:
            print("\n⚠️  测试失败！生成的代码存在质量问题。")
            
            # 如果代码质量不合格，尝试提供反馈让 LLM 修正
            if not quality_report['all_passed']:
                print("\n🔄 尝试提供反馈让 LLM 修正...")
                
                # 构造反馈信息
                feedback = "代码质量检查发现以下问题，请修正：\n\n"
                
                if not quality_report['checks']['forbidden_variables']['passed']:
                    forbidden = quality_report['checks']['forbidden_variables']['found']
                    feedback += f"❌ 使用了禁止的变量: {', '.join(forbidden)}\n"
                    feedback += "   这些变量不存在于执行环境中，请使用预定义变量。\n\n"
                
                if not quality_report['checks']['hardcoded_columns']['passed']:
                    hardcoded = quality_report['checks']['hardcoded_columns']['found']
                    feedback += f"⚠️  使用了硬编码的列名: {', '.join(hardcoded)}\n"
                    feedback += "   请使用 col_* 变量访问列，例如 col_energy, col_price_sp 等。\n\n"
                
                if not quality_report['checks']['safe_dict_access']['passed']:
                    unsafe = quality_report['checks']['safe_dict_access']['unsafe_accesses']
                    feedback += f"⚠️  使用了不安全的字典访问: {', '.join(unsafe)}\n"
                    feedback += "   请使用 profile.get('key', default) 而不是 profile['key']。\n\n"
                
                if not quality_report['checks']['variable_usage']['passed']:
                    unknown = quality_report['checks']['variable_usage']['unknown_vars']
                    feedback += f"⚠️  使用了未定义的变量: {', '.join(unknown[:5])}\n"
                    feedback += "   请只使用预定义的变量，参考 CSV_SCHEMA.md。\n\n"
                
                feedback += "请根据以上反馈修正代码。"
                
                # 发送反馈
                feedback_result = client.send_dialogue(feedback, session_id)
                if feedback_result and feedback_result.get('success'):
                    print("✅ 反馈已发送")
                    time.sleep(5)
                    
                    # 获取修正后的代码
                    status = client.get_session_status(session_id)
                    if status and 'current_code' in status:
                        revised_code = status['current_code']
                        if revised_code and revised_code != generated_code:
                            print("\n🔬 分析修正后的代码...")
                            revised_report = analyzer.analyze(revised_code)
                            print(analyzer.generate_summary(revised_report))
                            
                            result['code_quality_revised'] = revised_report
                            result['final_code'] = revised_code
                            result['success'] = revised_report['all_passed']
                            
                            if revised_report['all_passed']:
                                print("\n🎉 修正后测试通过！")
        
    except Exception as e:
        result['errors'].append(f'测试异常: {str(e)}')
        print(f"\n❌ 测试异常: {e}")
        import traceback
        traceback.print_exc()
    
    return result


def save_test_report(result, output_file):
    """保存测试报告"""
    try:
        # 确保输出目录存在
        os.makedirs(os.path.dirname(output_file), exist_ok=True)
        
        # 保存 JSON 报告
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        
        print(f"\n📄 测试报告已保存: {output_file}")
        
        # 如果有生成的代码，也保存下来
        if result.get('final_code'):
            code_file = output_file.replace('.json', '_code.py')
            with open(code_file, 'w', encoding='utf-8') as f:
                f.write(result['final_code'])
            print(f"📄 生成的代码已保存: {code_file}")
        
    except Exception as e:
        print(f"⚠️  保存报告失败: {e}")


def main():
    """主测试流程"""
    print("="*70)
    print("  🚀 规则生成系统端到端测试")
    print("="*70)
    print(f"  开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*70)
    
    # 确保应用正在运行
    print("\n📡 检查应用状态...")
    manager = AppManager()
    
    if not manager.check_health():
        print("⚠️  应用未运行，请先启动 rule_evolver_engine/web_app.py")
        return 1
    
    print("✅ 应用运行正常")
    
    # 测试用例路径
    test_case_file = os.path.join(
        os.path.dirname(__file__),
        'test_cases',
        'simple_test_policy.md'
    )
    
    if not os.path.exists(test_case_file):
        print(f"❌ 测试用例文件不存在: {test_case_file}")
        return 1
    
    # 执行测试
    result = test_rule_generation(test_case_file, "峰谷平电价一致性校验")
    
    # 保存报告
    output_dir = os.path.join(os.path.dirname(__file__), 'test_results')
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    output_file = os.path.join(output_dir, f'test_report_{timestamp}.json')
    save_test_report(result, output_file)
    
    # 输出总结
    print_section("📊 测试总结")
    print(f"测试名称: {result['test_name']}")
    print(f"测试状态: {'✅ 通过' if result['success'] else '❌ 失败'}")
    print(f"完成阶段: {len([s for s in result['stages'].values() if s == 'success'])}/5")
    
    if result.get('code_quality'):
        score = result['code_quality']['score']
        print(f"代码质量: {score:.1f}/100")
        print(f"检查通过: {result['code_quality']['passed_checks']}/{result['code_quality']['total_checks']}")
    
    if result['errors']:
        print(f"\n错误信息:")
        for error in result['errors']:
            print(f"  - {error}")
    
    print("\n" + "="*70)
    print(f"  结束时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*70)
    
    return 0 if result['success'] else 1


if __name__ == '__main__':
    sys.exit(main())
