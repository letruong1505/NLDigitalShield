"""Quet cac game da cai tren may va phat hien game online dang chay.

Nguon quet:
- Danh sach chuong trinh da cai trong Windows (registry Uninstall).
- Thu vien Steam (libraryfolders.vdf + appmanifest_*.acf).
- Epic Games (ProgramData\\Epic\\...\\Manifests\\*.item).

Phat hien game online ket hop hai cach:
- Theo danh sach: ten tien trinh thuoc ONLINE_GAMES.
- Theo mang: tien trinh co ket noi TCP ra dia chi cong khai dang ESTABLISHED.
"""
import ipaddress
import json
import ntpath
import ntpath
import os
import re

# Ten tien trinh (chu thuong) cua mot so game online pho bien. Mo rong dan theo thoi gian.
ONLINE_GAMES = {
    "robloxplayerbeta.exe", "minecraft.launcher.exe", "javaw.exe",
    "lienquan.exe", "lol.exe", "valorant.exe", "fortniteclient-win64-shipping.exe",
    "gta5.exe", "cs2.exe", "dota2.exe", "freefire.exe", "pubg.exe",
}


def _is_public(ip: str) -> bool:
    try:
        addr = ipaddress.ip_address(ip)
    except ValueError:
        return False
    return not (addr.is_private or addr.is_loopback or addr.is_link_local
                or addr.is_multicast or addr.is_unspecified)


def read_steam_libraries(steam_root: str) -> list:
    """Tra ve danh sach thu muc steamapps tu libraryfolders.vdf."""
    libs = [os.path.join(steam_root, "steamapps")]
    vdf = os.path.join(steam_root, "steamapps", "libraryfolders.vdf")
    try:
        with open(vdf, encoding="utf-8", errors="ignore") as f:
            text = f.read()
    except OSError:
        return libs
    for path in re.findall(r'"path"\s+"([^"]+)"', text):
        libs.append(os.path.join(path.replace("\\\\", "\\"), "steamapps"))
    seen, out = set(), []
    for p in libs:
        key = os.path.normcase(os.path.normpath(p))
        if key not in seen:
            seen.add(key)
            out.append(p)
    return out


def scan_steam(steam_root: str) -> list:
    games = []
    for steamapps in read_steam_libraries(steam_root):
        try:
            names = os.listdir(steamapps)
        except OSError:
            continue
        for fname in names:
            if not (fname.startswith("appmanifest_") and fname.endswith(".acf")):
                continue
            try:
                with open(os.path.join(steamapps, fname), encoding="utf-8", errors="ignore") as f:
                    text = f.read()
            except OSError:
                continue
            name = re.search(r'"name"\s+"([^"]+)"', text)
            installdir = re.search(r'"installdir"\s+"([^"]+)"', text)
            if name:
                games.append({
                    "name": name.group(1),
                    "source": "steam",
                    "install_dir": os.path.join(steamapps, "common", installdir.group(1)) if installdir else "",
                })
    return games


def scan_epic(manifests_dir: str) -> list:
    games = []
    try:
        files = os.listdir(manifests_dir)
    except OSError:
        return games
    for fname in files:
        if not fname.endswith(".item"):
            continue
        try:
            with open(os.path.join(manifests_dir, fname), encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            continue
        name = data.get("DisplayName")
        if name:
            games.append({
                "name": name,
                "source": "epic",
                "install_dir": data.get("InstallLocation", ""),
                "exe": os.path.basename(data.get("LaunchExecutable", "") or ""),
            })
    return games


def exe_from_icon(icon: str) -> str:
    """DisplayIcon thuong la 'C:\\...\\app.exe,0'. Tra ve ten file .exe, hoac rong."""
    path = (icon or "").split(",")[0].strip().strip('"')
    name = ntpath.basename(path)  # duong dan Windows, dung ca khi test tren may khac
    return name if name.lower().endswith(".exe") else ""


def scan_uninstall_entries(entries) -> list:
    """entries: iterable of dict(DisplayName, InstallLocation, DisplayIcon) lay tu registry."""
    games = []
    for e in entries:
        name = (e.get("DisplayName") or "").strip()
        if name:
            games.append({"name": name, "source": "installed",
                          "install_dir": e.get("InstallLocation") or "",
                          "exe": exe_from_icon(e.get("DisplayIcon") or "")})
    return games


def dedupe(games: list) -> list:
    seen, out = set(), []
    for g in games:
        key = g["name"].lower()
        if key not in seen:
            seen.add(key)
            out.append(g)
    return sorted(out, key=lambda g: g["name"].lower())


def online_check(proc_names_to_pids: dict, psutil_mod=None) -> list:
    """Tra ve danh sach ten tien trinh dang choi online.

    proc_names_to_pids: {ten_exe_chu_thuong: [pid, ...]}, CHI gom tien trinh nam trong thu muc
    game da quet (khong truyen trinh duyet, Discord... neu khong se bi nham la game online).
    Mot tien trinh duoc tinh la online neu (a) ten nam trong ONLINE_GAMES, hoac
    (b) no co ket noi ESTABLISHED toi dia chi cong khai.
    """
    if psutil_mod is None:
        import psutil as psutil_mod
    found = []
    for name, pids in proc_names_to_pids.items():
        if name in ONLINE_GAMES:
            found.append(name)
            continue
        for pid in pids:
            try:
                conns = psutil_mod.Process(pid).net_connections(kind="inet")
            except (psutil_mod.NoSuchProcess, psutil_mod.AccessDenied, OSError):
                continue
            if any(c.status == "ESTABLISHED" and c.raddr and _is_public(c.raddr.ip) for c in conns):
                found.append(name)
                break
    return found


def running_game_procs(install_dirs, psutil_mod=None) -> dict:
    """Tien trinh dang chay nam trong mot thu muc game da quet.

    Tra ve {ten_exe_chu_thuong: [pid, ...]}. Dung cho quota game va kiem tra game online.
    """
    if psutil_mod is None:
        import psutil as psutil_mod
    roots = [ntpath.normcase(ntpath.normpath(d)) + "\\" for d in install_dirs if d]
    found = {}
    if not roots:
        return found
    for proc in psutil_mod.process_iter(["name"]):
        try:
            path = proc.exe()
        except (psutil_mod.NoSuchProcess, psutil_mod.AccessDenied, OSError):
            continue
        norm = ntpath.normcase(ntpath.normpath(path or "")) + "\\"
        if any(norm.startswith(r) for r in roots):
            name = (proc.info.get("name") or os.path.basename(path or "")).lower()
            found.setdefault(name, []).append(proc.pid)
    return found


def scan_all() -> list:
    """Quet tat ca game tren may: Steam, Epic, va chuong trinh da cai (Windows). Tra ve list dict."""
    games = []
    try:
        import winreg
    except ImportError:
        return games
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as k:
            steam_root = winreg.QueryValueEx(k, "SteamPath")[0]
        games += scan_steam(steam_root)
    except OSError:
        pass
    games += scan_epic(r"C:\ProgramData\Epic\EpicGamesLauncher\Data\Manifests")
    games += scan_uninstall_entries(_uninstall_entries(winreg))
    return dedupe(games)


def _uninstall_entries(winreg) -> list:
    out = []
    roots = [winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER]
    paths = [r"Software\Microsoft\Windows\CurrentVersion\Uninstall",
             r"Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"]
    for root in roots:
        for path in paths:
            try:
                with winreg.OpenKey(root, path) as base:
                    i = 0
                    while True:
                        try:
                            sub = winreg.EnumKey(base, i)
                        except OSError:
                            break
                        i += 1
                        try:
                            with winreg.OpenKey(base, sub) as k:
                                entry = {}
                                for field in ("DisplayName", "InstallLocation", "DisplayIcon"):
                                    try:
                                        entry[field] = winreg.QueryValueEx(k, field)[0]
                                    except OSError:
                                        entry[field] = ""
                                out.append(entry)
                        except OSError:
                            continue
            except OSError:
                continue
    return out


# Tu khoa nhan dien game trong danh sach chuong trinh da cai (khong phai Steam/Epic).
GAME_HINTS = (
    "roblox", "minecraft", "valorant", "league of legends", "liên quân", "lien quan",
    "fortnite", "gta", "counter-strike", "cs2", "dota", "free fire", "pubg", "genshin",
    "fifa", "ea sports", "ea app", "battle.net", "riot", "garena", "call of duty",
    "among us", "ubisoft", "overwatch", "apex legends", "wuthering", "clash of clans",
)
NOT_GAMES = {"steam", "steamvr", "epic games launcher"}


def looks_like_game(g: dict) -> bool:
    """Steam/Epic la game. Chuong trinh cai san chi tinh khi ten khop tu khoa game."""
    name = (g.get("name") or "").strip().lower()
    if not name or name in NOT_GAMES:
        return False
    if g.get("source") in ("steam", "epic"):
        return True
    return any(h in name for h in GAME_HINTS)


def app_list() -> list:
    """Tat ca ung dung cai tren may co ten file .exe, de phu huynh chon chan. Da sap xep theo ten."""
    return [g for g in scan_all() if g.get("exe")]


def game_list() -> list:
    """Danh sach game de bao cao len phu huynh (da loc chuong trinh thuong)."""
    return [g for g in scan_all() if looks_like_game(g)]


def collect_install_dirs() -> list:
    """Cac thu muc cai game, lay tu scan_all()."""
    seen, out = set(), []
    for g in scan_all():
        d = g.get("install_dir") or ""
        if d and os.path.normcase(d) not in seen:
            seen.add(os.path.normcase(d))
            out.append(d)
    return out
