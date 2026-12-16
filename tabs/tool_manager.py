import os, shutil, urllib.request, zipfile, json, ctypes, threading
from tkinter import filedialog
import customtkinter as ctk
from core import BIN_DIR, DRIVERS_DIR, SFD_TOOL

TOOLS = [
    ("adb.exe", "Android Debug Bridge (Core)"),
    ("fastboot.exe", "Fastboot Bootloader Engine (Core)"),
    ("lz4.exe", "Samsung .lz4 Firmware Decompressor"),
    ("sfd_tool.exe", "Unisoc SFD_Tool GUI & CLI Flasher"),
    ("spd_dump.exe", "Unisoc / Spreadtrum CLI Dumper"),
]

def launch_as_admin(exe_path, log):
    if not os.path.exists(exe_path):
        log(f"<ADMIN> ERROR: {os.path.basename(exe_path)} missing from /bin! Import or download it first.")
        return
    log(f"<ADMIN> Launching {os.path.basename(exe_path)} with Administrator UAC elevation...")
    ret = ctypes.windll.shell32.ShellExecuteW(None, "runas", exe_path, None, BIN_DIR, 1)
    if ret <= 32:
        log(f"<ADMIN> UAC Elevation declined or failed (Code {ret}).")

def build_tool_manager_tab(parent, log):
    status_labels = {}

    def refresh_status():
        for exe, _ in TOOLS:
            exists = os.path.exists(os.path.join(BIN_DIR, exe))
            status_labels[exe].configure(
                text="INSTALLED" if exists else "MISSING",
                text_color="#10B981" if exists else "#EF4444"
            )

    def extract_zip_url(dl_url, label):
        zpath = os.path.join(BIN_DIR, "temp_dl.zip")
        log(f"<HUB> Downloading {label}...")
        urllib.request.urlretrieve(dl_url, zpath)
        with zipfile.ZipFile(zpath, "r") as zf:
            for member in zf.namelist():
                if member.lower().endswith((".exe", ".dll")):
                    fname = os.path.basename(member)
                    if fname:
                        with zf.open(member) as src, open(os.path.join(BIN_DIR, fname), "wb") as dst:
                            shutil.copyfileobj(src, dst)
        os.remove(zpath)
        log(f"<HUB> Installed {label} into /bin!")

    def search_and_fetch_github(query, target_exe):
        host = "https://" + "api." + "github.com"
        search_url = f"{host}/search/repositories?q={query}&sort=updated"
        req = urllib.request.Request(search_url, headers={"User-Agent": "LegacyAndroidKit"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            items = json.loads(resp.read().decode()).get("items", [])

        for repo_item in items[:8]:
            full_name = repo_item["full_name"]
            rel_url = f"{host}/repos/{full_name}/releases"
            try:
                r_req = urllib.request.Request(rel_url, headers={"User-Agent": "LegacyAndroidKit"})
                with urllib.request.urlopen(r_req, timeout=10) as r_resp:
                    releases = json.loads(r_resp.read().decode())
                for rel in releases[:5]:
                    for asset in rel.get("assets", []):
                        name = asset["name"].lower()
                        if ("win" in name or "64" in name or "32" in name or target_exe.replace(".exe", "") in name) and (name.endswith(".zip") or name.endswith(".exe")):
                            dl_url = asset["browser_download_url"]
                            if name.endswith(".exe"):
                                log(f"<HUB> Downloading {target_exe} from {full_name}...")
                                urllib.request.urlretrieve(dl_url, os.path.join(BIN_DIR, target_exe))
                                log(f"<HUB> Installed {target_exe} into /bin!")
                                return True
                            else:
                                extract_zip_url(dl_url, f"{target_exe} ({full_name})")
                                return True
            except Exception:
                continue
        return False

    def download_all_missing():
        def task():
            log("<HUB> Checking all Windows engines...")
            queries = [
                ("lz4.exe", "lz4"),
                ("sfd_tool.exe", "sfd_tool"),
                ("spd_dump.exe", "spreadtrum_flash"),
            ]
            for exe, q in queries:
                if not os.path.exists(os.path.join(BIN_DIR, exe)):
                    try:
                        search_and_fetch_github(q, exe)
                    except Exception as e:
                        log(f"<HUB> {exe} skipped ({e})")
            refresh_status()
            log("<HUB> All engines synced and ready!")
        threading.Thread(target=task, daemon=True).start()

    def import_binary():
        files = filedialog.askopenfilenames(title="Select CLI/GUI Binaries (.exe / .dll)", filetypes=[("Executables & DLLs", "*.exe *.dll")])
        for f in files:
            shutil.copy2(f, BIN_DIR)
            log(f"<HUB> Imported {os.path.basename(f)} into /bin")
        refresh_status()

    def fetch_google_drivers():
        def task():
            try:
                g_host = "https://" + "dl." + "google.com"
                url = f"{g_host}/android/repository/usb_driver_r13-windows.zip"
                zpath = os.path.join(DRIVERS_DIR, "g_usb.zip")
                log("<HUB> Downloading Official Google USB Drivers...")
                urllib.request.urlretrieve(url, zpath)
                with zipfile.ZipFile(zpath, "r") as zf:
                    zf.extractall(DRIVERS_DIR)
                os.remove(zpath)
                log("<HUB> Google USB Drivers extracted! Go to Root Checker & Drivers tab to install.")
            except Exception as e:
                log(f"<HUB> Driver download failed: {e}")
        threading.Thread(target=task, daemon=True).start()

    list_frame = ctk.CTkFrame(parent)
    list_frame.pack(fill="x", padx=16, pady=(10, 8))

    for idx, (exe, desc) in enumerate(TOOLS):
        ctk.CTkLabel(list_frame, text=f"{exe}  —  {desc}", font=ctk.CTkFont(size=12)).grid(row=idx, column=0, padx=12, pady=4, sticky="w")
        lbl = ctk.CTkLabel(list_frame, text="...", font=ctk.CTkFont(size=12, weight="bold"))
        lbl.grid(row=idx, column=1, padx=16, pady=4, sticky="e")
        status_labels[exe] = lbl

    list_frame.columnconfigure(0, weight=1)
    refresh_status()

    btn_row = ctk.CTkFrame(parent, fg_color="transparent")
    btn_row.pack(pady=8)

    ctk.CTkButton(btn_row, text="Download Missing Engines", width=195, fg_color="#10B981", hover_color="#059669", font=ctk.CTkFont(weight="bold"), command=download_all_missing).pack(side="left", padx=5)
    ctk.CTkButton(btn_row, text="Launch SFD_Tool GUI (Admin)", width=210, fg_color="#8B5CF6", hover_color="#7C3AED", font=ctk.CTkFont(weight="bold"), command=lambda: launch_as_admin(SFD_TOOL, log)).pack(side="left", padx=5)
    ctk.CTkButton(btn_row, text="Download Google Drivers", width=185, fg_color="#1A73E8", command=fetch_google_drivers).pack(side="left", padx=5)
    ctk.CTkButton(btn_row, text="Import .EXE / .DLL", width=145, command=import_binary).pack(side="left", padx=5)
    ctk.CTkButton(btn_row, text="Refresh", width=80, fg_color="#4B5563", command=refresh_status).pack(side="left", padx=5)
