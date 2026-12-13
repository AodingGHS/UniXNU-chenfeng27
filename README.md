# UniXNU-chenfeng27

Minimal device-repository skeleton for the Xiaomi Civi 4 Pro (chenfeng, **SM8635**)
targeting **iPhone 版 iOS 27.0.1 (24A446), iPhone17,1 / d93ap, arm64e**.

This is the honest target: `unixnu fetch` stops until an SM8635 SoC feed exists.

## 状态（2026-12-13）

| 项 | 状态 |
|---|---|
| 目标身份（IPSW / 组件 / 内核哈希）| 已在 `ios27/` 校验，见 `ios27/REPORT-20261213.md` |
| 板级配置 | 本仓库（skeleton）|
| SM8635 平台源 | **缺失**（上游无 `UniXNU-sm8635-common`）|
| 设备树 | 仅有占位文件 |
| 内核编译 | 本机受四参数 `__ptrauth` 阻塞，见 `ios27/TOOLCHAIN-RESEARCH.md` |

## 用法

```sh
cd ../UniXNU
./unixnu defconfig chenfeng27_defconfig -D ../device-repos/UniXNU-chenfeng27
./unixnu fetch -D ../device-repos/UniXNU-chenfeng27        # 需要 feeds.toml 里的 SoC pin
./unixnu status --json -D ../device-repos/UniXNU-chenfeng27
./unixnu build kernel -D ../device-repos/UniXNU-chenfeng27
```

CI 入口是 UniXNU 的 `macOS build` 工作流（`macos-26` + Xcode 26.6），把
`device_repository` 指到本仓库、`defconfig=chenfeng27_defconfig`、`steps=kernel`。

## 不要做的事

- 不要把这里当成可启动配置：没有 SM8635 平台源、没有真实 userdata 几何、没有根策略。
- 不要复用 iPad 的地址、哈希或根镜像。

## 关于 OS profile 名称

本 UniXNU 修订只有 `ipados-27.0.1-24A446`（XNU 同为 12377.121.6），没有独立的 iOS profile，
因此骨架暂时复用 iPadOS 27 profile 作为架构/OS 参考。iPhone 目标身份（iPhone17,1 / d93ap /
24A446 / arm64e）记录在 `ios27/target.toml` 与 `ios27/REPORT-20261213.md`，不因复用 profile 而改变。
