#!/usr/bin/env pwsh
# -*- coding: utf-8 -*-
"""
批处理文件编码修复工具
将UTF-8编码的批处理文件转换为带有BOM标记的UTF-8编码
以确保Windows命令行能正确处理中文字符
"""

# 需要修复的批处理文件列表
$batchFiles = @(
    "启动所有系统.bat",
    "setup.bat",
    "convert_code\运行数据转换.bat"
)

Write-Host "====================================="
Write-Host "批处理文件编码修复工具"
Write-Host "====================================="
Write-Host "找到 $($batchFiles.Length) 个批处理文件需要修复"
Write-Host ""

$successCount = 0
$totalCount = $batchFiles.Length

foreach ($file in $batchFiles) {
    # 检查文件是否存在
    if (Test-Path -Path $file -PathType Leaf) {
        try {
            Write-Host "正在处理: $file"
            
            # 读取文件内容（自动检测编码）
            $content = Get-Content -Path $file -Raw
            
            # 转换为带有BOM标记的UTF-8编码并写回
            Set-Content -Path $file -Value $content -Encoding UTF8
            
            Write-Host "✅ 修复成功: $file"
            $successCount++
        }
        catch {
            Write-Host "❌ 修复失败: $file"
            Write-Host "错误信息: $($_.Exception.Message)"
        }
    }
    else {
        Write-Host "❌ 文件不存在: $file"
    }
    Write-Host ""
}

Write-Host "====================================="
Write-Host "修复完成！"
Write-Host "成功: $successCount/$totalCount"
Write-Host "====================================="

# 显示修复后的文件编码信息
Write-Host "修复后的文件编码信息:"
foreach ($file in $batchFiles) {
    if (Test-Path -Path $file -PathType Leaf) {
        $encoding = Get-Content -Path $file -Encoding Byte -TotalCount 3
        $encodingHex = $encoding | ForEach-Object { $_.ToString('X2') }
        $encodingInfo = "未知"
        
        # 检查BOM标记
        if ($encodingHex[0] -eq "EF" -and $encodingHex[1] -eq "BB" -and $encodingHex[2] -eq "BF") {
            $encodingInfo = "UTF-8 with BOM"
        }
        
        Write-Host "${file}: ${encodingInfo}"
    }
}

Write-Host "====================================="
Write-Host "提示: 修复后的批处理文件现在应该能在Windows系统上正常运行了。"
