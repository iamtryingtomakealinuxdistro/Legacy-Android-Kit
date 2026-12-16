import os, sys, threading, time, winsound
from tkinter import messagebox
import customtkinter as ctk
from core import get_device_telemetry, is_busy, run_cmd
from emulator import SIMULATED_STATES
from tabs.device_home import build_device_tab
from tabs.oem_flash import build_oem_tab
from tabs.soc_unbrick import build_soc_tab
from tabs.fire_tv_debloat import build_fire_tv_tab
from tabs.root_drivers import build_root_drivers_tab

ctk.set_appearance_mode("system")
ctk.set_default_color_theme("blue")

COLOR_LEGEND = [
    ("#10B981", "EMERALD GREEN — ADB Mode", "Android booted normally with USB Debugging enabled (shows Model, Android, VNDK, Build)."),
    ("#2563EB", "COBALT BLUE — Fastboot (Bootloader)", "Standard hardware bootloader mode for unlocking & flashing boot/recovery/radio."),
    ("#EC4899", "NEON MAGENTA — Fastbootd (Userspace)", "Userspace dynamic-partition fastbootd mode (Android 10+ super/system/product flashing)."),
    ("#DC2626", "CRIMSON RED — Qualcomm EDL 9008", "Emergency Snapdragon Sahara/Firehose 9008 unbrick mode (VID_05C6 & PID_9008)."),
    ("#EAB308", "GOLD YELLOW — MediaTek BROM Mode", "Low-level MediaTek BootROM mode for exploits, unbricking & bootloader unlock (PID_0003)."),
    ("#F97316", "TANGERINE ORANGE — MediaTek Preloader", "MediaTek Preloader VCOM handshake mode during early boot (PID_2000)."),
    ("#8B5CF6", "ELECTRIC PURPLE — Unisoc / Spreadtrum Mode", "SPD Download Mode ready for spd_dump CLI (VID_1782)."),
    ("#06B6D4", "SKY CYAN — Samsung Download Mode", "Samsung Odin Loke flashing protocol (VID_04E8)."),
    ("#65A30D", "LIME GREEN — HTC Fastboot / RUU Mode", "HTC bootloader or RUU firmware zip flashing mode (VID_0BB4)."),
    ("#4F46E5", "DEEP INDIGO — Xiaomi USB Mode", "Xiaomi / POCO / Redmi bootloader or diagnostic interface (VID_2717)."),
    ("#0D9488", "TEAL — Amazon Fire Tablet", "Amazon Fire OS / Kindle Fire ADB or Fastboot interface (VID_1949)."),
    ("#5F6368", "SLATE GREY — No Device Connected", "Waiting for a USB device or missing Windows USB drivers."),
]


THEMES = {
    "Material (System)": {
        "mode": "system",
        "bg": ("#EBEBEB", "#141414"),
        "card": ("#F1F3F4", "#1E1F22"),
        "tab_bg": ("#FFFFFF", "#1E1F22"),
        "tab_bar": ("#E8EAED", "#28292D"),
        "tab_sel": ("#1A73E8", "#8AB4F8"),
        "tab_hover": ("#1557B0", "#669DF6"),
        "tab_txt": ("#202124", "#E8EAED"),
        "console_bg": ("#FFFFFF", "#131314"),
        "console_txt": ("#202124", "#E8EAED"),
        "accent": ("#1A73E8", "#8AB4F8"),
    },
    "Dark Mode": {
        "mode": "dark",
        "bg": "#121212",
        "card": "#1E1F22",
        "tab_bg": "#1E1F22",
        "tab_bar": "#28292D",
        "tab_sel": "#8AB4F8",
        "tab_hover": "#669DF6",
        "tab_txt": "#E8EAED",
        "console_bg": "#0D0E10",
        "console_txt": "#E8EAED",
        "accent": "#8AB4F8",
    },
    "Light Mode": {
        "mode": "light",
        "bg": "#F4F6F8",
        "card": "#FFFFFF",
        "tab_bg": "#FFFFFF",
        "tab_bar": "#E8EAED",
        "tab_sel": "#1A73E8",
        "tab_hover": "#1557B0",
        "tab_txt": "#202124",
        "console_bg": "#F8FAFC",
        "console_txt": "#1E293B",
        "accent": "#1A73E8",
    },
    "Terminal Hacker": {
        "mode": "dark",
        "bg": "#090D0A",
        "card": "#101912",
        "tab_bg": "#101912",
        "tab_bar": "#162419",
        "tab_sel": "#10B981",
        "tab_hover": "#059669",
        "tab_txt": "#D1FAE5",
        "console_bg": "#050806",
        "console_txt": "#34D399",
        "accent": "#10B981",
    },
    "Cyber Cobalt": {
        "mode": "dark",
        "bg": "#0B1120",
        "card": "#131C31",
        "tab_bg": "#131C31",
        "tab_bar": "#1E293B",
        "tab_sel": "#0EA5E9",
        "tab_hover": "#0284C7",
        "tab_txt": "#F0F9FF",
        "console_bg": "#080D1A",
        "console_txt": "#7DD3FC",
        "accent": "#38BDF8",
    },
}

class LegacyAndroidKit(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Legacy Android Kit")
        self.geometry("1200x780")
        self.minsize(1024, 680)
        self.after(0, lambda: self.state("zoomed"))
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

        ico_path = os.path.join(getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__))), "app.ico")
        if os.path.exists(ico_path):
            self.iconbitmap(ico_path)

        self.sim_idx = -1
        self.last_banner = ""

        self.top_bar = ctk.CTkFrame(self, height=64, corner_radius=14, fg_color=("#F1F3F4", "#1E1F22"))
        top = self.top_bar
        top.pack(fill="x", padx=20, pady=(16, 8))

        ctk.CTkLabel(
            top,
            text="Legacy Android Kit",
            font=ctk.CTkFont(family="Segoe UI", size=22, weight="bold"),
            text_color=("#202124", "#E8EAED")
        ).pack(side="left", padx=20, pady=14)

        right_box = ctk.CTkFrame(top, fg_color="transparent")
        right_box.pack(side="right", padx=18, pady=12)

        self.help_btn = ctk.CTkButton(
            right_box,
            text="?",
            width=36,
            height=36,
            corner_radius=18,
            fg_color=("#E8EAED", "#2D2E32"),
            text_color=("#202124", "#E8EAED"),
            hover_color=("#DADCE0", "#3C4043"),
            font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"),
            command=self.show_help_guide
        )
        self.help_btn.pack(side="right", padx=(8, 0))

        self.theme_menu = ctk.CTkOptionMenu(
            right_box,
            values=list(THEMES.keys()),
            width=155,
            height=36,
            corner_radius=10,
            fg_color=("#E8EAED", "#2D2E32"),
            button_color=("#DADCE0", "#3C4043"),
            button_hover_color=("#CBD5E1", "#4B5563"),
            text_color=("#202124", "#E8EAED"),
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            command=self.apply_theme
        )
        self.theme_menu.set("Material (System)")
        self.theme_menu.pack(side="right", padx=(8, 0))

        self.sim_btn = ctk.CTkButton(
            right_box,
            text="Simulate Device",
            width=130,
            height=36,
            corner_radius=10,
            fg_color=("#E8EAED", "#2D2E32"),
            text_color=("#202124", "#E8EAED"),
            hover_color=("#DADCE0", "#3C4043"),
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            command=self.cycle_simulation
        )
        self.sim_btn.pack(side="right", padx=(8, 0))

        self.com_box = ctk.CTkLabel(
            right_box,
            text="  NO DEVICE CONNECTED  ",
            fg_color="#5F6368",
            text_color="#FFFFFF",
            corner_radius=10,
            height=36,
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold")
        )
        self.com_box.pack(side="right")

        self.tabs = ctk.CTkTabview(
            self,
            corner_radius=14,
            fg_color=("#FFFFFF", "#1E1F22"),
            segmented_button_fg_color=("#E8EAED", "#28292D"),
            segmented_button_selected_color=("#1A73E8", "#8AB4F8"),
            segmented_button_selected_hover_color=("#1557B0", "#669DF6"),
            text_color=("#202124", "#E8EAED")
        )
        self.tabs.pack(fill="both", expand=True, padx=20, pady=6)

        t_dev = self.tabs.add("Device")
        t2 = self.tabs.add("Xiaomi / Pixel / HTC / Moto")
        t3 = self.tabs.add("Unisoc / MTK / EDL")
        t4 = self.tabs.add("Fire Tablet / TV / Debloat")
        t5 = self.tabs.add("Root Checker & Drivers")
        self.tabs.set("Device")

        self.console_card = ctk.CTkFrame(self, corner_radius=12, fg_color=("#F1F3F4", "#1E1F22"))
        console_card = self.console_card
        console_card.pack(fill="x", padx=20, pady=(6, 4))

        ctk.CTkLabel(
            console_card,
            text="LIVE EXECUTION CONSOLE",
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            text_color=("#5F6368", "#9AA0A6")
        ).pack(anchor="w", padx=14, pady=(6, 0))

        self.log_box = ctk.CTkTextbox(
            console_card,
            height=150,
            corner_radius=8,
            fg_color=("#FFFFFF", "#131314"),
            text_color=("#202124", "#E8EAED"),
            font=ctk.CTkFont(family="Consolas", size=12),
            state="disabled"
        )
        self.log_box.pack(fill="x", padx=12, pady=(4, 10))

        footer = ctk.CTkFrame(self, fg_color="transparent", height=24)
        footer.pack(fill="x", padx=24, pady=(0, 8))

        ctk.CTkLabel(
            footer,
            text="Made with AI  •  Legacy Android Kit",
            font=ctk.CTkFont(family="Segoe UI", size=11, slant="italic"),
            text_color=("#5F6368", "#9AA0A6")
        ).pack(side="left")

        self.update_device_card = build_device_tab(t_dev, self.log)
        build_oem_tab(t2, self.log)
        build_soc_tab(t3, self.log)
        build_fire_tv_tab(t4, self.log)
        build_root_drivers_tab(t5, self.log)

        self.log("<SYS> Legacy Android Kit ready. Connect any device in ADB, Fastboot, Fastbootd, or Download Mode.")
        threading.Thread(target=self.watcher, daemon=True).start()

    def apply_theme(self, name):
        t = THEMES.get(name)
        if not t:
            return
        ctk.set_appearance_mode(t["mode"])
        self.configure(fg_color=t["bg"])
        self.top_bar.configure(fg_color=t["card"])
        self.console_card.configure(fg_color=t["card"])
        self.tabs.configure(
            fg_color=t["tab_bg"],
            segmented_button_fg_color=t["tab_bar"],
            segmented_button_selected_color=t["tab_sel"],
            segmented_button_selected_hover_color=t["tab_hover"],
            text_color=t["tab_txt"]
        )
        self.log_box.configure(fg_color=t["console_bg"], text_color=t["console_txt"])
        self.log(f"<UI> Switched theme to: {name}")

    def cycle_simulation(self):
        self.sim_idx += 1
        if self.sim_idx >= len(SIMULATED_STATES):
            self.sim_idx = -1
            self.last_banner = ""
            self.sim_btn.configure(text="Simulate Device", fg_color=("#E8EAED", "#2D2E32"), text_color=("#202124", "#E8EAED"))
            self.log("<EMU> Hardware simulation OFF — switched back to live USB detection.")
            return
        info = SIMULATED_STATES[self.sim_idx]
        self.sim_btn.configure(text=f"Sim ({self.sim_idx+1}/{len(SIMULATED_STATES)}) -> Next", fg_color="#8B5CF6", text_color="#FFFFFF")
        self.com_box.configure(text=f"  {info['banner']}  ", fg_color=info["color"])
        self.update_device_card(info)
        self.log(f"<EMU> Simulated state: {info['headline']}")

    def on_closing(self):
        procs = run_cmd(["tasklist"]).lower()
        active_proc = any(x in procs for x in ["fastboot.exe", "spd_dump.exe"])
        if is_busy() or active_proc:
            winsound.MessageBeep(winsound.MB_ICONASTERISK)
            if not messagebox.askyesno(
                "Are you sure you want to leave?",
                "ARE YOU SURE YOU WANT TO LEAVE?\n\n"
                "WHAT IS HAPPENING:\n"
                "An important flashing, sideloading, or download operation is currently active.\n\n"
                "WHY THIS IS RISKY:\n"
                "Closing Legacy Android Kit right now can interrupt the USB transfer and leave your device soft-bricked.\n\n"
                "Click YES to force quit anyway, or NO to stay.",
                icon="warning"
            ):
                return
        self.destroy()

    def show_help_guide(self):
        win = ctk.CTkToplevel(self)
        win.title("Legacy Android Kit — Help & Color Guide")
        win.geometry("680x580")
        win.resizable(False, False)
        win.attributes("-topmost", True)

        guide_tabs = ctk.CTkTabview(win, corner_radius=12)
        guide_tabs.pack(fill="both", expand=True, padx=16, pady=14)

        p1 = guide_tabs.add("Page 1: USB Color Codes")
        p2 = guide_tabs.add("Page 2: FAQ & Samsung Info")
        p3 = guide_tabs.add("Page 3: Enable USB Debugging")

        scroll = ctk.CTkScrollableFrame(p1, corner_radius=10)
        scroll.pack(fill="both", expand=True, padx=6, pady=6)

        for hex_col, title, desc in COLOR_LEGEND:
            row = ctk.CTkFrame(scroll, corner_radius=10, fg_color=("#F1F3F4", "#1E1F22"))
            row.pack(fill="x", padx=6, pady=4)

            badge = ctk.CTkLabel(row, text="     ", fg_color=hex_col, corner_radius=8, width=38, height=28)
            badge.pack(side="left", padx=10, pady=8)

            txt_box = ctk.CTkFrame(row, fg_color="transparent")
            txt_box.pack(side="left", fill="x", expand=True, padx=4, pady=6)
            ctk.CTkLabel(txt_box, text=title, font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"), anchor="w").pack(fill="x")
            ctk.CTkLabel(txt_box, text=desc, font=ctk.CTkFont(family="Segoe UI", size=11), text_color=("#5F6368", "#9AA0A6"), anchor="w").pack(fill="x")

        faq_card = ctk.CTkFrame(p2, corner_radius=12, fg_color=("#F1F3F4", "#1E1F22"))
        faq_card.pack(fill="both", expand=True, padx=10, pady=10)

        ctk.CTkLabel(
            faq_card,
            text="Why is there no Samsung tab?",
            font=ctk.CTkFont(family="Segoe UI", size=18, weight="bold"),
            text_color=("#06B6D4", "#38BDF8")
        ).pack(anchor="w", padx=20, pady=(18, 10))

        ctk.CTkLabel(
            faq_card,
            text=(
                "The Samsung tab was originally intended specifically for Odin / Download Mode "
                "flashing. Because Samsung uses a proprietary Loke protocol instead of Fastboot—and "
                "official Samsung Odin3 already handles BL, AP, CP, and CSC packages natively on "
                "Windows—a dedicated Odin flashing tab is unnecessary.\n\n"
                "• Other Samsung Features Still Work: You can still use the Device tab to inspect "
                "your Galaxy phone, reboot into Download Mode, and use the Debloat tab to remove "
                "Samsung bloatware via ADB.\n\n"
                "• Live Detection Still Works: Connecting a Samsung device in Download Mode will "
                "still turn the status bar Sky Cyan and display SAMSUNG DOWNLOAD MODE CONNECTED."
            ),
            wraplength=540,
            justify="left",
            anchor="w",
            font=ctk.CTkFont(family="Segoe UI", size=13),
            text_color=("#202124", "#E8EAED")
        ).pack(anchor="w", padx=20, pady=6)

        adb_card = ctk.CTkScrollableFrame(p3, corner_radius=12, fg_color=("#F1F3F4", "#1E1F22"))
        adb_card.pack(fill="both", expand=True, padx=10, pady=10)

        ctk.CTkLabel(
            adb_card,
            text="How to Enable USB Debugging (ADB)",
            font=ctk.CTkFont(family="Segoe UI", size=18, weight="bold"),
            text_color=("#10B981", "#34D399")
        ).pack(anchor="w", padx=18, pady=(14, 8))

        ctk.CTkLabel(
            adb_card,
            text=(
                "1. Unlock Developer Options:\n"
                "• Stock Android / Pixel / Motorola: Open Settings -> About phone -> tap Build number 7 times.\n"
                "• Samsung Galaxy (One UI): Open Settings -> About phone -> Software information -> tap Build number 7 times.\n"
                "• Xiaomi / Redmi / POCO: Open Settings -> About phone -> tap OS version / MIUI version 7 times.\n\n"
                "2. Turn On USB Debugging:\n"
                "• Go back to Settings -> System -> Developer options (on Samsung/Xiaomi, Developer options is at the bottom of Settings or inside Additional settings).\n"
                "• Scroll down and toggle ON USB debugging.\n\n"
                "3. Authorize Your PC:\n"
                "• Plug your phone into your PC via USB.\n"
                "• Unlock your phone screen and tap Allow when the \"Allow USB debugging?\" prompt appears (check \"Always allow from this computer\")."
            ),
            wraplength=540,
            justify="left",
            anchor="w",
            font=ctk.CTkFont(family="Segoe UI", size=13),
            text_color=("#202124", "#E8EAED")
        ).pack(anchor="w", padx=18, pady=6)

    def log(self, msg):
        self.log_box.configure(state="normal")
        self.log_box.insert("end", f"{msg}\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    def watcher(self):
        while True:
            if self.sim_idx != -1:
                time.sleep(1)
                continue
            info = get_device_telemetry()
            if info["banner"] != self.last_banner:
                self.last_banner = info["banner"]
                self.after(0, lambda i=info: (
                    self.com_box.configure(text=f"  {i['banner']}  ", fg_color=i["color"]),
                    self.update_device_card(i)
                ))
            time.sleep(2)

if __name__ == "__main__":
    app = LegacyAndroidKit()
    app.mainloop()
