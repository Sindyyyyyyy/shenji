$releaseDir = '../temp_release_20260116'
$zipFile = '../Audit_System_v2.0_20260116.zip'

if (Test-Path $releaseDir) { 
    Remove-Item $releaseDir -Recurse -Force 
}

New-Item -ItemType Directory -Path $releaseDir -Force

# Copy files
Copy-Item *.py $releaseDir -Force
Copy-Item config.ini $releaseDir -Force
Copy-Item requirement.txt $releaseDir -Force
Copy-Item .gitignore $releaseDir -Force
Copy-Item setup.bat $releaseDir -Force
Copy-Item README.md $releaseDir -Force
Copy-Item agents.md $releaseDir -Force
Copy-Item "部署指南.md" $releaseDir -Force -ErrorAction SilentlyContinue
Copy-Item "閮ㄧ讲鎸囧崡.md" $releaseDir -Force -ErrorAction SilentlyContinue

# Copy directories
Copy-Item knowledge_base $releaseDir -Recurse -Force
Copy-Item templates $releaseDir -Recurse -Force
Copy-Item Docs $releaseDir -Recurse -Force

# Create empty directories
New-Item -ItemType Directory -Path "$releaseDir/input_data" -Force
New-Item -ItemType Directory -Path "$releaseDir/output_reports" -Force

# Zip
if (Test-Path $zipFile) { 
    Remove-Item $zipFile -Force 
}
Compress-Archive -Path "$releaseDir/*" -DestinationPath $zipFile

# Cleanup
Remove-Item $releaseDir -Recurse -Force

Write-Host "打包完成！压缩包位置: $zipFile"
