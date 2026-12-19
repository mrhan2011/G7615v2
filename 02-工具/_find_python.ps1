# 查找可用的 Python 3，把路径作为唯一输出返回（供其他脚本 dot-source/调用）
$candidates = @()
$cmd = Get-Command python -ErrorAction SilentlyContinue
if ($cmd) { $candidates += $cmd.Source }
$cmd = Get-Command python3 -ErrorAction SilentlyContinue
if ($cmd) { $candidates += $cmd.Source }
$candidates += (Join-Path $env:LOCALAPPDATA 'Doubao\User Data\sandbox_runtime\bases\443d029cf52a32ab98529bf54f395ce1\python\python.exe')
$candidates += 'C:\Python312\python.exe'
$candidates += 'C:\Python311\python.exe'

foreach ($c in ($candidates | Select-Object -Unique)) {
  if ($c -and (Test-Path -LiteralPath $c)) {
    $v = & $c -c "import sys; print(sys.version_info[0])" 2>$null
    if ($LASTEXITCODE -eq 0 -and "$v".Trim() -eq '3') { return $c }
  }
}
throw '未找到 Python 3。请安装 Python 3 并勾选 "Add python.exe to PATH"，或修改 _find_python.ps1 加入你的 python.exe 路径。'