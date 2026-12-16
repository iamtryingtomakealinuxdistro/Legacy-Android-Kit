import os, threading
from tkinter import filedialog
import customtkinter as ctk
from core import SPD_DUMP, BIN_DIR, run_cmd, confirm_action

def build_soc_tab(parent, log):
    grid = ctk.CTkFrame(parent, fg_color="transparent")
    grid.pack(fill="both", expand=True, padx=10, pady=8)

    c1 = ctk.CTkFrame(grid)
    c1.grid(row=0, column=0, padx=5, pady=4, sticky="nsew")
    ctk.CTkLabel(c1, text="Unisoc / Spreadtrum (spd_dump CLI)", font=ctk.CTkFont(weight="bold")).pack(pady=(8, 6))

    def spd_pac():
        pac = filedialog.askopenfilename(title="Select Unisoc .pac Firmware", filetypes=[("Unisoc PAC", "*.pac")])
        if pac and confirm_action("Load Unisoc .PAC Firmware", f"Queueing '{os.path.basename(pac)}' for Spreadtrum Download Mode.", "Flashing a .PAC firmware package will overwrite partitions and erase user data on your Unisoc device.", log):
            log(f"<SPD> Loaded PAC: {os.path.basename(pac)} — Ready for FDL1/FDL2 CLI flash.")

    def spd_wait_connect():
        if not os.path.exists(SPD_DUMP):
            log("<SPD> ERROR: spd_dump.exe missing from internal /bin!")
            return
        log("<SPD> Hold Vol-Down & plug USB cable (waiting up to 30s for VID_1782)...")
        threading.Thread(target=lambda: log(run_cmd([SPD_DUMP, "--wait", "30", "help"], timeout=35)), daemon=True).start()

    ctk.CTkButton(c1, text="Unisoc CLI: Load .PAC Firmware", width=240, command=spd_pac).pack(pady=5, padx=8)
    ctk.CTkButton(c1, text="Unisoc CLI: Wait for Device & Help", width=240, command=spd_wait_connect).pack(pady=5, padx=8)

    c2 = ctk.CTkFrame(grid)
    c2.grid(row=0, column=1, padx=5, pady=4, sticky="nsew")
    ctk.CTkLabel(c2, text="MediaTek BROM & Qualcomm 9008", font=ctk.CTkFont(weight="bold")).pack(pady=(8, 6))

    def mtk_unlock():
        if confirm_action("MediaTek BROM Bootloader Unlock", "Exploiting MediaTek BROM mode to unlock the bootloader ('seccfg unlock').", "Unlocking the bootloader triggers a mandatory factory reset (erasing all data) and disables Verified Boot.", log):
            mtk_bin = os.path.join(BIN_DIR, "mtk.exe")
            log("<MTK> Hold Vol+ & Vol- while plugging USB for BROM...")
            threading.Thread(target=lambda: log(run_cmd([mtk_bin, "da", "seccfg", "unlock"], timeout=60) if os.path.exists(mtk_bin) else "<MTK> mtk.exe not bundled in /bin."), daemon=True).start()

    def edl_prog():
        fh = filedialog.askopenfilename(title="Select Qualcomm Firehose (.elf / .mbn)", filetypes=[("Firehose", "*.elf *.mbn")])
        if fh and confirm_action("Qualcomm EDL 9008 Firehose", f"Sending programmer '{os.path.basename(fh)}' to Snapdragon 9008 interface.", "Sending the wrong Firehose programmer for your SoC can hang the 9008 state until you disconnect the battery.", log):
            edl_bin = os.path.join(BIN_DIR, "edl.exe")
            threading.Thread(target=lambda: log(run_cmd([edl_bin, f"--loader={fh}", "printgpt"], timeout=60) if os.path.exists(edl_bin) else "<EDL> edl.exe not bundled in /bin."), daemon=True).start()

    ctk.CTkButton(c2, text="MTK: BROM Bootloader Unlock", width=230, command=mtk_unlock).pack(pady=5, padx=8)
    ctk.CTkButton(c2, text="QCom 9008: Load Firehose & GPT", width=230, command=edl_prog).pack(pady=5, padx=8)

    grid.columnconfigure((0, 1), weight=1)
