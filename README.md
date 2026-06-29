# Win 预装软件清理工具 (Windows Bloatware Remover)

> 🧹 一键扫描 + 批量卸载 Windows 预装冗余 UWP 应用

![Platform](https://img.shields.io/badge/platform-Windows%2010%2F11-blue)
![Python](https://img.shields.io/badge/python-3.11+-green)
![License](https://img.shields.io/badge/license-MIT-orange)

## ✨ 特性

- 🔍 **智能扫描** — 自动识别所有微软预装 UWP 应用（~100+ 个）
- 🎯 **三色分类**:
  - 🔴 **可卸载** — Xbox / Bing / OfficeHub / Outlook 等明确冗余
  - 🔵 **按需** — 计算器 / 画图 / 记事本 / Store 等有替代品的
  - ⚫ **系统核心** — 运行时组件，不建议动
- ☑️ **批量操作** — 勾选 + 一键卸载，支持右键批量勾选/取消
- 🛡️ **安全机制** — 识别 `0x80073CFA` 等系统保护错误，友好提示
- 📦 **单文件 EXE** — PyInstaller 打包，10MB 左右，便携分发

## 📸 截图

界面包含 5 列：勾选 / 应用名 / 说明 / 版本 / 分类

## 🚀 使用

### 直接下载 EXE

从 [Releases](../../releases) 下载 `Win预装软件清理.exe`，**右键 → 以管理员身份运行**

### 从源码运行

```bash
git clone https://github.com/JoshuaCharonTOA/win-cleaner.git
cd win-cleaner
pip install pyinstaller
python win_cleaner.py
```

### 自行打包

```bash
python -m PyInstaller --onefile --windowed --name "Win预装软件清理" win_cleaner.py
# 产物在 dist/
```

## 🛠️ 工作原理

1. **扫描** — 调用 `Get-AppxPackage -AllUsers` 枚举所有 UWP 应用
2. **分类** — 维护 `REDUNDANT` / `OPTIONAL` / `CORE` 三张名单匹配
3. **卸载** — 调用 `Remove-AppxPackage -AllUsers` + `Remove-AppxProvisionedPackage -Online` 双重清理
4. **重扫** — 卸载后自动刷新列表验证

## ⚠️ 注意事项

- **必须以管理员身份运行**（UWP 卸载需要 SYSTEM 权限）
- 卸载 Xbox / Edge / 运行时组件可能导致系统不稳定，**建议先备份还原点**
- 部分组件被 Windows 标记为 `0x80073CFA`（系统核心），会跳过并提示

## 📋 可清理的主要组件

| 分类 | 典型应用 |
|------|---------|
| Xbox 全家桶 | `Microsoft.GamingApp`, `XboxGamingOverlay`, `Edge.GameAssist` |
| Bing 全家桶 | `BingNews`, `BingSearch`, `BingWeather` |
| 办公 | `MicrosoftOfficeHub`, `OutlookForWindows`, `Todos` |
| 娱乐 | `MicrosoftSolitaireCollection`, `ZuneMusic`, `WindowsSoundRecorder` |
| 系统 | `DevHome`, `PowerAutomateDesktop`, `QuickAssist`, `YourPhone` |

## 📝 License

MIT © JoshuaCharonTOA
