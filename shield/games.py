"""Dong cac tien trinh game nam trong danh sach chan."""


def kill_blocked(names) -> list:
    """Tra ve danh sach ten tien trinh da dong."""
    import psutil

    targets = {n.lower() for n in names}
    killed = []
    for proc in psutil.process_iter(["name"]):
        try:
            name = proc.info.get("name") or ""
            if name.lower() in targets:
                proc.kill()
                killed.append(name)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return killed
