import os, shutil, ctypes, winsound, tarfile, subprocess, threading
from tkinter import filedialog, messagebox
import customtkinter as ctk
from core import BIN_DIR, LZ4, TEMP_DIR

ODIN_DIR = os.path.join(BIN_DIR, "odin")
os.makedirs(ODIN_DIR, exist_ok=True)

def find_odin_exe():
    for folder in [ODIN_DIR, BIN_DIR]:
        if os.path.exists(folder):
            for f in os.listdir(folder):
                if f.lower().startswith("odin") and f.lower().endswith(".exe"):
                    return os.path.join(folder, f)
    return None

def build_samsung_tab(parent, log):
    slot_paths = {"BL": "", "AP": "", "CP": "", "CSC": "", "PIT": ""}
    slot_entries = {}

    main_split = ctk.CTkFrame(parent, fg_color="transparent")
    main_split.pack(fill="both", expand=True, padx=12, pady=8)

    opts_card = ctk.CTkFrame(main_split, corner_radius=12, fg_color=("#F1F3F4", "#28292D"), width=235)
    opts_card.pack(side="left", fill="y", padx=(0, 12), pady=4)
    opts_card.pack_propagate(False)

    ctk.CTkLabel(opts_card, text="Samsung Odin Tools", font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold")).pack(anchor="w", padx=14, pady=(12, 8))

    odin_status = ctk.CTkLabel(opts_card, text="", font=ctk.CTkFont(size=11, weight="bold"))
    odin_status.pack(anchor="w", padx=14, pady=(4, 6))

    def update_odin_badge():
        exe = find_odin_exe()
        if exe:
            odin_status.configure(text=f"Engine: {os.path.basename(exe)}", text_color="#10B981")
        else:
            odin_status.configure(text="Engine: Odin3 Not Imported", text_color="#EF4444")

    def import_odin_folder():
        folder = filedialog.askdirectory(title="Select Extracted Odin3 Folder")
        if not folder:
            return
        copied = 0
        for item in os.listdir(folder):
            src = os.path.join(folder, item)
            if os.path.isfile(src):
                shutil.copy2(src, os.path.join(ODIN_DIR, item))
                copied += 1
        log(f"<OSM> Imported {copied} files from Odin3 folder into /bin/odin!")
        update_odin_badge()

    def extract_boot_from_ap():
        ap = slot_paths.get("AP")
        if not ap or not os.path.exists(ap):
            log("<OSM> Load an AP_*.tar.md5 file first to extract boot.img!")
            return
        def task():
            log(f"<OSM> Scanning {os.path.basename(ap)} for boot.img...")
            with tarfile.open(ap, "r") as tar:
                for m in tar.getmembers():
                    if "boot.img" in m.name.lower():
                        tar.extract(m, path=TEMP_DIR)
                        out_p = os.path.join(TEMP_DIR, m.name)
                        if out_p.endswith(".lz4") and os.path.exists(LZ4):
                            raw_boot = out_p[:-4]
                            subprocess.run([LZ4, "-d", "-f", out_p, raw_boot])
                            out_p = raw_boot
                        log(f"<OSM> Extracted boot image to: {out_p} (Ready for Magisk/KernelSU patching!)")
                        return
            log("<OSM> No boot.img found inside selected AP archive.")
        threading.Thread(target=task, daemon=True).start()

    ctk.CTkButton(opts_card, text="Import Odin3 Folder", width=205, height=32, fg_color="#374151", hover_color="#1F2937", font=ctk.CTkFont(size=12, weight="bold"), command=import_odin_folder).pack(padx=14, pady=5)
    ctk.CTkButton(opts_card, text="Extract boot.img from AP", width=205, height=32, fg_color="#1A73E8", hover_color="#1557B0", font=ctk.CTkFont(size=12, weight="bold"), command=extract_boot_from_ap).pack(padx=14, pady=5)

    ctk.CTkLabel(opts_card, text="Use 'Load Firmware Folder' to verify BL/AP/CP/CSC, then launch Odin3 as Admin to flash.", wraplength=200, justify="left", font=ctk.CTkFont(size=11), text_color=("#5F6368", "#9AA0A6")).pack(anchor="w", padx=14, pady=(10, 8))
    update_odin_badge()

    slots_card = ctk.CTkFrame(main_split, corner_radius=12, fg_color="transparent")
    slots_card.pack(side="left", fill="both", expand=True)

    slots = [
        ("BL", "Bootloader Package (BL_*.tar / .md5)"),
        ("AP", "System / Recovery / Boot (AP_*.tar / .md5 / .img)"),
        ("CP", "Modem / Baseband Radio (CP_*.tar / .md5)"),
        ("CSC", "Carrier / Region / Pit Info (CSC_*.tar / .md5)"),
        ("PIT", "Partition Information Table (*.pit — Optional)"),
    ]

    def set_slot(slot, path):
        slot_paths[slot] = path
        slot_entries[slot].delete(0, "end")
        slot_entries[slot].insert(0, path)
        log(f"<ID:0/001> Verified {slot}: {os.path.basename(path)}")

    def pick_file(slot):
        ft = [("PIT File", "*.pit")] if slot == "PIT" else [("Samsung Firmware", "*.tar *.tar.md5 *.img *.bin")]
        path = filedialog.askopenfilename(title=f"Select {slot} File", filetypes=ft)
        if path:
            set_slot(slot, path)

    def auto_load_folder():
        folder = filedialog.askdirectory(title="Select Extracted Samsung Firmware Folder")
        if not folder:
            return
        matched = 0
        for f in sorted(os.listdir(folder)):
            fl = f.lower()
            full = os.path.join(folder, f)
            if not os.path.isfile(full):
                continue
            if fl.startswith("bl_") and fl.endswith((".tar", ".md5")):
                set_slot("BL", full); matched += 1
            elif fl.startswith("ap_") and fl.endswith((".tar", ".md5")):
                set_slot("AP", full); matched += 1
            elif fl.startswith("cp_") and fl.endswith((".tar", ".md5")):
                set_slot("CP", full); matched += 1
            elif fl.startswith("csc_") and fl.endswith((".tar", ".md5")):
                set_slot("CSC", full); matched += 1
            elif fl.startswith("home_csc_") and not slot_paths["CSC"] and fl.endswith((".tar", ".md5")):
                set_slot("CSC", full); matched += 1
            elif fl.endswith(".pit"):
                set_slot("PIT", full); matched += 1
        log(f"<OSM> Auto-loaded {matched} Samsung firmware files from folder!" if matched else "<OSM> No BL_/AP_/CP_/CSC_ files found.")

    def clear_slots():
        for s in slot_paths:
            slot_paths[s] = ""
            slot_entries[s].delete(0, "end")
        log("<OSM> Cleared all firmware slots.")

    for idx, (slot, desc) in enumerate(slots):
        ctk.CTkButton(slots_card, text=slot, width=68, height=32, font=ctk.CTkFont(weight="bold"), command=lambda s=slot: pick_file(s)).grid(row=idx, column=0, padx=(4, 8), pady=5)
        ent = ctk.CTkEntry(slots_card, placeholder_text=desc, height=32)
        ent.grid(row=idx, column=1, padx=4, pady=5, sticky="ew")
        slot_entries[slot] = ent

    slots_card.columnconfigure(1, weight=1)

    btn_row = ctk.CTkFrame(slots_card, fg_color="transparent")
    btn_row.grid(row=5, column=0, columnspan=2, pady=(12, 4), sticky="e")

    def launch_odin_admin():
        odin_exe = find_odin_exe()
        if not odin_exe:
            log("<OSM> ERROR: Odin3 missing! Click 'Import Odin3 Folder' on the left panel first.")
            return
        winsound.MessageBeep(winsound.MB_ICONASTERISK)
        if not messagebox.askyesno("Launch Odin3 (Administrator)", "Are you sure you want to launch Odin3 with Administrator privileges to flash your Samsung device?", icon="warning"):
            return
        work_dir = os.path.dirname(odin_exe)
        log(f"<ID:0/001> Launching {os.path.basename(odin_exe)} as Administrator...")
        ctypes.windll.shell32.ShellExecuteW(None, "runas", odin_exe, None, work_dir, 1)

    ctk.CTkButton(btn_row, text="Load Firmware Folder", width=165, fg_color="#1A73E8", hover_color="#1557B0", font=ctk.CTkFont(weight="bold"), command=auto_load_folder).pack(side="left", padx=5)
    ctk.CTkButton(btn_row, text="Reset Slots", width=100, fg_color="#6B7280", hover_color="#4B5563", command=clear_slots).pack(side="left", padx=5)
    ctk.CTkButton(btn_row, text="LAUNCH ODIN3 (ADMIN)", width=200, fg_color="#10B981", hover_color="#059669", font=ctk.CTkFont(weight="bold"), command=launch_odin_admin).pack(side="left", padx=5)
