"""Ma QR de ghep app phu huynh Android.

Noi dung QR la JSON gom: dia chi relay, ma ghep 8 so (dung 1 lan), khoa go cai dat.
Khoa TOTP KHONG nam trong QR: relay tao va tra ve cho app khi ghep, nen may con khong giu khoa.
Noi dung khong gui qua relay; chi ma ghep duoc relay kiem tra va doi lay token phu huynh.
"""
import json

PAYLOAD_VERSION = 1
PAYLOAD_KEYS = ("relay", "code", "uk")


def build_payload(relay: str, code: str, uninstall_key: str) -> str:
    return json.dumps({"v": PAYLOAD_VERSION, "relay": relay, "code": code, "uk": uninstall_key},
                      separators=(",", ":"), ensure_ascii=False)


def parse_payload(text: str) -> dict:
    """Doc va kiem tra noi dung QR. Sai dinh dang thi ValueError."""
    try:
        data = json.loads(text)
    except (TypeError, ValueError) as e:
        raise ValueError("Mã QR không đúng định dạng") from e
    if not isinstance(data, dict) or data.get("v") != PAYLOAD_VERSION:
        raise ValueError("Mã QR không phải của Nam Linh Digital")
    for k in PAYLOAD_KEYS:
        if not isinstance(data.get(k), str) or not data[k]:
            raise ValueError("Mã QR thiếu thông tin")
    return data


def make_qr_image(payload: str, box_size: int = 8):
    """Tra ve anh PIL cua ma QR. Can goi qrcode (co Pillow)."""
    import qrcode

    qr = qrcode.QRCode(version=None, error_correction=qrcode.constants.ERROR_CORRECT_M,
                       box_size=box_size, border=2)
    qr.add_data(payload)
    qr.make(fit=True)
    return qr.make_image(fill_color="black", back_color="white").get_image().convert("RGB")
