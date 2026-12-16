import customtkinter as ctk
from core import ADB, FASTBOOT, run_cmd

def build_device_tab(parent, log):
    # Big Color-Coded Connection Hero Banner
    hero = ctk.CTkFrame(parent, corner_radius=14, fg_color="#5F6368", height=64)
    hero.pack(fill="x", padx=20, pady=(16, 12))

    headline_lbl = ctk.CTkLabel(
        hero,
        text="NO DEVICE CONNECTED",
        font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"),
        text_color="#FFFFFF"
    )
    headline_lbl.pack(pady=16)

    # 2x3 Material Telemetry Spec Grid
    grid = ctk.CTkFrame(parent, fg_color="transparent")
    grid.pack(fill="x", padx=20, pady=4)

    fields = [
        ("model", "Device Model / Codename"),
        ("android", "Android / Mode"),
        ("vndk", "VNDK Version"),
        ("build", "Build Number"),
        ("serial", "USB Serial / VID-PID"),
        ("bootloader", "Bootloader / Verified State"),
    ]
    value_labels = {}

    for idx, (key, title) in enumerate(fields):
        r, c = divmod(idx, 3)
        card = ctk.CTkFrame(grid, corner_radius=12, fg_color=("#F1F3F4", "#28292D"))
        card.grid(row=r, column=c, padx=8, pady=8, sticky="nsew")

        ctk.CTkLabel(
            card, text=title.upper(),
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            text_color=("#5F6368", "#9AA0A6")
        ).pack(anchor="w", padx=14, pady=(10, 2))

        val = ctk.CTkLabel(
            card, text="—",
            font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"),
            text_color=("#202124", "#E8EAED")
        )
        val.pack(anchor="w", padx=14, pady=(0, 12))
        value_labels[key] = val

    grid.columnconfigure((0, 1, 2), weight=1)

    # Quick Hardware Mode Switcher Bar
    quick_bar = ctk.CTkFrame(parent, fg_color="transparent")
    quick_bar.pack(pady=(10, 6))

    actions = [
        ("Reboot System", lambda: run_cmd([ADB, "reboot"]) or run_cmd([FASTBOOT, "reboot"])),
        ("Reboot -> Fastboot", lambda: run_cmd([ADB, "reboot", "bootloader"]) or run_cmd([FASTBOOT, "reboot-bootloader"])),
        ("Reboot -> Fastbootd", lambda: run_cmd([ADB, "reboot", "fastboot"]) or run_cmd([FASTBOOT, "reboot", "fastboot"])),
        ("Reboot -> Recovery", lambda: run_cmd([ADB, "reboot", "recovery"]) or run_cmd([FASTBOOT, "reboot", "recovery"])),
        ("Reboot -> Download", lambda: run_cmd([ADB, "reboot", "download"])),
    ]
    for lbl, fn in actions:
        ctk.CTkButton(
            quick_bar, text=lbl, width=148, height=34, corner_radius=8,
            fg_color=("#E8EAED", "#2D2E32"), text_color=("#202124", "#E8EAED"),
            hover_color=("#DADCE0", "#3C4043"),
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            command=lambda f=fn, l=lbl: log(f"<DEV> {l}: {f() or 'Command sent.'}")
        ).pack(side="left", padx=5)

    def update_card(info):
        hero.configure(fg_color=info["color"])
        headline_lbl.configure(text=info["headline"])
        for k, lbl in value_labels.items():
            lbl.configure(text=info[k])

    return update_card
