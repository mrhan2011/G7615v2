原厂分区备份目录
================
dd 出来的 mtd*.bin 全部放这里，命名建议：
  mtd0_bootloader.bin
  mtd1_bootargs.bin
  ...
  factory.bin        ← 最重要，光模块校准参数都在里面，丢了 PON 上不了线

每个文件拉回来后立刻算 md5，并与光猫上 md5sum 的结果对账：
  Windows:  Get-FileHash .\mtd0_bootloader.bin -Algorithm MD5
  光猫上:   md5sum /dev/mtd0

备份完成前不要进行任何写操作。
