# ZXHN G7615V2-XE 免 TTL 刷 ZWRT（OpenWrt）教程与工具包

面向 **ZTE ZXHN G7615V2-XE 电信版**（HW V2.0 / 原厂 V3.0.0P1T1 / ZX279133 + MT7916AN）的**免拆机、免 TTL 串口**刷机方案。
在没有 3.3V USB‑TTL 串口工具的条件下，通过「原厂 telnet 写 U‑Boot env_A → U‑Boot TFTP 引导 ZWRT 内存版 → 内存版写 env_B + `sysupgrade`」三段式，成功刷入 **ZWRT 25.12‑SNAPSHOT r0‑15f21c4（Linux 7.3.9, aarch64）** 并从 flash 独立启动。

> ⚠️ **仅供自有设备折腾使用。** 刷机有风险，按教程操作风险自担；本仓库记录的是单台 2024/01 批次电信版 G7615V2‑XE 的实测结果，不保证其他批次/版本完全一致。**完整步骤请看 [`教程_G7615V2免TTL刷机.md`](教程_G7615V2免TTL刷机.md)。**

## 成果预览

| 真机铭牌（已脱敏） | 刷后 ZWRT 概览 |
|---|---|
| <img src="images/nameplate-redacted.jpg" width="300" alt="真机铭牌（已脱敏）"> | <img src="images/02-overview.png" width="520" alt="ZWRT 状态概览"> |

| 双频无线（MT7916AN） | 刷后系统设置 |
|---|---|
| <img src="images/03-wireless.png" width="420" alt="ZWRT 无线页面"> | <img src="images/05-system.png" width="420" alt="ZWRT 系统设置"> |

更多实机截图与验收清单见 [`刷机成果展示.md`](刷机成果展示.md) / [`刷机成果展示.html`](刷机成果展示.html)。

## 仓库内容

| 文件 / 目录 | 内容 |
|---|---|
| [`教程_G7615V2免TTL刷机.md`](教程_G7615V2免TTL刷机.md) | **主教程**：原理、红线、每一步命令、验收、回退、FAQ、真机照片、成果展示、**引用与致谢** |
| [`教程_G7615V2免TTL刷机_内嵌图片版.md`](教程_G7615V2免TTL刷机_内嵌图片版.md) | 单文件内嵌 base64 图片版教程（约 1.4 MB，方便手机或离线查看） |
| [`刷机成果展示.html`](刷机成果展示.html) | 单文件离线成果展示页（图片内置，浏览器直接打开） |
| [`刷机成果展示.md`](刷机成果展示.md) | 成果展示的 Markdown 版 + 验收清单 |
| [`刷机完成报告.md`](刷机完成报告.md) | 本次真机实测过程、启动链路、分区表与校验记录 |
| [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) | 第三方资源、作者、来源与许可汇总 |
| `images/` | 教程插图：`nameplate-redacted.jpg`（铭牌已脱敏）、`01~07-*.png` 实机截图（公开版已打码） |
| `01-固件/` | ZWRT 原版 initramfs、修改版 `-mod.itb`、sysupgrade 正式包；`env/` 下为 `env_A` / `env_B` |
| `02-工具/` | `zteOnu.exe`（开 telnet）、`putty/`、各 Python 脚本、5 个 PowerShell 启动/自检脚本 |
| `03-备份/` | 本机 128 KiB 原厂 env 块 `env_cur_from_device.bin` + 备份校验和清单（**不含**整片/分区私有备份） |
| `04-日志/` | 本次实测关键日志（写 envA/envB、sysupgrade、验收、TFTP 日志等） |
| `05-传输/` | TFTP / HTTP 运行目录（大文件由启动脚本从 `01-固件/` 自动复制） |
| `00-说明/官方文档/` | 引用的 fxfall/ZWRT TTL 文档、vhu231 README 原文存档 |
| [`校验和_SHA256SUMS.txt`](校验和_SHA256SUMS.txt) | 仓库内全部受检文件的 SHA256（用 `02-工具/0-自检.ps1` 一键核对） |

## 30 秒上手

1. 下载本仓库（`Code → Download ZIP` 或 `git clone`）到无空格路径，例如 `E:\Doubao\temp\G7615v2\`，确认已装 **Python 3**。
2. 以**管理员身份**打开 PowerShell，运行 `02-工具\0-自检.ps1` → 应显示「自检通过 ✓」。
3. 按教程 §3 把直连光猫的网卡 MAC 改为 `00:07:29:55:35:57`、静态 IP 设为 `192.168.1.169/24`，网线插光猫 **LAN3**。
4. 分别开三个 PowerShell 窗口运行：
   - `02-工具\启动-1_备份接收服务.ps1`
   - `02-工具\启动-2_TFTP服务.ps1`
   - `02-工具\启动-3_HTTP文件服务.ps1`
5. 按教程 **§4 → §8** 顺序执行：开 telnet → 备份 → 写 env_A → 拔电重启进内存版 → 写 env_B → `sysupgrade` → 验收。

> 详细命令、原理与每一个坑的解释都在教程里，**不要跳过 §2 红线**。

## 方案一句话概括

1. **阶段 1（原厂系统）**：用 `zteOnu` 恢复出厂并打开临时/永久 telnet；只向 `mtd0 @ 0x280000` 写入 128 KiB 的 `env_A`（把 `bootcmd` 改为 TFTP 引导内存版），用补丁版 `nand_p` 绕过原厂 `issafemode`。
2. **阶段 2（U‑Boot / 内存版）**：拔电重启，U‑Boot 按 `env_A` 从 PC 的 TFTP 拉取修改版 `initramfs-mod.itb`（DTB 中去掉 `u-boot` 分区的 `read-only` 属性）并启动内存版 ZWRT。
3. **阶段 3（内存版写入正式系统）**：在内存版里写入终态 `env_B`（`bootcmd` 改为从 `mtd6` 读 kernel 启动），再执行 `sysupgrade -n` 写入 `kernel` + `ubi`，重启后完全脱离 PC/TFTP 从 flash 启动。

## 重要红线

- **只允许写 `mtd0` 的 `0x280000` 这一个 128 KiB env 块**；其余 `mtd0`、`u-boot`、`others`、`parameter tags`、`wlan`、`usercfg`、`bbt_reserved` 等原厂只读/校准分区一律禁止擦写。
- 刷机前先在内存版 `initramfs` 里核对 `/proc/mtd` 并自行备份全部分区；`03-备份/` 中随仓库提供的仅是 128 KiB 的 `env_cur_from_device.bin`，**完整整片备份因含本机 SN/MAC/校准数据，未随公开仓库发布**。
- 若你的 G7615V2 是家里的主网关，请提前记录 LOID/宽带识别码、VLAN、Wi‑Fi 等配置，并自行承担断网/回退成本；本教程的实测机不是现网主网关。

## 公开版脱敏说明

本仓库为公开版本，已对真实设备与测试机的敏感信息做处理（原始未脱敏照片与完整备份仅作者本地留存）：

- **真机铭牌照片**：默认账号/密码、无线名称/密钥、设备标识、XG‑PON SN、PON MAC、MAC、EN 与条码均用不透明色块覆盖。
- **实机截图**：`images/02-overview.png`、`03-wireless.png`、`04-network.png` 中的主机名、PC IP/MAC、设备 LAN/Wi‑Fi MAC/BSSID 及 IPv6 ULA 均已用「已脱敏」色块覆盖。
- **文字与日志**：真实 SN 记为 `ZTEG********`；设备 MAC 仅保留 OUI 与接口尾字节（如 `3C:6F:9B:XX:XX:C9`）；测试 PC 主机名记为 `Test-PC`，其 DHCP 地址记为示例值 `192.168.1.188`。
- **未上传**：`mtd0_whole_flash.bin` 等整片/分区原厂备份、含敏感信息的真机铭牌原图、`03-备份` 之外的任何私有备份。
- 教程中的 `telecomadmin / nE7jA%5m`、`root / Zte521` 是公开的电信设备默认超密/telnet 默认口令，不属于个人隐私，但请仅用于你自己拥有的设备。

## 第三方资源与许可（摘要）

完整作者、链接、用途与许可说明见教程 **§12 引用、致谢与许可** 以及 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)。

| 资源 | 作者 / 项目 | 链接 | 许可 / 备注 |
|---|---|---|---|
| **ZWRT 固件**及 `docs/ttl-flash-g7615v2.md` | fxfall / `fxfall/ZWRT` | https://github.com/fxfall/ZWRT | 开源（GPL 系，以仓库为准）；本教程把其 TTL 文档里的 U‑Boot 步骤改到 Linux 里完成 |
| **ZWRT-builder 预编译发布** | Nattsu39 / `Nattsu39/ZWRT-builder` | https://github.com/Nattsu39/ZWRT-builder/releases/tag/all-20261216-0421-15f21c4a | 提供本次刷入的原始固件镜像 |
| **ZWRT-G7615AV5 免拆思路** | vhu231 / `vhu231/ZWRT-G7615AV5`、`vhu231/ZWRT-Mod` | https://github.com/vhu231/ZWRT-G7615AV5 | 仅参考免拆思路，未使用其 BootWeb 组件 |
| **zteOnu** v0.1.3 | Septrum101 / `Septrum101/zteOnu` | https://github.com/Septrum101/zteOnu/releases/tag/v0.1.3 | **AGPL-3.0**；`02-工具/LICENSE` 为许可证全文，再分发请附源码链接 |
| **PuTTY** 系列 | Simon Tatham 及 PuTTY 团队 | https://www.chiark.greenend.org.uk/~sgtatham/putty/ | **MIT**；`02-工具/putty/LICENCE` 为许可文本 |
| **OpenWrt / ImmortalWrt / Linux / mtd-utils / BusyBox / U-Boot / mt76** | 各自社区与贡献者 | 见各自官网/仓库 | GPL 等开源许可（固件内已遵循） |
| 恩山无线论坛参考帖（tid 8482795 等） | 各自原作者 | https://www.right.com.cn/forum/forum-78-1.html | 仅事实引用并给出链接，帖子版权归原作者所有 |

### 本仓库原创部分

免 TTL「软刷三段式」流程、`fit_patch_fdt.py`、`make_env.py`、`nand_p.bin` 的补丁方法，以及
`tz.py`、`tftp_srv.py`、`filesrv.py`、`backup_server.py` 等脚本与教程正文为本项目实测编写（与 AI 助手协作整理）；
引用或转载请注明本仓库出处。工具与脚本按「现状」提供，不提供任何担保。