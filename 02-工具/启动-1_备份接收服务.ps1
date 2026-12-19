# 启动-1：备份接收服务（TCP 9000）
# 光猫侧：cat /dev/mtdX | curl -s --max-time 200 -T - http://192.168.1.169:9000/mtdX_name.bin
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$base = Split-Path -Parent $here
$py = & "$here\_find_python.ps1"
& $py "$here\backup_server.py" "$base\03-备份" 9000