import os
import pandas as pd

# 测试函数
def test_conversion():
    """
    测试转换后的数据是否符合系统要求
    """
    # 检查转换后的数据目录
    converted_dir = 'input_data/800130052810320/202506'
    
    if not os.path.exists(converted_dir):
        print("错误: 转换后的数据目录不存在")
        return False
    
    # 检查必要的文件是否存在
    bill_file = os.path.join(converted_dir, '202506.csv')
    profile_file = os.path.join(converted_dir, '用户档案.csv')
    
    if not os.path.exists(bill_file):
        print("错误: 电费明细文件不存在")
        return False
    
    if not os.path.exists(profile_file):
        print("错误: 用户档案文件不存在")
        return False
    
    print("✓ 转换后的数据文件存在")
    
    # 检查文件格式
    try:
        # 读取电费明细
        bill_df = pd.read_csv(bill_file, encoding='utf-8-sig')
        print(f"✓ 成功读取电费明细文件，共 {len(bill_df)} 行")
        
        # 检查必要的列
        required_bill_cols = ['用户', '电费年月', '计量点序号', '时段类型', '电量']
        for col in required_bill_cols:
            if col in bill_df.columns:
                print(f"✓ 电费明细包含列: {col}")
            else:
                print(f"✗ 电费明细缺少列: {col}")
                return False
        
        # 读取用户档案
        profile_df = pd.read_csv(profile_file, encoding='utf-8-sig')
        print(f"✓ 成功读取用户档案文件，共 {len(profile_df)} 行")
        
        # 检查必要的列
        required_profile_cols = ['用户', '电费年月', '计量点序号', '计费电量', '总电费']
        for col in required_profile_cols:
            if col in profile_df.columns:
                print(f"✓ 用户档案包含列: {col}")
            else:
                print(f"✗ 用户档案缺少列: {col}")
                return False
        
        print("\n🎉 所有测试通过！转换后的数据符合系统要求")
        return True
        
    except Exception as e:
        print(f"错误: 读取文件时发生异常 - {e}")
        return False

if __name__ == "__main__":
    test_conversion()
