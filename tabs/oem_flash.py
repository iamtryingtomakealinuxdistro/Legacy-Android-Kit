import os, threading
from tkinter import filedialog
import customtkinter as ctk
from core import FASTBOOT, run_cmd, confirm_action

def build_oem_tab(parent, log):
    grid = ctk.CTkFrame(parent, fg_color="transparent")
    grid.pack(fill="both", expand=True, padx=10, pady=8)

    c1 = ctk.CTkFrame(grid)
    c1.grid(row=0, column=0, padx=6, pady=4, sticky="nsew")
    ctk.CTkLabel(c1, text="Xiaomi / POCO & Google Pixel", font=ctk.CTkFont(weight="bold")).pack(pady=(8, 6))

    def xiaomi_edl():
        if confirm_action("Xiaomi Fastboot -> EDL", "Rebooting Xiaomi device from Fastboot into Qualcomm EDL 9008 mode.", "EDL mode puts the phone into a black-screen emergency state requiring an authorized programmer or battery pull to exit.", log):
            log(run_cmd([FASTBOOT, "oem", "edl"]))

    def pixel_zip():
        z = filedialog.askopenfilename(title="Select Pixel image-*.zip", filetypes=[("Zip Firmware", "*.zip")])
        if z and confirm_action("Pixel Factory Wipe & Flash", f"Flashing full factory firmware '{os.path.basename(z)}' with '-w' (Wipe Data).", "The '-w' flag will permanently erase all photos, apps, and user data on your Pixel and overwrite all system partitions.", log):
            threading.Thread(target=lambda: log(run_cmd([FASTBOOT, "-w", "update", z], timeout=600)), daemon=True).start()

    def switch_slot(slot):
        if confirm_action(f"Switch Active Slot to _{slot.upper()}", f"Changing the active A/B boot slot to '_{slot}'.", "Switching to an unbootable or empty slot can cause a bootloop until switched back via Fastboot.", log):
            log(run_cmd([FASTBOOT, f"--set-active={slot}"]))

    ctk.CTkButton(c1, text="Xiaomi: Check Anti-Rollback (ARB)", width=250, command=lambda: threading.Thread(target=lambda: log(run_cmd([FASTBOOT, "getvar", "anti"]) or "<MI> No Fastboot device."), daemon=True).start()).pack(pady=4, padx=10)
    ctk.CTkButton(c1, text="Xiaomi: Reboot Fastboot -> EDL", width=250, command=xiaomi_edl).pack(pady=4, padx=10)
    ctk.CTkButton(c1, text="Pixel: Flash Factory image-*.zip", width=250, command=pixel_zip).pack(pady=4, padx=10)

    s_row = ctk.CTkFrame(c1, fg_color="transparent")
    s_row.pack(pady=4)
    ctk.CTkButton(s_row, text="Set Slot A", width=120, command=lambda: switch_slot("a")).pack(side="left", padx=4)
    ctk.CTkButton(s_row, text="Set Slot B", width=120, command=lambda: switch_slot("b")).pack(side="left", padx=4)

    c2 = ctk.CTkFrame(grid)
    c2.grid(row=0, column=1, padx=6, pady=4, sticky="nsew")
    ctk.CTkLabel(c2, text="HTC, Motorola & Custom Recovery", font=ctk.CTkFont(weight="bold")).pack(pady=(8, 6))

    def htc_ruu():
        ruu = filedialog.askopenfilename(title="Select HTC RUU .zip", filetypes=[("HTC RUU", "*.zip")])
        if ruu and confirm_action("HTC RUU Firmware Flash", f"Rebooting HTC device into RUU mode and flashing '{os.path.basename(ruu)}'.", "RUU flashing overwrites bootloader, radio, and system partitions and wipes user data. Do not unplug USB.", log):
            threading.Thread(target=lambda: (run_cmd([FASTBOOT, "oem", "rebootRUU"]), log(run_cmd([FASTBOOT, "flash", "zip", ruu]))), daemon=True).start()

    def moto_unlock():
        out = run_cmd([FASTBOOT, "oem", "get_unlock_data"])
        clean = "".join(l.replace("(bootloader)", "").strip() for l in out.splitlines() if "(bootloader)" in l)
        if clean:
            parent.clipboard_clear()
            parent.clipboard_append(clean)
            log(f"<MOTO> Clean Unlock String Copied:\n{clean}")
        else:
            log(out or "<MOTO> Connect device in Fastboot mode.")

    def flash_img(part):
        img = filedialog.askopenfilename(title=f"Select {part}.img", filetypes=[("Image File", "*.img")])
        if img and confirm_action(f"Flash {part}.img", f"Writing '{os.path.basename(img)}' directly to the '{part}' partition.", f"Flashing a corrupted or mismatched {part}.img can prevent Android from booting.", log):
            threading.Thread(target=lambda: log(run_cmd([FASTBOOT, "flash", part, img])), daemon=True).start()

    ctk.CTkButton(c2, text="HTC: Read CID / MID / Getvar", width=250, command=lambda: threading.Thread(target=lambda: log(run_cmd([FASTBOOT, "oem", "readcid"]) + "\n" + run_cmd([FASTBOOT, "getvar", "all"])), daemon=True).start()).pack(pady=4, padx=10)
    ctk.CTkButton(c2, text="HTC: Flash RUU Firmware (.zip)", width=250, command=htc_ruu).pack(pady=4, padx=10)
    ctk.CTkButton(c2, text="Moto: Clean & Copy Unlock String", width=250, command=moto_unlock).pack(pady=4, padx=10)

    i_row = ctk.CTkFrame(c2, fg_color="transparent")
    i_row.pack(pady=4)
    ctk.CTkButton(i_row, text="Flash boot.img", width=120, command=lambda: flash_img("boot")).pack(side="left", padx=4)
    ctk.CTkButton(i_row, text="Flash recovery", width=120, command=lambda: flash_img("recovery")).pack(side="left", padx=4)

    grid.columnconfigure((0, 1), weight=1)
