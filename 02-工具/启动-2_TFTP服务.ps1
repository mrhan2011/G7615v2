# 启动-2：TFTP 服务（UDP 69）—— 对 U-Boot 永远提供 zwrt.itb = 修改版 initramfs
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$base = Split-Path -Parent $here
$py = & "$here\_find_python.ps1"
$tftpDir = Join-Path $base '05-传输\tftp'
$state = Join-Path $tftpDir 'tftp_state.txt'
$initramfs = Join-Path $base '01-固件\zwrt-zte-zx279133-zte_g7615v2-mt76-initramfs-mod.itb'
if (-not (Test-Path -LiteralPath $state)) { Set-Content -LiteralPath $state -Value 'initramfs' }
& $py "$here\tftp_srv.py" --root $tftpDir --port 69 --log (Join-Path $tftpDir 'tftp.log') --state $state --initramfs-file $initramfs --no-autoswitch