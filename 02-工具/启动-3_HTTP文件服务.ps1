# 启动-3：HTTP 文件服务（TCP 9001）—— 给内存版/原厂 telnet 下载 env_A/env_B/sysupgrade/nand_p
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$base = Split-Path -Parent $here
$py = & "$here\_find_python.ps1"
$www = Join-Path $base '05-传输\www'
New-Item -ItemType Directory -Force -Path $www | Out-Null

# 从 01-固件 归集需要下发的文件（大文件只在包里存一份）
$map = @{
  'env_A.bin'      = (Join-Path $base '01-固件\env\env_A_tftp_initramfs.bin')
  'env_B.bin'      = (Join-Path $base '01-固件\env\env_B_flash_boot.bin')
  'sysupgrade.bin' = (Join-Path $base '01-固件\zwrt-zte-zx279133-zte_g7615v2-mt76-squashfs-sysupgrade.bin')
}
foreach ($k in $map.Keys) {
  $src = $map[$k]; $dst = Join-Path $www $k
  if ((Test-Path -LiteralPath $src) -and (-not (Test-Path -LiteralPath $dst) -or ((Get-Item -LiteralPath $dst).Length -ne (Get-Item -LiteralPath $src).Length))) {
    Copy-Item -LiteralPath $src -Destination $dst -Force
  }
}
& $py "$here\filesrv.py" --port 9001 --www $www --log (Join-Path $www 'filesrv.log')