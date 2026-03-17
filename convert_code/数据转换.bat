@echo off
chcp 65001 >nul

REM 数据转换脚本
echo ====================================================
echo LLM多智能体电费审计系统 - 数据转换脚本
echo ====================================================

REM 检查脚本文件是否存在
if not exist "convert_input_to_format.py" (
    echo [错误] 未找到转换脚本文件！
    echo 请确保此脚本位于 convert_code 文件夹中
    echo ====================================================
    echo 按任意键退出...
    pause >nul
    exit /b 1
)

REM 检查input.csv是否存在
if not exist "input.csv" (
    echo [提示] 未找到 input.csv 文件
    echo ====================================================
    echo 请按照以下步骤操作：
    echo 1. 将您需要转换的数据文件放入 convert_code 文件夹
    echo 2. 将文件重命名为 input.csv
    echo 3. 确保文件格式与 generated_electricity_data.csv 一致
    echo ====================================================
    echo 按任意键退出并准备文件...
    pause >nul
    exit /b 1
)

REM 显示开始转换信息
echo 发现 input.csv 文件，开始转换...
echo ====================================================
echo 转换过程中请勿关闭窗口...

REM 运行转换脚本
echo 正在执行转换...
python convert_input_to_format.py

REM 检查转换是否成功
if %errorlevel% equ 0 (
    REM 转换成功
    cls
    echo ====================================================
    echo 数据转换成功完成！
    echo ====================================================
    echo 转换结果已保存至：
    echo    convert_code\input 目录
    echo ====================================================
    echo 输出文件结构：
    echo    input/
    echo    └── [用户名称]/
    echo        └── [年月]/
    echo            ├── [年月].csv       # 电费明细文件
    echo            └── 用户档案.csv      # 用户档案文件
    echo ====================================================
    echo 使用指南：
    echo 
    echo 1. 在电费审计系统中使用：
    echo    - 复制转换后的格式文件
    echo    - 选择您想要审计的客户文件夹
    echo    - 将转换后的文件复制进入该客户文件夹的 input_data 目录中
    echo 
    echo 2. 在异常检测系统中使用：
    echo    - 确保客户数量至少大于1000，否则检测效果不佳
    echo    - 打开异常检测系统网页
    echo    - 在"自定义路径"一栏输入：convert_code/input
    echo    - 点击检测按钮开始分析
    echo ====================================================
    echo 按任意键退出...
    pause >nul
) else (
    REM 转换失败
    echo ====================================================
    echo 数据转换失败！
    echo ====================================================
    echo 请检查以下事项：
    echo 1. input.csv 文件格式是否正确
    echo 2. 文件编码是否为 UTF-8
    echo 3. 数值字段是否为数字格式，避免包含非数字字符
    echo ====================================================
    echo 按任意键退出...
    pause >nul
    exit /b 1
)
