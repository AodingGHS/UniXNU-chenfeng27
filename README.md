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

本机 build-logs/sm8635/ios-27.0.1-24A446/ 下的 report.json 对应 iPhone，memory.json 对比原厂 DTBO 与 Mu 静态内存表，ci-identity.json 记录 CI 身份检查。hardware.dtb 仅供离线核对。49105579917 使用 SM8550 替身，49113161355 使用 SM8635 硬件描述和 iPadOS 参考配置。

## 关于 OS profile 名称

本仓库的 profiles/os/ios-27.0.1-24A446 是独立的 iPhone 离线配置。check_iphone.py 在临时 UniXNU 目录中挂载它，用完整名称选择配置并读取本仓库的 board.toml 和同级 SM8635 源。原版工具只从自身 profiles/os 查找配置，所以直接运行默认 defconfig 仍会加载 iPad 参考配置。

iPhone 配置沿用参考工具链的 XNU 12377.121.6、SDK、内核输出路径和六项源码依赖。原厂内核为 XNU 13432.2.10，ABI 待验证。板级预链接策略仍绑定 iPad 摘要。MR3 仅验证菜单前的内存窗口，iPhone 内核构建与真机启动尚未验证。
