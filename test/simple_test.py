import os

# 测试基本的文件操作
print("开始测试文件操作...")

# 创建测试文件夹
test_dir = "test_folder"
if not os.path.exists(test_dir):
    os.makedirs(test_dir)
    print(f"创建文件夹：{test_dir}")
else:
    print(f"文件夹已存在：{test_dir}")

# 创建测试文件
test_file = os.path.join(test_dir, "test.txt")
with open(test_file, "w") as f:
    f.write("测试文件内容")
print(f"创建文件：{test_file}")

# 验证文件是否存在
if os.path.exists(test_file):
    print("文件创建成功！")
    with open(test_file, "r") as f:
        content = f.read()
    print(f"文件内容：{content}")
else:
    print("文件创建失败！")

print("测试完成！")
