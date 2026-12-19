ZWRT Firmware Bundle: ZTE ZXHN G7615V2 (中国联通 FTTR 主网关) (zte_g7615v2)
================================================================
Target Profile : zte_g7615v2
Wi-Fi Driver   : 开源主线 mac80211 / mt76 驱动 (kmod-mt7915e + kmod-mt7916-firmware + wpad-openssl + zte-wlan-caldata)
Upstream Branch: next
Upstream ZWRT  : https://github.com/fxfall/ZWRT/commit/15f21c4a1342346522f4a75b22f34eea509386d6
Linux Kernel   : 7.3.9
Tested Status  : 未实测 — 维护者本人仅持有并实测过 ZTE ZXHN F7005MV3 (zte_f7005mv3)，无此真机！
Device Note    : 维护者无此真机，未实测（MT7916 Wi-Fi 6，开源 mt76 驱动，ZX279201 2.5G 伴随桥，暂不含 FTTR mini-OLT）

Included Firmware Files:
  - zwrt-zte-zx279133-zte_g7615v2-mt76-initramfs.itb
  - zwrt-zte-zx279133-zte_g7615v2-mt76-squashfs-sysupgrade.bin

Usage Guide:
  1. *-initramfs.itb
     内存引导镜像（不写入闪存），用于首次 TTL/TFTP 引导进入临时系统备份原厂分区或救砖。
  2. *-squashfs-sysupgrade.bin
     正式持久化镜像，用于在内存版中首次 sysupgrade -n 刷入，或后续在 LuCI/SSH 日常升级。

Documentation & Safety Redlines:
  https://github.com/fxfall/ZWRT/blob/next/docs/README.md

Online Optional APK Repository (pre-configured in /etc/apk/repositories.d/zwrt-builder.list):
  https://nattsu39.github.io/ZWRT-builder/
  apk update && apk add <package-name>
  (To refresh manually: wget -qO /etc/apk/repositories.d/zwrt-builder.list https://nattsu39.github.io/ZWRT-builder/zwrt-builder.list)
