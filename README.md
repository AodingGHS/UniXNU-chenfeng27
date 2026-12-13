# UniXNU-chenfeng27

Minimal device-repository skeleton for the Xiaomi Civi 4 Pro (chenfeng, **SM8635**)
targeting **iPhone 版 iOS 27.0.1 (24A446), iPhone17,1 / d93ap, arm64e**.

## 本地验证（2026-12-13）

板级配置已通过 local.toml 加载同级的 UniXNU-sm8635-common。当前只验证硬件描述和配置解析。设备树描述八个核心，仅启用 CPU0，向 arm-io 导出 GICv3 和定时器。UFS 保持禁用。

在新环境中，将 local.toml.example 的 source 表合并到本目录的 local.toml。准备原厂 out/chenfeng-firmware.dtb、out/dtbo_stock.img、本地 chenfeng-mu 源码、ios27/ 下的清单与已提取的固件输入，以及 WSL 下的 ~/UniXNU-fork、Python 3.11+、dtc 和 fdtoverlay。在工作区根目录运行以下命令。

```powershell
wsl.exe -e python3 -B ios27/check_iphone.py
wsl.exe -e python3 -B ios27/check_memory.py
wsl.exe -e python3 -B ios27/test_memory.py -v
wsl.exe -e python3 -B ios27/check_sm8635.py
```

在 build-logs/sm8635/ 下，ios-27.0.1-24A446/report.json 对应 iPhone，memory.json 记录原厂 DTBO 与 Mu 静态内存表的比对结果，顶层 report.json 对应旧的 iPad 参考配置。hardware.dtb 只供离线核对。远程 feeds.toml 尚未固定 SM8635 源，CI 无法自动取得本机目录。上一次成功的 CI 使用 SM8550 替身。

## 关于 OS profile 名称

本仓库的 profiles/os/ios-27.0.1-24A446 是独立的 iPhone 离线配置。check_iphone.py 在临时 UniXNU 目录中挂载它，用完整名称选择配置并读取本仓库的 board.toml 和同级 SM8635 源。原版工具只从自身 profiles/os 查找配置，所以直接运行默认 defconfig 仍会加载 iPad 参考配置。

XNU 12377.121.6 与 SDK 字段沿用参考工具链，尚待 ABI 验证。iPhone 配置只固定内核摘要，未提供预链接策略和根镜像。脚本只解析补丁计划。运行时内存、真实平台驱动、内核构建和真机启动均未验证。
