import os

# 检查处理结果
def check_result():
    print("检查处理结果...")
    
    # 获取当前目录下的用户文件夹
    user_folders = []
    for item in os.listdir('.'):
        if os.path.isdir(item) and item.startswith('客户'):
            user_folders.append(item)
    
    print(f"共创建了 {len(user_folders)} 个用户文件夹：")
    for folder in user_folders:
        print(f"- {folder}")
        
        # 检查用户文件夹下的月份文件夹
        month_folders = []
        for item in os.listdir(folder):
            if os.path.isdir(os.path.join(folder, item)):
                month_folders.append(item)
        
        print(f"  包含 {len(month_folders)} 个月份文件夹：")
        for month_folder in month_folders:
            print(f"  - {month_folder}")
            
            # 检查月份文件夹下的文件
            csv_file = os.path.join(folder, month_folder, '电费电量明细.csv')
            if os.path.exists(csv_file):
                # 计算文件中的行数
                with open(csv_file, 'r', encoding='utf-8') as f:
                    lines = len(f.readlines())
                print(f"    ✓ 包含电费电量明细.csv 文件，共 {lines-1} 条数据（不含表头）")
            else:
                print(f"    ✗ 缺少电费电量明细.csv 文件")
    
    print("检查完成！")

if __name__ == "__main__":
    check_result()
