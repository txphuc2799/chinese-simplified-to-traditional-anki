import sys
import os

# Đường dẫn tuyệt đối tới vendor
ADDON_DIR = os.path.dirname(os.path.abspath(__file__))
VENDOR_DIR = os.path.join(ADDON_DIR, "vendor")

# Đưa vendor lên đầu sys.path
sys.path.insert(0, VENDOR_DIR)

from aqt import mw, gui_hooks
from aqt.qt import QAction

from .converter import to_traditional, to_pinyin


# ==========================================
# Editor hiện tại
# ==========================================

current_editor = None


def on_editor_init(editor):
    global current_editor
    current_editor = editor

    # print("=== Editor đã được khởi tạo ===")


gui_hooks.editor_did_init.append(on_editor_init)

def on_js_message(handled, message, context):
    # print("=== PYTHON NHẬN ĐƯỢC ===", message)

    if message.startswith("blur:0:"):
        # print(">>> HANZI VỪA MẤT FOCUS")

        convert_hanzi_to_traditional()

    return handled


gui_hooks.webview_did_receive_js_message.append(on_js_message)

# ==========================================
# Hàm chuyển Hanzi → Phồn thể
# ==========================================

def convert_hanzi_to_traditional():
    global current_editor

    # print("========== CHUYỂN ĐỔI ==========")

    if current_editor is None:
        # print("KHÔNG TÌM THẤY EDITOR")
        return

    note = current_editor.note

    if note is None:
        # print("KHÔNG TÌM THẤY NOTE")
        return

    hanzi = note["Hanzi"]

    # print("Hanzi:", hanzi)

    if not hanzi.strip():
        # print("Hanzi đang rỗng")
        return

    # Giản thể → Phồn thể
    traditional = to_traditional(hanzi)

    # Hanzi → Pinyin có dấu
    pinyin_text = to_pinyin(hanzi)

    # print("Phồn thể:", traditional)
    # print("Pinyin:", pinyin_text)

    # Ghi kết quả vào note
    note["Phồn thể"] = traditional
    note["Pinyin"] = pinyin_text

    # Nạp lại note vào Editor để hiển thị kết quả
    current_editor.setNote(note, hide=False)

    # print("Đã cập nhật Phồn thể + Pinyin vào Anki")
    # print("================================")

# ==========================================
# Test bằng menu Tools
# ==========================================

action = QAction("Hanzi → Phồn thể", mw)

action.triggered.connect(
    convert_hanzi_to_traditional
)

mw.form.menuTools.addAction(action)