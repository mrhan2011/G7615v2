# 0-自检：检查 Python 与工具包内全部文件的 SHA256 是否与 校验和_SHA256SUMS.txt 一致
# 用法： powershell -ExecutionPolicy Bypass -File .\0-自检.ps1
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$base = Split-Path -Parent $here
$sumFile = Join-Path $base '校验和_SHA256SUMS.txt'

Write-Host "== [1/2] Python =="
try { $py = & "$here\_find_python.ps1"; Write-Host "OK  python: $py"; & $py --version } catch { Write-Host "FAIL $_"; }

Write-Host "`n== [2/2] 文件 SHA256 =="
if (-not (Test-Path -LiteralPath $sumFile)) { Write-Host "缺少 $sumFile"; exit 1 }
$ok = 0; $bad = 0; $miss = 0
foreach ($line in (Get-Content -LiteralPath $sumFile -Encoding UTF8)) {
  $t = $line.Trim()
  if (-not $t -or $t.StartsWith('#')) { continue }
  $parts = $t -split '\s+', 2
  if ($parts.Count -lt 2) { continue }
  $want = $parts[0].ToLower(); $rel = $parts[1].Trim()
  $full = Join-Path $base $rel
  if (-not (Test-Path -LiteralPath $full)) { Write-Host "MISSING  $rel"; $miss++; continue }
  $got = (Get-FileHash -LiteralPath $full -Algorithm SHA256).Hash.ToLower()
  if ($got -eq $want) { $ok++ } else { Write-Host "MISMATCH $rel"; $bad++ }
}
Write-Host "`n结果: OK=$ok  MISMATCH=$bad  MISSING=$miss"
if ($bad -eq 0 -and $miss -eq 0) { Write-Host "自检通过 ✓" } else { Write-Host "自检发现问题，请重新解压工具包！"; exit 2 }