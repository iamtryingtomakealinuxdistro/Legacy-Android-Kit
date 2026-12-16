import os, sys, subprocess, shutil, winsound, tempfile
from tkinter import messagebox

MEIPASS_DIR = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
WORK_DIR = os.path.join(os.environ.get("LOCALAPPDATA", tempfile.gettempdir()), "LegacyAndroidKit")

BIN_DIR = os.path.join(WORK_DIR, "bin")
DRIVERS_DIR = os.path.join(WORK_DIR, "drivers")
TEMP_DIR = os.path.join(WORK_DIR, "temp")
os.makedirs(BIN_DIR, exist_ok=True)
os.makedirs(DRIVERS_DIR, exist_ok=True)
os.makedirs(TEMP_DIR, exist_ok=True)

bundled_bin = os.path.join(MEIPASS_DIR, "bin")
if os.path.exists(bundled_bin) and os.path.abspath(bundled_bin) != os.path.abspath(BIN_DIR):
    for f in os.listdir(bundled_bin):
        dst = os.path.join(BIN_DIR, f)
        if not os.path.exists(dst):
            shutil.copy2(os.path.join(bundled_bin, f), dst)

ADB = os.path.join(BIN_DIR, "adb.exe")
FASTBOOT = os.path.join(BIN_DIR, "fastboot.exe")
HEIMDALL = os.path.join(BIN_DIR, "heimdall.exe")
SPD_DUMP = os.path.join(BIN_DIR, "spd_dump.exe")
SFD_TOOL = os.path.join(BIN_DIR, "sfd_tool.exe")
LZ4 = os.path.join(BIN_DIR, "lz4.exe")

# Exact Hardware VID/PIDs (No broad VID_04E8 that falsely catches MTP/ADB)
USB_MODES = [
    ("VID_05C6&PID_9008", "QUALCOMM EDL 9008 CONNECTED", "#DC2626"),
    ("VID_0E8D&PID_0003", "MEDIATEK BROM CONNECTED", "#EAB308"),
    ("VID_0E8D&PID_2000", "MEDIATEK PRELOADER CONNECTED", "#F97316"),
    ("VID_0E8D",          "MEDIATEK USB CONNECTED", "#D97706"),
    ("VID_1782",          "UNISOC / SPD DOWNLOAD CONNECTED", "#8B5CF6"),
    ("VID_04E8&PID_685D", "SAMSUNG DOWNLOAD MODE CONNECTED", "#06B6D4"),
    ("VID_04E8&PID_685E", "SAMSUNG DOWNLOAD MODE CONNECTED", "#06B6D4"),
    ("VID_04E8&PID_6860", "SAMSUNG ANDROID (ENABLE USB DEBUGGING)", "#0EA5E9"),
    ("VID_0BB4",          "HTC FASTBOOT / RUU CONNECTED", "#65A30D"),
    ("VID_2717",          "XIAOMI USB CONNECTED", "#4F46E5"),
    ("VID_1949",          "AMAZON FIRE TABLET CONNECTED", "#0D9488"),
]

def run_cmd(cmd, cwd=None, timeout=6):
    try:
        si = subprocess.STARTUPINFO()
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        res = subprocess.run(cmd, capture_output=True, text=True, startupinfo=si, cwd=cwd, timeout=timeout)
        return (res.stdout + "\n" + res.stderr).strip()
    except subprocess.TimeoutExpired:
        return "<TIMEOUT> Command timed out — is your device connected in the right mode?" 
    except Exception as e:
        return str(e)

def confirm_action(title, what_doing, why_risky, log_fn=None):
    winsound.MessageBeep(winsound.MB_ICONASTERISK)
    msg = (
        f"ARE YOU SURE YOU WANT TO PROCEED?\n\n"
        f"WHAT YOU ARE DOING:\n{what_doing}\n\n"
        f"WHY THIS REQUIRES CONFIRMATION:\n{why_risky}\n\n"
        f"Click YES to execute or NO to cancel safely."
    )
    ok = messagebox.askyesno(f"Confirm: {title}", msg, icon="warning")
    if not ok and log_fn:
        log_fn(f"<SAFE> Cancelled '{title}' at confirmation prompt.")
    return ok

ACTIVE_TASKS = 0

def set_busy(busy: bool):
    global ACTIVE_TASKS
    if busy:
        ACTIVE_TASKS += 1
    else:
        ACTIVE_TASKS = max(0, ACTIVE_TASKS - 1)

def is_busy() -> bool:
    return ACTIVE_TASKS > 0

def get_device_telemetry():
    # 1. ADB Mode -> Emerald Green (#10B981)
    adb_out = run_cmd([ADB, "devices"])
    if "\tdevice" in adb_out:
        serial = adb_out.splitlines()[1].split()[0]
        model = run_cmd([ADB, "shell", "getprop ro.product.model"]).strip() or "Android Device"
        codename = run_cmd([ADB, "shell", "getprop ro.product.device"]).strip() or "Unknown"
        ver = run_cmd([ADB, "shell", "getprop ro.build.version.release"]).strip() or "Unknown"
        vndk = run_cmd([ADB, "shell", "getprop ro.vndk.version"]).strip() or "N/A"
        build = run_cmd([ADB, "shell", "getprop ro.build.id"]).strip() or "Unknown"
        bl = run_cmd([ADB, "shell", "getprop ro.boot.verifiedbootstate"]).strip() or "Unknown"
        return {
            "banner": f"ADB DEVICE CONNECTED: {model}",
            "headline": "ADB DEVICE CONNECTED",
            "color": "#10B981",
            "model": f"{model} ({codename})",
            "android": f"Android {ver}",
            "vndk": f"VNDK {vndk}",
            "build": build,
            "serial": serial,
            "bootloader": bl,
        }
    elif "\tunauthorized" in adb_out:
        return {
            "banner": "ADB UNAUTHORIZED (TAP ALLOW ON PHONE)",
            "headline": "ADB UNAUTHORIZED",
            "color": "#F59E0B",
            "model": "Tap 'Allow USB Debugging' on screen",
            "android": "Android OS",
            "vndk": "Pending Authorization",
            "build": "Pending Authorization",
            "serial": adb_out.splitlines()[1].split()[0],
            "bootloader": "Pending",
        }

    # 2. Fastboot vs Fastbootd
    fb_out = run_cmd([FASTBOOT, "devices"])
    if "fastboot" in fb_out:
        serial = fb_out.split()[0]
        userspace = run_cmd([FASTBOOT, "getvar", "is-userspace"]).lower()
        prod = run_cmd([FASTBOOT, "getvar", "product"])
        codename = prod.split("product:")[-1].splitlines()[0].strip() if "product:" in prod else "Unknown"
        unlocked = run_cmd([FASTBOOT, "getvar", "unlocked"])
        ul_state = unlocked.split("unlocked:")[-1].splitlines()[0].strip() if "unlocked:" in unlocked else "Unknown"

        if "yes" in userspace:
            return {
                "banner": f"FASTBOOTD DEVICE CONNECTED: {codename}",
                "headline": "FASTBOOTD DEVICE CONNECTED",
                "color": "#EC4899",
                "model": codename,
                "android": "Userspace Fastbootd",
                "vndk": "Dynamic Partitions Active",
                "build": "N/A in Fastbootd",
                "serial": serial,
                "bootloader": f"Unlocked: {ul_state}",
            }
        return {
            "banner": f"FASTBOOT DEVICE CONNECTED: {codename}",
            "headline": "FASTBOOT DEVICE CONNECTED",
            "color": "#2563EB",
            "model": codename,
            "android": "Bootloader Mode",
            "vndk": "N/A in Bootloader",
            "build": "N/A in Bootloader",
            "serial": serial,
            "bootloader": f"Unlocked: {ul_state}",
        }

    # 3. Exact Hardware VID/PID Modes
    pnp = run_cmd(["powershell", "-Command", "Get-PnpDevice -PresentOnly | Select-Object -ExpandProperty InstanceId"])
    for vid_pid, label, color in USB_MODES:
        if vid_pid in pnp:
            return {
                "banner": label,
                "headline": label,
                "color": color,
                "model": "Samsung Android (MTP)" if "6860" in vid_pid else "Hardware Flashing Interface",
                "android": "Booted Android OS" if "6860" in vid_pid else "Low-Level SoC / Download Mode",
                "vndk": "Enable USB Debugging for info" if "6860" in vid_pid else "N/A",
                "build": "N/A",
                "serial": vid_pid,
                "bootloader": "N/A" if "6860" in vid_pid else "Hardware Flash Ready",
            }

    return {
        "banner": "NO DEVICE CONNECTED",
        "headline": "NO DEVICE CONNECTED",
        "color": "#5F6368",
        "model": "—",
        "android": "—",
        "vndk": "—",
        "build": "—",
        "serial": "—",
        "bootloader": "—",
    }
