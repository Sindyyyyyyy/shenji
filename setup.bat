@echo off
chcp 65001 >nul

REM 电费审计系统 - 环境配置脚本
echo ========================================
echo 电费审计系统 - 环境配置脚本
echo ========================================
echo.

REM 检查 Python 是否已安装
echo [1/4] 检测 Python 环境
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未检测到 Python，正在自动安装 Python 3.12...
    echo ========================================
    echo 正在下载 Python 3.12 安装包...
    
    REM 使用 PowerShell 下载 Python 安装包（隐藏路径）
    powershell -Command "$ProgressPreference = 'SilentlyContinue'; Invoke-WebRequest -Uri 'https://www.python.org/ftp/python/3.12.0/python-3.12.0-amd64.exe' -OutFile 'python-installer.exe' > $null 2>&1"
    
    if errorlevel 1 (
        echo [错误] Python 安装包下载失败
        echo 请手动下载并安装 Python 3.8 或更高版本
        echo 下载地址: https://www.python.org/downloads/
        pause
        exit /b 1
    )
    
    echo [信息] Python 安装包下载成功，正在安装...
    echo 安装过程中请勿关闭窗口...
    
    REM 静默安装 Python
    python-installer.exe /quiet InstallAllUsers=1 PrependPath=1 Include_test=0
    
    if errorlevel 1 (
        echo [错误] Python 安装失败
        echo 请手动下载并安装 Python 3.8 或更高版本
        echo 下载地址: https://www.python.org/downloads/
        pause
        exit /b 1
    )
    
    echo [成功] Python 安装成功！
    echo 正在刷新环境变量...
    
    REM 删除安装包
    del python-installer.exe >nul 2>&1
    
    REM 重新检测 Python
    echo 正在验证 Python 安装...
    python --version >nul 2>&1
    if errorlevel 1 (
        echo [错误] Python 安装后仍无法检测到，请重启电脑后重试
        pause
        exit /b 1
    )
)
python --version
echo.

REM 创建虚拟环境
echo [2/4] 创建虚拟环境 (.venv)...
if exist .venv (
    echo 虚拟环境已存在，跳过创建
) else (
    python -m venv .venv
    if errorlevel 1 (
        echo [错误] 虚拟环境创建失败
        pause
        exit /b 1
    )
    echo 虚拟环境创建成功
)
echo.

REM 激活虚拟环境
echo [3/4] 激活虚拟环境...
call .venv\Scripts\activate.bat
if errorlevel 1 (
    echo [错误] 虚拟环境激活失败
    pause
    exit /b 1
)
echo 虚拟环境已激活
echo.

REM 安装依赖
echo [4/4] 安装所有依赖包...

REM 设置PYTHONUTF8环境变量，确保pip使用UTF-8编码
set PYTHONUTF8=1

pip install --upgrade pip
pip install -r requirement.txt
if errorlevel 1 (
    echo [错误] 依赖安装失败
    pause
    exit /b 1
)
echo.

REM 自动安装 Playwright 浏览器内核
echo [5/4] 自动安装 Playwright 浏览器内核...
python -m playwright install chromium
if errorlevel 1 (
    echo [警告] Playwright 浏览器内核安装失败，但系统仍可运行（PDF 导出功能可能受限）
) else (
    echo Playwright 浏览器内核安装成功
)
echo.

echo ========================================
echo 环境配置完成！
echo ========================================
echo.
echo 下一步操作：
echo.
echo 1. 配置运行模式：
echo    - 编辑 config.ini 文件，设置 audit_mode = RULE（推荐，无需 API）
echo    - 或设置 audit_mode = LLM（需要 API 密钥）
echo.
echo 2. 数据准备：
echo    - 将客户数据放入 input_data 目录
echo.
echo 3. 启动系统：
echo    - 主审计系统: python app.py （端口 5000）
echo    - 异常检测Web应用: python anomaly_detection_web/app.py （端口 5002）
echo    - 规则演进引擎: python rule_evolver_engine/web_app.py （端口 5001）
echo.
echo 4. 访问地址：
echo    - 主审计系统: http://127.0.0.1:5000
echo    - 异常检测Web应用: http://localhost:5002
echo    - 规则演进引擎: http://localhost:5001
echo.
pause
