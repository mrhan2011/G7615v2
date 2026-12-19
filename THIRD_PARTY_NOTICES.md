# 第三方资源与许可声明（Third-Party Notices）

本仓库的教程与工具包引用了以下公开资源和开源项目。完整引用表、作者与链接见教程
[`教程_G7615V2免TTL刷机.md`](教程_G7615V2免TTL刷机.md) 的 **§12 引用、致谢与许可**。
本文件仅做汇总，方便再分发时核对许可与来源；如与上游仓库不一致，以各上游仓库为准。

## 1. 固件与构建产物

| 资源 | 作者 / 项目 | 来源 | 许可 / 说明 |
|---|---|---|---|
| ZWRT 固件源码与文档（`docs/ttl-flash-g7615v2.md` 等） | fxfall / **fxfall/ZWRT** | https://github.com/fxfall/ZWRT （基于 commit `15f21c4a1342346522f4a75b22f34eea509386d6`） | 开源（GPL 系，具体以该仓库 `LICENSE` 为准） |
| 预编译固件（`initramfs.itb`、`initramfs-mod.itb` 的原始镜像、`squashfs-sysupgrade.bin`） | Nattsu39 / **Nattsu39/ZWRT-builder** | https://github.com/Nattsu39/ZWRT-builder/releases/tag/all-20261216-0421-15f21c4a | 上游构建产物，遵循 ZWRT / ImmortalWrt 许可 |
| 免拆刷机思路参考（G7615AV5 移动版） | vhu231 / **vhu231/ZWRT-G7615AV5**、**vhu231/ZWRT-Mod** | https://github.com/vhu231/ZWRT-G7615AV5 | 仅参考「纯 Telnet + 全分区备份 + 不碰原厂引导」思路，未使用其 BootWeb 组件；以其仓库许可为准 |

**本仓库对固件的修改**：仅对上游 `initramfs.itb` 的 FIT 内 `fdt-1` 做了一处等长字符串替换（`read-only` → `read-onlX`）并重算
FIT 哈希，生成 `zwrt-zte-zx279133-zte_g7615v2-mt76-initramfs-mod.itb`（脚本 `02-工具/fit_patch_fdt.py`，差异与哈希见教程 §11）。
`01-固件/env/env_A_tftp_initramfs.bin`、`env_B_flash_boot.bin` 是基于本机原厂 U-Boot env 重新生成的 128 KiB 环境变量块（脚本 `02-工具/make_env.py`）。
这些修改产物同样遵循上游 ZWRT 的许可；上游源码可从上面的 fxfall/ZWRT 仓库获取。

底层运行环境涉及 **OpenWrt / ImmortalWrt / Linux kernel / mtd-utils / BusyBox / U-Boot / mt76**，
版权归各自社区与贡献者，遵循各自的开源许可。

## 2. 工具

| 资源 | 作者 / 项目 | 来源 | 许可 |
|---|---|---|---|
| `02-工具/zteOnu.exe` v0.1.3（未修改的官方 Release 二进制） | Septrum101 / **Septrum101/zteOnu** | https://github.com/Septrum101/zteOnu/releases/tag/v0.1.3 | **AGPL-3.0**；许可证全文见 `02-工具/LICENSE` |
| `02-工具/putty/`（PUTTY.EXE、PLINK.EXE、PSCP.EXE、PSFTP.EXE、PUTTYGEN.EXE、PAGEANT.EXE、PUTTY.CHM） | Simon Tatham 及 PuTTY 团队 | https://www.chiark.greenend.org.uk/~sgtatham/putty/ | **MIT**；许可文本见 `02-工具/putty/LICENCE` |

再分发 `zteOnu.exe` 时请保留 `02-工具/LICENSE`（AGPL-3.0 全文）并注明源码地址；再分发 PuTTY 时请保留 `02-工具/putty/LICENCE`。

## 3. 论坛与文档引用

- 恩山无线论坛（right.com.cn）相关帖子的版权归原作者所有；本仓库仅在教程 §12.2 中做事实引用并给出链接，未转载帖子正文。
- `00-说明/官方文档/` 中收录的两份上游文档（fxfall/ZWRT 的 `ttl-flash-g7615v2.md` 与 vhu231 的 README）版权归各自作者，仅作离线存档引用，以原仓库为准。

## 4. 本仓库原创部分

免 TTL「软刷三段式」流程、`fit_patch_fdt.py`、`make_env.py`、`nand_p.bin` 生成方式，以及
`tz.py`、`tftp_srv.py`、`filesrv.py`、`backup_server.py` 等脚本和本教程正文为本项目针对
ZTE ZXHN G7615V2-XE 电信版实测编写（与 AI 助手协作整理），未见公开现成方案；引用或转载
请注明本仓库出处。工具与脚本按「现状」提供，不提供任何明示或默示担保；刷机有风险，操作风险自担。