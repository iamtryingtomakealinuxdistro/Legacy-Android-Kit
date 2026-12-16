import os
import customtkinter as ctk
from core import ADB, DRIVERS_DIR, run_cmd

def build_root_drivers_tab(parent, log):
    def check_root():
        log("<ROOT> Running Full Root, Magisk, KernelSU & Bootloader Audit...")
        model = run_cmd([ADB, "shell", "getprop ro.product.model"])
        ver = run_cmd([ADB, "shell", "getprop ro.build.version.release"])
        su = run_cmd([ADB, "shell", "which su"])
        bl = run_cmd([ADB, "shell", "getprop ro.boot.verifiedbootstate"])
        magisk = run_cmd([ADB, "shell", "pm list packages com.topjohnwu.magisk"])
        ksu = run_cmd([ADB, "shell", "ls /data/adb/ksu"])
        log(f"Device: {model or 'N/A'} | Android {ver or 'N/A'}")
        log(f"SU Binary: {'FOUND (' + su + ')' if '/su' in su else 'Not Found'}")
        log(f"Magisk: {'Installed' if 'magisk' in magisk else 'Not Found'} | KernelSU: {'Detected' if 'No such' not in ksu and ksu else 'Not Found'}")
        log(f"Verified Boot State: {bl or 'Unknown'} (orange = unlocked, green = locked)")

    ctk.CTkButton(parent, text="Run Full Root, Magisk & KernelSU Scan", width=340, fg_color="#10B981", hover_color="#059669", font=ctk.CTkFont(weight="bold"), command=check_root).pack(pady=(14, 8))
    ctk.CTkButton(parent, text="1-Click Install All Bundled USB Drivers", width=340, command=lambda: log(run_cmd(["pnputil.exe", "/add-driver", os.path.join(DRIVERS_DIR, "*.inf"), "/install"]))).pack(pady=6)

    r_row = ctk.CTkFrame(parent, fg_color="transparent")
    r_row.pack(pady=14)
    for idx, (lbl, mode) in enumerate([("Reboot System", ""), ("Download Mode", "download"), ("Bootloader / Fastboot", "bootloader"), ("Recovery / Sideload", "recovery")]):
        ctk.CTkButton(r_row, text=lbl, width=155, command=lambda m=mode: log(run_cmd([ADB, "reboot"] + ([m] if m else [])) or f"<ADB> Reboot -> {lbl}")).grid(row=0, column=idx, padx=5)
