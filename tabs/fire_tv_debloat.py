import threading
import customtkinter as ctk
from tkinter import filedialog
from core import ADB, run_cmd, confirm_action

def build_fire_tv_tab(parent, log):
    main = ctk.CTkFrame(parent, fg_color="transparent")
    main.pack(fill="both", expand=True, padx=10, pady=6)

    # Left: Fire Tablet, Android TV & Sideloading
    left = ctk.CTkFrame(main, width=270)
    left.pack(side="left", fill="y", padx=(0, 8), pady=4)
    left.pack_propagate(False)

    ctk.CTkLabel(left, text="Fire Tablet, TV & Sideload", font=ctk.CTkFont(weight="bold")).pack(pady=(8, 6))

    ip_entry = ctk.CTkEntry(left, placeholder_text="Android TV IP (192.168.1.x)", width=240)
    ip_entry.pack(pady=4, padx=10)

    def debloat_fire():
        if confirm_action("Block Amazon Fire OTA & Ads", "Disabling Fire OS OTA update daemons, lockscreen ads, and Alexa telemetry.", "Blocks future Amazon system updates until re-enabled.", log):
            for p in ["com.amazon.kindle.otter.oobe.forced.ota", "com.amazon.device.software.ota", "com.amazon.kindle.kso", "com.amazon.alexa.beaconbroadcaster"]:
                log(f"{p}: {run_cmd([ADB, 'shell', 'pm', 'disable-user', '--user', '0', p])}")

    def pick_run(flag, title, ext):
        f = filedialog.askopenfilename(title=title, filetypes=[(title, ext)])
        if not f:
            return
        if flag == "sideload":
            if not confirm_action("ADB Sideload ZIP", f"Sideloading '{f}' in Recovery mode.", "Flashing an incompatible ROM or Magisk zip can cause a bootloop.", log):
                return
            args = [ADB, "sideload", f]
        else:
            args = [ADB, "install", "-r", f]
        threading.Thread(target=lambda: log(run_cmd(args, timeout=600)), daemon=True).start()

    ctk.CTkButton(left, text="Android TV: Wireless Connect", width=240, command=lambda: log(run_cmd([ADB, "connect", f"{ip_entry.get().strip()}:5555"]))).pack(pady=3)
    ctk.CTkButton(left, text="Fire Tablet: Block OTA & Ads", width=240, command=debloat_fire).pack(pady=3)
    ctk.CTkButton(left, text="Install .APK App", width=240, command=lambda: pick_run("install", "APK", "*.apk")).pack(pady=3)
    ctk.CTkButton(left, text="ADB Sideload Recovery .ZIP", width=240, command=lambda: pick_run("sideload", "ZIP", "*.zip")).pack(pady=3)

    # Right: Live Interactive Package Debloater
    right = ctk.CTkFrame(main)
    right.pack(side="left", fill="both", expand=True, pady=4)

    top_bar = ctk.CTkFrame(right, fg_color="transparent")
    top_bar.pack(fill="x", padx=10, pady=(8, 4))

    search_var = ctk.StringVar()
    search_entry = ctk.CTkEntry(top_bar, textvariable=search_var, placeholder_text="Search installed packages (e.g. facebook, bixby, miui, amazon)...", width=360)
    search_entry.pack(side="left", padx=(0, 8))

    all_packages = []
    pkg_scroll = ctk.CTkScrollableFrame(right, corner_radius=8)
    pkg_scroll.pack(fill="both", expand=True, padx=10, pady=(4, 8))

    def render_list(*_):
        for w in pkg_scroll.winfo_children():
            w.destroy()
        q = search_var.get().lower().strip()
        filtered = [p for p in all_packages if q in p.lower()][:80]
        for pkg in filtered:
            row = ctk.CTkFrame(pkg_scroll, fg_color=("#E8EAED", "#28292D"), corner_radius=6)
            row.pack(fill="x", pady=2, padx=2)
            ctk.CTkLabel(row, text=pkg, font=ctk.CTkFont(family="Consolas", size=11), anchor="w").pack(side="left", padx=8, pady=4)

            def do_uninstall(target=pkg):
                if confirm_action("Uninstall Package", f"Uninstalling '{target}' for user 0.", "Removing core system packages can cause bootloops.", log):
                    log(f"<ADB> {target}: {run_cmd([ADB, 'shell', 'pm', 'uninstall', '-k', '--user', '0', target])}")

            def do_restore(target=pkg):
                log(f"<ADB> Restore {target}: {run_cmd([ADB, 'shell', 'cmd', 'package', 'install-existing', target])}")

            ctk.CTkButton(row, text="Uninstall", width=72, height=24, fg_color="#DC2626", hover_color="#B91C1C", font=ctk.CTkFont(size=11, weight="bold"), command=do_uninstall).pack(side="right", padx=4, pady=3)
            ctk.CTkButton(row, text="Restore", width=65, height=24, fg_color="#4B5563", font=ctk.CTkFont(size=11), command=do_restore).pack(side="right", padx=2, pady=3)

    search_var.trace_add("write", render_list)

    def scan_packages():
        def task():
            log("<ADB> Scanning all installed packages on device...")
            out = run_cmd([ADB, "shell", "pm", "list", "packages"])
            pkgs = sorted(line.replace("package:", "").strip() for line in out.splitlines() if line.startswith("package:"))
            all_packages.clear()
            all_packages.extend(pkgs)
            log(f"<ADB> Loaded {len(pkgs)} packages! Type in search box to filter.")
            parent.after(0, render_list)
        threading.Thread(target=task, daemon=True).start()

    ctk.CTkButton(top_bar, text="Scan Device Apps", width=140, fg_color="#10B981", hover_color="#059669", font=ctk.CTkFont(weight="bold"), command=scan_packages).pack(side="left")
