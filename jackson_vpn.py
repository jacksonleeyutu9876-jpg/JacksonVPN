import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from pathlib import Path
import urllib.request, urllib.error, json, subprocess, threading, os, sys, zipfile, tempfile, shutil, re, time

APP = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "JacksonVPN"
CORE_DIR = APP / "core"
DATA_DIR = APP / "data"
CONFIG = DATA_DIR / "config.yaml"
SUBS = DATA_DIR / "subscriptions.json"
CORE_EXE = CORE_DIR / "mihomo.exe"
API = "http://127.0.0.1:9097"
SECRET = "jacksonvpn-local-control"
MIXED_PORT = 7897
GROUP = "手动选择"

def q(s):
    return json.dumps(str(s), ensure_ascii=False)

def api(method, path, payload=None, timeout=4):
    data = None if payload is None else json.dumps(payload).encode()
    req = urllib.request.Request(API + path, data=data, method=method,
        headers={"Authorization": "Bearer " + SECRET, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read()
        return json.loads(raw.decode()) if raw else {}

def refresh_windows_proxy(enable):
    # Set only the current user's WinINET proxy. Does not change VPN routes or browser-specific proxy settings.
    try:
        import winreg
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Internet Settings", 0, winreg.KEY_SET_VALUE)
        if enable:
            winreg.SetValueEx(key, "ProxyServer", 0, winreg.REG_SZ, f"127.0.0.1:{MIXED_PORT}")
            winreg.SetValueEx(key, "ProxyEnable", 0, winreg.REG_DWORD, 1)
        else:
            winreg.SetValueEx(key, "ProxyEnable", 0, winreg.REG_DWORD, 0)
        winreg.CloseKey(key)
        import ctypes
        INTERNET_OPTION_SETTINGS_CHANGED = 39
        INTERNET_OPTION_REFRESH = 37
        ctypes.windll.Wininet.InternetSetOptionW(0, INTERNET_OPTION_SETTINGS_CHANGED, 0, 0)
        ctypes.windll.Wininet.InternetSetOptionW(0, INTERNET_OPTION_REFRESH, 0, 0)
        return True
    except Exception:
        return False

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Jackson VPN")
        self.geometry("900x620")
        self.minsize(760, 500)
        self.configure(bg="#101827")
        APP.mkdir(exist_ok=True); CORE_DIR.mkdir(exist_ok=True); DATA_DIR.mkdir(exist_ok=True)
        self.core = None
        self.subscriptions = self.load_subs()
        self.nodes = []
        self.groups = []
        self.active_sub = None
        self.build_ui()
        self.render_subs()
        self.check_core()

    def build_ui(self):
        tk.Label(self, text="JACKSON VPN", bg="#101827", fg="white",
                 font=("Segoe UI", 22, "bold")).pack(anchor="w", padx=24, pady=(20, 2))
        tk.Label(self, text="SUBSCRIPTION EDITION · MIHOMO CORE", bg="#101827", fg="#8da4c4",
                 font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=26)
        self.status = tk.StringVar(value="就绪：添加 Clash 兼容订阅即可开始")
        tk.Label(self, textvariable=self.status, bg="#101827", fg="#a9bdd8",
                 font=("Segoe UI", 10)).pack(anchor="w", padx=26, pady=12)

        subbox = tk.LabelFrame(self, text="订阅管理", bg="#101827", fg="#dce6f5",
                               padx=10, pady=8, font=("Segoe UI", 10, "bold"))
        subbox.pack(fill="x", padx=24, pady=5)
        self.sublist = tk.Listbox(subbox, height=3, bg="#172338", fg="#e8eef8",
                                  selectbackground="#2459a6", relief="flat")
        self.sublist.pack(side="left", fill="x", expand=True, padx=(0, 10))
        buttons = tk.Frame(subbox, bg="#101827"); buttons.pack(side="right")
        for label, cmd in [("添加订阅", self.add_sub), ("删除", self.delete_sub),
                           ("启用/更新", self.activate_sub)]:
            tk.Button(buttons, text=label, command=cmd, bg="#29476f", fg="white",
                      relief="flat", padx=12, pady=7).pack(fill="x", pady=3)

        nodebox = tk.LabelFrame(self, text="节点列表", bg="#101827", fg="#dce6f5",
                                padx=10, pady=8, font=("Segoe UI", 10, "bold"))
        nodebox.pack(fill="both", expand=True, padx=24, pady=10)
        cols = ("name", "type", "delay", "status")
        self.table = ttk.Treeview(nodebox, columns=cols, show="headings", height=10)
        for c, label, width in [("name","节点名称",390),("type","协议",130),("delay","延迟",120),("status","状态",120)]:
            self.table.heading(c, text=label); self.table.column(c, width=width, anchor="center")
        self.table.pack(fill="both", expand=True)
        self.table.bind("<<TreeviewSelect>>", self.select_node)

        bar = tk.Frame(self, bg="#101827"); bar.pack(fill="x", padx=24, pady=(0, 8))
        tk.Button(bar, text="启动 / 重启内核", command=self.start_core, bg="#29476f",
                  fg="white", relief="flat", padx=14, pady=9).pack(side="left")
        tk.Button(bar, text="刷新节点", command=self.load_nodes, bg="#29476f",
                  fg="white", relief="flat", padx=14, pady=9).pack(side="left", padx=8)
        tk.Button(bar, text="连接所选节点", command=self.switch_node, bg="#18794e",
                  fg="white", relief="flat", padx=14, pady=9).pack(side="left")
        tk.Button(bar, text="开启系统代理", command=lambda: self.system_proxy(True),
                  bg="#2459a6", fg="white", relief="flat", padx=14, pady=9).pack(side="left", padx=8)
        tk.Button(bar, text="关闭系统代理", command=lambda: self.system_proxy(False),
                  bg="#873c49", fg="white", relief="flat", padx=14, pady=9).pack(side="left")
        tk.Label(self, text="本地代理：HTTP/SOCKS 混合端口 127.0.0.1:7897。系统代理开关修改当前 Windows 用户的 WinINET 设置。",
                 bg="#101827", fg="#8da4c4", font=("Segoe UI", 8)).pack(anchor="w", padx=26, pady=(0, 5))
        tk.Label(self, text="安全提示：只添加你信任的服务商订阅。订阅 URL 通常等同于账户凭证，请勿分享或上传。",
                 bg="#101827", fg="#e0b76b", font=("Segoe UI", 8)).pack(anchor="w", padx=26, pady=(0, 14))

        style = ttk.Style(self); style.theme_use("clam")
        style.configure("Treeview", background="#172338", foreground="#e8eef8",
                        fieldbackground="#172338", rowheight=28, borderwidth=0)
        style.configure("Treeview.Heading", background="#24344d", foreground="white")

    def load_subs(self):
        try: return json.loads(SUBS.read_text(encoding="utf-8"))
        except: return []

    def save_subs(self):
        SUBS.write_text(json.dumps(self.subscriptions, ensure_ascii=False, indent=2), encoding="utf-8")

    def render_subs(self):
        self.sublist.delete(0, "end")
        for s in self.subscriptions: self.sublist.insert("end", s["name"])

    def add_sub(self):
        name = simpledialog.askstring("添加订阅", "给订阅起个名称：", parent=self)
        if not name: return
        url = simpledialog.askstring("添加订阅", "粘贴 Clash 兼容订阅链接：", parent=self)
        if not url: return
        if not re.match(r"^https?://", url.strip(), re.I):
            messagebox.showerror("格式错误", "订阅链接必须以 http:// 或 https:// 开头。"); return
        self.subscriptions.append({"name": name.strip(), "url": url.strip()})
        self.save_subs(); self.render_subs()
        self.sublist.selection_clear(0, "end"); self.sublist.selection_set("end")
        self.status.set("订阅已保存。点击“启用/更新”加载节点。")

    def delete_sub(self):
        sel = self.sublist.curselection()
        if not sel: return
        del self.subscriptions[sel[0]]
        self.save_subs(); self.render_subs()
        self.status.set("已删除本地保存的订阅记录。")

    def selected_sub(self):
        sel = self.sublist.curselection()
        return self.subscriptions[sel[0]] if sel else None

    def activate_sub(self):
        sub = self.selected_sub()
        if not sub:
            messagebox.showinfo("Jackson VPN", "请先选择一个订阅。"); return
        self.active_sub = sub
        self.status.set("正在生成 Mihomo 配置并启动内核…")
        threading.Thread(target=self._activate_worker, daemon=True).start()

    def make_config(self, sub):
        provider = "jackson_provider"
        # JSON strings are valid YAML quoted scalars.
        lines = [
            f"mixed-port: {MIXED_PORT}",
            "allow-lan: false",
            "mode: rule",
            "log-level: info",
            "ipv6: false",
            "external-controller: 127.0.0.1:9097",
            f"secret: {q(SECRET)}",
            "profile:",
            "  store-selected: true",
            "  store-fake-ip: true",
            "proxy-providers:",
            f"  {provider}:",
            "    type: http",
            f"    url: {q(sub['url'])}",
            "    path: ./providers/jackson.yaml",
            "    interval: 3600",
            "    health-check:",
            "      enable: true",
            "      url: http://www.gstatic.com/generate_204",
            "      interval: 600",
            "proxy-groups:",
            f"  - name: {q(GROUP)}",
            "    type: select",
            "    use:",
            f"      - {provider}",
            "    proxies:",
            "      - DIRECT",
            "rules:",
            f"  - MATCH,{q(GROUP)}",
        ]
        return "\n".join(lines) + "\n"

    def _activate_worker(self):
        try:
            # Validate subscription reachability before changing active profile.
            req = urllib.request.Request(self.active_sub["url"],
                headers={"User-Agent":"clash.meta"})
            with urllib.request.urlopen(req, timeout=20) as r:
                sample = r.read(1024)
            if not sample:
                raise RuntimeError("订阅返回空内容")
            CONFIG.write_text(self.make_config(self.active_sub), encoding="utf-8")
            self.after(0, self.start_core)
            self.after(1000, self.load_nodes)
        except Exception as e:
            self.after(0, lambda: self.status.set("订阅加载失败：" + str(e)))

    def check_core(self):
        if not CORE_EXE.exists():
            self.status.set("尚未安装 Mihomo 内核。点击“下载/安装内核”可获取官方版本。")
            # Add a first-run helper button unobtrusively.
            tk.Button(self, text="下载 / 安装 Mihomo 官方内核", command=self.download_core,
                      bg="#2459a6", fg="white", relief="flat", padx=14, pady=8).pack(anchor="w", padx=24, pady=(0, 8))

    def download_core(self):
        self.status.set("正在查询 Mihomo 官方 GitHub 最新发行版…")
        threading.Thread(target=self._download_core, daemon=True).start()

    def _download_core(self):
        try:
            req = urllib.request.Request("https://api.github.com/repos/MetaCubeX/mihomo/releases/latest",
                headers={"User-Agent":"JacksonVPN"})
            with urllib.request.urlopen(req, timeout=25) as r: release = json.loads(r.read())
            assets = release.get("assets", [])
            asset = next((a for a in assets if "windows-amd64" in a["name"].lower() and a["name"].lower().endswith(".zip")), None)
            if not asset:
                asset = next((a for a in assets if "windows-amd64" in a["name"].lower() and a["name"].lower().endswith(".exe")), None)
            if not asset: raise RuntimeError("官方发行版中没有找到 Windows amd64 资产")
            CORE_DIR.mkdir(parents=True, exist_ok=True)
            dest = CORE_DIR / asset["name"]
            req = urllib.request.Request(asset["browser_download_url"], headers={"User-Agent":"JacksonVPN"})
            with urllib.request.urlopen(req, timeout=90) as r: dest.write_bytes(r.read())
            if dest.suffix.lower() == ".zip":
                with zipfile.ZipFile(dest) as z:
                    candidates = [n for n in z.namelist() if n.lower().endswith(".exe") and "mihomo" in Path(n).name.lower()]
                    if not candidates: raise RuntimeError("压缩包内未找到 Mihomo EXE")
                    CORE_EXE.write_bytes(z.read(candidates[0]))
                dest.unlink(missing_ok=True)
            else:
                dest.replace(CORE_EXE)
            self.after(0, lambda: self.status.set("Mihomo 内核安装完成。现在可以添加订阅。"))
        except Exception as e:
            self.after(0, lambda: self.status.set("内核下载失败：" + str(e)))

    def start_core(self):
        if not CORE_EXE.exists():
            messagebox.showwarning("缺少内核", "请先点击“下载 / 安装 Mihomo 官方内核”。"); return
        if not CONFIG.exists():
            sub = self.selected_sub()
            if not sub:
                messagebox.showinfo("Jackson VPN", "请先添加并启用一个订阅。"); return
            CONFIG.write_text(self.make_config(sub), encoding="utf-8")
        if self.core and self.core.poll() is None:
            self.core.terminate()
            try: self.core.wait(timeout=4)
            except: self.core.kill()
        try:
            self.core = subprocess.Popen([str(CORE_EXE), "-d", str(DATA_DIR), "-f", str(CONFIG)],
                cwd=str(DATA_DIR), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            self.status.set("Mihomo 正在启动…")
            self.after(2500, self.load_nodes)
        except Exception as e:
            messagebox.showerror("启动失败", str(e))

    def load_nodes(self):
        try:
            data = api("GET", "/proxies")
            obj = data.get("proxies", {})
            self.nodes = []
            group = obj.get(GROUP, {})
            for name in group.get("all", []):
                if name == "DIRECT": continue
                meta = obj.get(name, {})
                self.nodes.append({"name": name, "type": meta.get("type", "未知"),
                                   "now": meta.get("now", "")})
            self.table.delete(*self.table.get_children())
            for n in self.nodes:
                self.table.insert("", "end", values=(n["name"], n["type"], "点击测速", n["now"] or "未选择"))
            self.status.set(f"内核运行中：已读取 {len(self.nodes)} 个节点。")
        except Exception as e:
            self.status.set("尚未读取到节点。请确认订阅格式为 Clash 兼容配置，并检查内核日志。")

    def selected_node(self):
        sel = self.table.selection()
        if not sel: return None
        name = self.table.item(sel[0], "values")[0]
        return name

    def select_node(self, _=None):
        pass

    def switch_node(self):
        name = self.selected_node()
        if not name:
            messagebox.showinfo("Jackson VPN", "请先选择一个节点。"); return
        try:
            api("PUT", "/proxies/" + urllib.parse.quote(GROUP, safe=""), {"name": name})
            self.status.set("已切换节点：" + name)
            self.load_nodes()
        except Exception as e:
            messagebox.showerror("切换失败", str(e))

    def system_proxy(self, enable):
        if enable and not CORE_EXE.exists():
            messagebox.showwarning("Jackson VPN", "请先安装并启动 Mihomo 内核。"); return
        ok = refresh_windows_proxy(enable)
        if ok:
            self.status.set("Windows 系统代理已" + ("开启" if enable else "关闭") + "。")
        else:
            messagebox.showerror("系统代理设置失败", "无法修改当前用户的 Windows 代理设置。")

if __name__ == "__main__":
    import urllib.parse
    App().mainloop()
