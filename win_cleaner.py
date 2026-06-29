#!/usr/bin/env python3
"""
Windows 预装软件清理工具
扫描微软预装 UWP 应用，分类标识，支持勾选批量卸载
"""

import subprocess
import json
import sys
import threading
import tkinter as tk
from tkinter import ttk, messagebox

# ── 冗余分类规则 ──────────────────────────────────────────────

REDUNDANT = {
    "Microsoft.BingNews":              "资讯 / MSN News",
    "Microsoft.BingSearch":            "Bing 搜索",
    "Microsoft.BingWeather":           "天气",
    "Microsoft.MicrosoftSolitaireCollection": "纸牌游戏合集",
    "Microsoft.GamingApp":             "Xbox 游戏应用",
    "Microsoft.XboxGamingOverlay":     "Xbox 游戏栏叠加层",
    "Microsoft.Edge.GameAssist":       "Edge 游戏助手",
    "Microsoft.MicrosoftOfficeHub":    "Office 中心",
    "Microsoft.OutlookForWindows":     "新版 Outlook",
    "Microsoft.Todos":                 "Microsoft To Do",
    "Microsoft.PowerAutomateDesktop":  "Power Automate 桌面版",
    "Microsoft.GetHelp":               "获取帮助",
    "Microsoft.WindowsFeedbackHub":    "反馈中心",
    "Microsoft.Windows.DevHome":       "开发人员主页",
    "Microsoft.Windows.Photos":        "照片",
    "Microsoft.ZuneMusic":             "媒体播放器",
    "Microsoft.WindowsSoundRecorder":  "录音机",
    "Microsoft.WindowsCamera":         "相机",
    "MicrosoftCorporationII.QuickAssist": "快速助手",
    "Microsoft.YourPhone":             "手机连接",
    "Microsoft.StartExperiencesApp":   "开始菜单推荐",
    "MicrosoftWindows.Client.WebExperience": "Windows Web 体验",
    "MicrosoftWindows.CrossDevice":    "跨设备体验",
}

OPTIONAL = {
    "Microsoft.MicrosoftStickyNotes":  "便笺",
    "Microsoft.WindowsAlarms":         "时钟 / 闹钟",
    "Microsoft.WindowsCalculator":     "计算器",
    "Microsoft.WindowsNotepad":        "记事本",
    "Microsoft.Paint":                 "画图",
    "Microsoft.ScreenSketch":          "截图工具",
    "Microsoft.WindowsTerminal":       "终端 (Windows Terminal)",
    "Microsoft.WindowsStore":          "Microsoft Store",
    "Microsoft.DesktopAppInstaller":   "应用安装程序 (winget)",
    "Microsoft.WindowsAppRuntime.1.8": "WinAppSDK 1.8",
    "Microsoft.WindowsAppRuntime.2":   "WinAppSDK 2",
    "MicrosoftCorporationII.WinAppRuntime.Main.1.8": "WinAppSDK Main 1.8",
    "Microsoft.WindowsAppRuntime.1.7": "WinAppSDK 1.7",
    "Microsoft.WindowsAppRuntime.1.6": "WinAppSDK 1.6",
    "Microsoft.WindowsAppRuntime.1.4": "WinAppSDK 1.4",
    "MicrosoftCorporationII.WinAppRuntime.Main.1.4": "WinAppSDK Main 1.4",
    "MicrosoftCorporationII.WinAppRuntime.Singleton": "WinAppSDK Singleton",
    "MicrosoftWindows.UndockedDevKit": "Undocked Dev Kit",
}

def classify(name, desc=""):
    """根据包名分类"""
    if name in REDUNDANT:
        return "可卸载", REDUNDANT[name]
    if name in OPTIONAL:
        return "按需", OPTIONAL[name]
    # 系统核心
    core_keywords = [
        "AAD.BrokerPlugin", "AccountsControl", "AsyncTextService",
        "BioEnrollment", "CredDialogHost", "ECApp", "LockApp",
        "ShellExperienceHost", "StartMenuExperienceHost",
        "CloudExperienceHost", "ContentDeliveryManager",
        "OOBE", "ParentalControls", "PeopleExperienceHost",
        "PinningConfirmationDialog", "SecureAssessmentBrowser",
        "CapturePicker", "XGpuEjectDialog", "NarratorQuickStart",
        "PrintQueueActionCenter", "AssignedAccessLockApp",
        "SecHealthUI", "ScreenSketch",
        "StorePurchaseApp", "Win32WebViewHost",
        "WidgetsPlatformRuntime", "Apprep.ChxApp",
        # 运行时
        "NET.Native", "VCLibs", "UI.Xaml", "VP9Video",
        "WebMediaExtensions", "WebpImageExtension",
        "HEIFImageExtension", "HEVCVideoExtension",
        "MPEG2VideoExtension", "RawImageExtension",
        "AV1VideoExtension", "AVCEncoderVideoExtension",
        "ApplicationCompatibilityEnhancements",
        "AIFabric", "AugLoop", "Client.CBS", "Client.Core",
        "Client.CoreAI", "Client.FileExp", "Client.Photon",
        "Client.OOBE",
        "LanguageExperiencePack", "Ink.Handwriting",
        "Winget.Source", "WinAppRuntime.CBS",
        "WinAppRuntime.DDLM", "WinAppRuntime.Main",
        "Edge.Stable", "EdgeDevToolsClient",
        # 其他核心
        "57242383", "61869720", "61869721", "61869722", "61869836",
    ]
    for kw in core_keywords:
        if kw in name:
            return "系统核心", desc or "系统运行必需组件"
    return "其他", desc

# ── PowerShell 接口 ───────────────────────────────────────────

def run_ps(script):
    """执行 PowerShell 脚本，返回 (stdout, stderr, exit_code)"""
    try:
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
             "-Command", script],
            capture_output=True, text=True, timeout=60,
            creationflags=subprocess.CREATE_NO_WINDOW
        )
        return proc.stdout, proc.stderr, proc.returncode
    except Exception as e:
        return "", str(e), 1


def scan_apps():
    """扫描所有已安装的微软 UWP 应用"""
    script = '''
    Get-AppxPackage -AllUsers | Where-Object {
        $_.Name -like "*Microsoft*" -or $_.PublisherId -like "*Microsoft*"
    } | ForEach-Object {
        [PSCustomObject]@{
            Name = $_.Name
            FullName = $_.PackageFullName
            Version = $_.Version.ToString()
            InstallLocation = $_.InstallLocation
        }
    } | ConvertTo-Json -Compress
    '''
    stdout, stderr, code = run_ps(script)
    try:
        apps = json.loads(stdout)
        if isinstance(apps, dict):
            apps = [apps]
        return apps
    except json.JSONDecodeError:
        # Fallback: line-by-line parse
        lines = [l.strip() for l in stdout.split('\n') if l.strip()]
        apps = []
        for line in lines:
            apps.append({"Name": line, "FullName": "", "Version": "", "InstallLocation": ""})
        return apps


def uninstall_app(name, package_full_name):
    """卸载指定 UWP 应用 — 所有用户 + 预配包"""
    script = f'''
$ErrorActionPreference = "Continue"
$results = @()

# 1. 移除所有用户的已安装包
$pkgs = Get-AppxPackage -AllUsers | Where-Object {{ $_.Name -eq "{name}" }}
foreach ($p in $pkgs) {{
    try {{
        Remove-AppxPackage -Package $p.PackageFullName -AllUsers -ErrorAction Stop
        $results += "OK: removed package for $($p.PackageUserInformation.UserSecurityId)"
    }} catch {{
        # 0x80073CFA = 系统核心组件，完全禁止卸载
        # 0x80070032 = 不支持该请求
        $errMsg = $_.Exception.Message
        if ($errMsg -match "0x80073CFA") {{
            $results += "BLOCKED: system core component (0x80073CFA)"
        }} else {{
            # 降级尝试单用户卸载
            try {{
                Remove-AppxPackage -Package $p.PackageFullName -ErrorAction Stop
                $results += "OK: removed package (single user)"
            }} catch {{
                $results += "WARN: package remove failed - $($_.Exception.Message)"
            }}
        }}
    }}
}}

# 2. 移除预配包
$provisioned = Get-AppxProvisionedPackage -Online | Where-Object {{ $_.DisplayName -eq "{name}" }}
foreach ($pp in $provisioned) {{
    try {{
        Remove-AppxProvisionedPackage -Online -PackageName $pp.PackageName -ErrorAction Stop
        $results += "OK: removed provisioned package"
    }} catch {{
        $results += "WARN: provisioned remove failed - $($_.Exception.Message)"
    }}
}}

if ($results.Count -eq 0) {{
    Write-Output "NONE_FOUND"
}} else {{
    Write-Output ($results -join "`n")
}}
'''
    stdout, stderr, code = run_ps(script)
    # 只要有 OK 就算成功；BLOCKED 不算失败也不算成功，属于预期内
    success = "OK:" in stdout
    blocked = "BLOCKED:" in stdout
    return success, blocked, stdout, stderr


# ── GUI ─────────────────────────────────────────────────────

class WinCleanerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Windows 预装软件清理工具 v1.0")
        self.root.geometry("1300x860")
        self.root.minsize(1000, 700)

        # 全局字体
        self.font_default = ("Microsoft YaHei UI", 14)
        self.font_bold = ("Microsoft YaHei UI", 14, "bold")
        self.font_heading = ("Microsoft YaHei UI", 15, "bold")
        self.font_tree = ("Microsoft YaHei UI", 14)

        style = ttk.Style()
        style.configure(".", font=self.font_default)
        style.configure("Treeview", font=self.font_tree, rowheight=38)
        style.configure("Treeview.Heading", font=self.font_heading)
        style.configure("TButton", font=self.font_default)
        style.configure("TLabel", font=self.font_default)
        style.configure("TCombobox", font=self.font_default)

        # 应用数据
        self.all_apps = []
        self.check_vars = {}
        self.app_map = {}  # display_name -> full info
        self.category_order = ["可卸载", "按需", "其他", "系统核心"]

        self.setup_ui()
        self.scan()

    def setup_ui(self):
        # ── 顶部工具栏 ──
        toolbar = ttk.Frame(self.root)
        toolbar.pack(fill=tk.X, padx=10, pady=(10, 0))

        ttk.Button(toolbar, text="🔄 重新扫描", command=self.scan).pack(side=tk.LEFT, padx=2)

        self.status_label = ttk.Label(toolbar, text="就绪")
        self.status_label.pack(side=tk.LEFT, padx=15)

        # 分类筛选
        ttk.Label(toolbar, text="筛选:").pack(side=tk.RIGHT, padx=2)
        self.filter_var = tk.StringVar(value="全部")
        filter_cb = ttk.Combobox(toolbar, textvariable=self.filter_var,
                                 values=["全部", "可卸载", "按需", "其他", "系统核心"],
                                 width=10, state="readonly")
        filter_cb.pack(side=tk.RIGHT, padx=2)
        filter_cb.bind("<<ComboboxSelected>>", lambda e: self.refresh_tree())

        # ── 主内容区（Treeview + 滚动条） ──
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        columns = ("checkbox", "app_name", "description", "version", "category")
        self.tree = ttk.Treeview(main_frame, columns=columns, show="headings",
                                 selectmode="extended")
        self.tree.heading("checkbox", text="☐")
        self.tree.heading("app_name", text="应用名称")
        self.tree.heading("description", text="说明")
        self.tree.heading("version", text="版本")
        self.tree.heading("category", text="分类")

        self.tree.column("checkbox", width=50, anchor=tk.CENTER, stretch=False)
        self.tree.column("app_name", width=420)
        self.tree.column("description", width=440)
        self.tree.column("version", width=150)
        self.tree.column("category", width=120)

        scrollbar_y = ttk.Scrollbar(main_frame, orient=tk.VERTICAL, command=self.tree.yview)
        scrollbar_x = ttk.Scrollbar(main_frame, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscrollcommand=scrollbar_y.set, xscrollcommand=scrollbar_x.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar_y.grid(row=0, column=1, sticky="ns")
        scrollbar_x.grid(row=1, column=0, sticky="ew")
        main_frame.grid_rowconfigure(0, weight=1)
        main_frame.grid_columnconfigure(0, weight=1)

        # 单击复选框列切换勾选
        self.tree.bind("<ButtonRelease-1>", self.on_tree_click)
        # 右键菜单
        self.tree.bind("<Button-3>", self.on_right_click)

        # ── 底部操作栏 ──
        bottom = ttk.Frame(self.root)
        bottom.pack(fill=tk.X, padx=10, pady=(0, 10))

        ttk.Button(bottom, text="全选可卸载", command=self.select_all_redundant).pack(side=tk.LEFT, padx=2)
        ttk.Button(bottom, text="全不选", command=self.deselect_all).pack(side=tk.LEFT, padx=2)
        ttk.Button(bottom, text="🗑 卸载选中", command=self.uninstall_selected).pack(side=tk.LEFT, padx=(20, 2))

        self.progress = ttk.Progressbar(bottom, mode="indeterminate", length=200)
        self.progress.pack(side=tk.RIGHT, padx=10)

        self.count_label = ttk.Label(bottom, text="共 0 个应用")
        self.count_label.pack(side=tk.RIGHT, padx=10)

    # ── 数据加载 ──

    def scan(self):
        self.status_label.config(text="正在扫描...")
        self.progress.start()
        self.tree.delete(*self.tree.get_children())
        self.check_vars.clear()
        self.all_apps = []

        def worker():
            apps = scan_apps()
            self.root.after(0, lambda: self.on_scan_done(apps))

        threading.Thread(target=worker, daemon=True).start()

    def on_scan_done(self, apps):
        self.progress.stop()
        self.all_apps = apps
        if not apps:
            self.status_label.config(text="扫描完成 - 未找到应用")
            return

        # 按分类排序
        def sort_key(a):
            cat, _ = classify(a["Name"])
            order = {"可卸载": 0, "按需": 1, "其他": 2, "系统核心": 3}
            return order.get(cat, 99)

        self.all_apps.sort(key=sort_key)

        self.refresh_tree()
        self.status_label.config(text=f"扫描完成 - 共 {len(apps)} 个微软应用")

    def refresh_tree(self):
        self.tree.delete(*self.tree.get_children())
        filter_cat = self.filter_var.get()
        count = 0

        for app in self.all_apps:
            name = app["Name"]
            ver = app.get("Version", "")
            cat, desc = classify(name)

            if filter_cat != "全部" and cat != filter_cat:
                continue

            # 生成唯一键
            key = app.get("FullName", name)
            if key not in self.check_vars:
                self.check_vars[key] = tk.BooleanVar(value=(cat == "可卸载"))

            if key not in self.app_map:
                self.app_map[key] = app

            # checkbox 显示
            display_name = name
            if len(display_name) > 55:
                display_name = display_name[:52] + "..."

            chk_mark = "☑" if self.check_vars[key].get() else "☐"

            tag = f"cat_{cat.replace('/', '_')}"
            item_id = self.tree.insert("", tk.END,
                                        values=(chk_mark, display_name, desc, ver, cat),
                                        tags=(tag,))
            # 存储 key 到 item_id 的映射
            setattr(self, f"_item_{item_id}", key)
            count += 1

        # 颜色标记
        self.tree.tag_configure("cat_可卸载", foreground="#d35400")
        self.tree.tag_configure("cat_按需", foreground="#2980b9")
        self.tree.tag_configure("cat_系统核心", foreground="#7f8c8d")

        self.count_label.config(text=f"共 {count} 个应用")

    # ── 交互 ──

    def on_tree_click(self, event):
        """点击复选框列切换勾选"""
        region = self.tree.identify_region(event.x, event.y)
        column = self.tree.identify_column(event.x)
        item = self.tree.identify_row(event.y)

        if region == "cell" and column == "#1" and item:
            key = getattr(self, f"_item_{item}", None)
            if key and key in self.check_vars:
                new_val = not self.check_vars[key].get()
                self.check_vars[key].set(new_val)
                chk = "☑" if new_val else "☐"
                self.tree.item(item, values=(chk,) + self.tree.item(item, "values")[1:])

    def on_right_click(self, event):
        """右键菜单"""
        item = self.tree.identify_row(event.y)
        if not item:
            return
        menu = tk.Menu(self.root, tearoff=0)
        menu.add_command(label="查看详情", command=lambda: self.show_detail(item))
        menu.add_command(label="勾选此类", command=lambda: self.check_category(item))
        menu.add_command(label="取消此类", command=lambda: self.uncheck_category(item))
        menu.post(event.x_root, event.y_root)

    def show_detail(self, item):
        key = getattr(self, f"_item_{item}", None)
        if key and key in self.app_map:
            app = self.app_map[key]
            info = (
                f"包名: {app['Name']}\n"
                f"完整名: {app.get('FullName', 'N/A')}\n"
                f"版本: {app.get('Version', 'N/A')}\n"
                f"路径: {app.get('InstallLocation', 'N/A')}"
            )
            messagebox.showinfo("应用详情", info)

    def check_category(self, item):
        cat = self.tree.item(item, "values")[4]
        for key, var in self.check_vars.items():
            app = self.app_map.get(key, {})
            c, _ = classify(app.get("Name", ""))
            if c == cat:
                var.set(True)
        self.refresh_tree()

    def uncheck_category(self, item):
        cat = self.tree.item(item, "values")[4]
        for key, var in self.check_vars.items():
            app = self.app_map.get(key, {})
            c, _ = classify(app.get("Name", ""))
            if c == cat:
                var.set(False)
        self.refresh_tree()

    def select_all_redundant(self):
        for key, var in self.check_vars.items():
            app = self.app_map.get(key, {})
            cat, _ = classify(app.get("Name", ""))
            if cat == "可卸载":
                var.set(True)
        self.refresh_tree()

    def deselect_all(self):
        for var in self.check_vars.values():
            var.set(False)
        self.refresh_tree()

    # ── 卸载 ──

    def uninstall_selected(self):
        """卸载选中的应用"""
        to_remove = []
        for key, var in self.check_vars.items():
            if var.get() and key in self.app_map:
                to_remove.append(self.app_map[key])

        if not to_remove:
            messagebox.showinfo("提示", "请先勾选要卸载的应用")
            return

        names = "\n".join([f"  • {a['Name']}" for a in to_remove])
        if not messagebox.askyesno("确认卸载",
                                   f"将卸载以下 {len(to_remove)} 个应用:\n\n{names}\n\n确定继续？"):
            return

        self.status_label.config(text="卸载中...")
        self.progress.start()

        def worker():
            success = 0
            failed = []
            total = len(to_remove)

            for i, app in enumerate(to_remove):
                name = app["Name"]
                full = app.get("FullName", "")
                self.root.after(0, lambda n=name, idx=i+1, t=total:
                                self.status_label.config(
                                    text=f"卸载中 ({idx}/{t}): {n[-50:]}"))

                # 一次性卸载所有用户包 + 预配包
                ok, blocked, stdout, stderr = uninstall_app(name, full)

                if ok:
                    success += 1
                elif blocked:
                    # 系统核心组件，不算失败，提示用户
                    failed.append((name, "系统核心组件，Windows 禁止卸载"))
                else:
                    failed.append((name, stderr or stdout))

            self.root.after(0, lambda: self.on_uninstall_done(success, failed, len(to_remove)))

        threading.Thread(target=worker, daemon=True).start()

    def on_uninstall_done(self, success, failed, total):
        self.progress.stop()

        msg = f"成功卸载: {success}/{total}"
        if failed:
            msg += f"\n\n失败 ({len(failed)}):\n"
            for name, err in failed[:5]:
                msg += f"  • {name[-40:]}: {err[:80]}\n"

        messagebox.showinfo("卸载完成", msg)

        # 重新扫描
        self.status_label.config(text="重新扫描中...")
        self.scan()


def main():
    root = tk.Tk()

    # 设置 DPI 感知（Windows）
    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except:
        pass

    app = WinCleanerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
