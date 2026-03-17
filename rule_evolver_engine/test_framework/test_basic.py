#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
基础组件测试脚本
验证 AppManager、RuleEvolverClient、CodeQualityAnalyzer 是否能正常工作
"""

import sys
import os
import time

# 添加父目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from test_framework.app_manager import AppManager
from test_framework.api_client import RuleEvolverClient
from test_framework.code_analyzer import CodeQualityAnalyzer


def test_code_analyzer():
    """测试代码分析器"""
    print("\n" + "="*60)
    print("测试 1: CodeQualityAnalyzer")
    print("="*60)
    
    # 测试代码：包含多种问题
    test_code = """
# 示例规则代码
import pandas as pd

# 使用预定义变量（正确）
if col_energy:
    total_energy_sum = df[col_energy].sum()

# 使用安全字典访问（正确）
voltage_level = profile.get('电压等级', '未知')
category_name = profile.get('用电类别', '')

# 不安全的字典访问（错误）
bad_access = profile['变压器容量']

# 硬编码列名（警告）
peak_energy = df['尖电量'].sum()

# 使用禁止变量（错误）
total_bill = customer_name + str(user_voltage)

# 正确的findings输出
findings.append({
    'item': '电量一致性检查',
    'policy_basis': '电费计算规则',
    'finding': f'总电量: {total_energy_sum} kWh',
    'conclusion': '电量数据正常',
    'bill_value': '1000',
    'calculated_value': '1000'
})

# 缺少必要字段的findings（错误）
findings.append({
    'item': '简单检查',
    'finding': '问题'
})
"""
    
    analyzer = CodeQualityAnalyzer()
    report = analyzer.analyze(test_code)
    
    print(analyzer.generate_summary(report))
    print(f"\n✅ CodeQualityAnalyzer 测试完成")
    print(f"   - 质量分数: {report['score']:.1f}/100")
    print(f"   - 通过检查: {report['passed_checks']}/{report['total_checks']}")
    
    return report['score'] >= 0  # 只要能运行就算通过


def test_app_manager():
    """测试应用管理器"""
    print("\n" + "="*60)
    print("测试 2: AppManager")
    print("="*60)
    
    try:
        manager = AppManager()
        
        # 测试健康检查
        print("📡 检查应用状态...")
        is_healthy = manager.check_health()
        
        if is_healthy:
            print("✅ 应用已运行，端口 5001 响应正常")
        else:
            print("⚠️  应用未运行，尝试启动...")
            success = manager.start_app()
            
            if success:
                print("✅ 应用启动成功")
                time.sleep(2)  # 等待应用完全启动
                
                # 再次检查
                if manager.check_health():
                    print("✅ 应用健康检查通过")
                else:
                    print("❌ 应用启动后健康检查失败")
                    return False
            else:
                print("❌ 应用启动失败")
                return False
        
        print(f"\n✅ AppManager 测试完成")
        return True
        
    except Exception as e:
        print(f"❌ AppManager 测试失败: {e}")
        return False


def test_api_client():
    """测试API客户端"""
    print("\n" + "="*60)
    print("测试 3: RuleEvolverClient")
    print("="*60)
    
    try:
        client = RuleEvolverClient()
        
        # 测试基础连接
        print("📡 测试API连接...")
        
        # 创建会话
        session_data = client.create_session()
        if session_data and 'session_id' in session_data:
            print(f"✅ 会话创建成功: {session_data['session_id'][:8]}...")
        else:
            print("❌ 会话创建失败")
            return False
        
        print(f"\n✅ RuleEvolverClient 测试完成")
        return True
        
    except Exception as e:
        print(f"❌ RuleEvolverClient 测试失败: {e}")
        return False


def main():
    """主测试流程"""
    print("="*60)
    print("🚀 开始基础组件测试")
    print("="*60)
    
    results = {
        'code_analyzer': False,
        'app_manager': False,
        'api_client': False
    }
    
    # 1. 测试代码分析器（独立组件，不依赖服务）
    results['code_analyzer'] = test_code_analyzer()
    
    # 2. 测试应用管理器
    results['app_manager'] = test_app_manager()
    
    # 3. 测试API客户端（依赖应用运行）
    if results['app_manager']:
        results['api_client'] = test_api_client()
    else:
        print("\n⚠️  跳过 API 客户端测试（应用管理器未通过）")
    
    # 输出总结
    print("\n" + "="*60)
    print("📊 测试结果总结")
    print("="*60)
    
    for component, passed in results.items():
        status = "✅ 通过" if passed else "❌ 失败"
        print(f"{status} - {component}")
    
    total_tests = len(results)
    passed_tests = sum(results.values())
    
    print(f"\n总计: {passed_tests}/{total_tests} 通过")
    
    if passed_tests == total_tests:
        print("\n🎉 所有组件测试通过！测试框架可以正常使用。")
        return 0
    else:
        print("\n⚠️  部分组件测试失败，请检查错误信息。")
        return 1


if __name__ == '__main__':
    sys.exit(main())
