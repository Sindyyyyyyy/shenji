@echo off
chcp 65001 >nul
echo ========================================
echo 批处理文件编码修复工具
echo ========================================
echo.

REM 修复启动所有系统.bat
echo 正在修复: 启动所有系统.bat
powershell -Command "$content = Get-Content -Path '启动所有系统.bat' -Raw; Set-Content -Path '启动所有系统.bat' -Value $content -Encoding UTF8"
if errorlevel 1 (
    echo ❌ 修复失败: 启动所有系统.bat
) else (
    echo ✅ 修复成功: 启动所有系统.bat
)
echo.

REM 修复setup.bat
echo 正在修复: setup.bat
powershell -Command "$content = Get-Content -Path 'setup.bat' -Raw; Set-Content -Path 'setup.bat' -Value $content -Encoding UTF8"
if errorlevel 1 (
    echo ❌ 修复失败: setup.bat
) else (
    echo ✅ 修复成功: setup.bat
)
echo.

REM 修复convert_code\运行数据转换.bat
echo 正在修复: convert_code\运行数据转换.bat
powershell -Command "$content = Get-Content -Path 'convert_code\运行数据转换.bat' -Raw; Set-Content -Path 'convert_code\运行数据转换.bat' -Value $content -Encoding UTF8"
if errorlevel 1 (
    echo ❌ 修复失败: convert_code\运行数据转换.bat
) else (
    echo ✅ 修复成功: convert_code\运行数据转换.bat
)
echo.

echo ========================================
echo 修复完成！
echo 所有批处理文件已转换为UTF-8 with BOM编码

echo 现在这些文件应该能在Windows系统上正常运行了。
echo ========================================
echo.
pause
