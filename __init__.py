import sys
import os
import json

# ==========================================
# LOAD VENDOR
# ==========================================

ADDON_DIR = os.path.dirname(os.path.abspath(__file__))
VENDOR_DIR = os.path.join(ADDON_DIR, "vendor")

sys.path.insert(0, VENDOR_DIR)


# ==========================================
# ANKI
# ==========================================

from aqt import mw, gui_hooks
from aqt.qt import QAction

from .converter import (
    to_traditional,
    to_pinyin,
    get_html_text,
    get_red_ranges,
    apply_red_ranges,
    map_red_ranges
)


# ==========================================
# FIELD
# ==========================================

HANZI = 0
TRADITIONAL = 1
VIETNAMESE = 2
MEANING = 3
PINYIN = 4

current_editor = None
syncing = False


# ==========================================
# EDITOR INIT
# ==========================================

def on_editor_init(editor):

    global current_editor

    current_editor = editor

    setup_javascript(editor)


gui_hooks.editor_did_init.append(
    on_editor_init
)


# ==========================================
# JAVASCRIPT
# ==========================================

def setup_javascript(editor):

    js = r"""
    (() => {

        if (window.chineseAddonInstalled) {
            return;
        }

        window.chineseAddonInstalled = true;


        // ======================================
        // FIELD INDEX
        // ======================================

        function getFieldIndex(element) {

            const field = element.closest(".field");

            if (!field) {
                return -1;
            }

            const fields =
                Array.from(
                    document.querySelectorAll(".field")
                );

            return fields.indexOf(field);
        }


        // ======================================
        // FOCUS
        // ======================================

        document.addEventListener(
            "focusin",
            function(event) {

                const index =
                    getFieldIndex(event.target);

                if (index < 0) {
                    return;
                }

                pycmd("focus:" + index);

            },
            true
        );


        // ======================================
        // BLUR
        // ======================================

        document.addEventListener(
            "focusout",
            function(event) {

                const index =
                    getFieldIndex(event.target);

                if (index < 0) {
                    return;
                }

                let text = "";

                try {
                    text =
                        event.target.innerHTML || "";
                }
                catch (e) {
                    text = "";
                }

                pycmd(
                    "blur:" +
                    index +
                    ":0:" +
                    encodeURIComponent(text)
                );

            },
            true
        );


        // ======================================
        // KEY
        // ======================================

        document.addEventListener(
            "keydown",
            function(event) {

                const index =
                    getFieldIndex(event.target);

                if (index < 0) {
                    return;
                }

                if (
                    event.key === "Tab" ||
                    event.key === "Enter"
                ) {

                    pycmd(
                        "key:" +
                        index +
                        ":" +
                        (
                            event.key === "Tab"
                                ? "0"
                                : "1"
                        )
                    );
                }

            },
            true
        );


        // ======================================
        // LẤY RANGE MÀU ĐỎ
        // ======================================

        function checkRed(fieldIndex) {

            const fields =
                Array.from(
                    document.querySelectorAll(".field")
                );

            const field =
                fields[fieldIndex];

            if (!field) {
                return;
            }

            const ranges =
                getRedRangesJS(field);

            pycmd(
                "red:" +
                fieldIndex +
                ":" +
                JSON.stringify(ranges)
            );
        }


        // ======================================
        // RED RANGE
        // ======================================

        function getRedRangesJS(field) {

            const result = [];

            const walker =
                document.createTreeWalker(
                    field,
                    NodeFilter.SHOW_TEXT
                );

            let node;
            let position = 0;

            while (
                node = walker.nextNode()
            ) {

                const text =
                    node.textContent || "";

                const parent =
                    node.parentElement;

                let red = false;

                let el = parent;

                while (
                    el &&
                    el !== field
                ) {

                    const style =
                        (
                            el.getAttribute(
                                "style"
                            ) || ""
                        ).replace(
                            /\s/g,
                            ""
                        ).toLowerCase();

                    const color =
                        (
                            el.getAttribute(
                                "color"
                            ) || ""
                        ).toLowerCase();

                    if (
                        style.includes(
                            "color:rgb(255,0,0)"
                        ) ||
                        style.includes(
                            "color:#ff0000"
                        ) ||
                        style.includes(
                            "color:red"
                        ) ||
                        color === "red"
                    ) {

                        red = true;
                        break;
                    }

                    el = el.parentElement;
                }

                if (red) {

                    result.push([
                        position,
                        position + text.length
                    ]);
                }

                position += text.length;
            }

            return result;
        }


        // ======================================
        // MUTATION OBSERVER
        // ======================================

        let timer = null;

        const observer =
            new MutationObserver(
                function() {

                    if (window.chineseAddonSyncing) {
                        return;
                    }

                    clearTimeout(timer);

                    timer = setTimeout(
                        function() {

                            checkRed(0);
                            checkRed(1);

                        },
                        150
                    );
                }
            );


        observer.observe(
            document.body,
            {
                subtree: true,
                childList: true,
                characterData: true,
                attributes: true,
                attributeFilter: [
                    "style",
                    "color"
                ]
            }
        );

    })();
    """

    editor.web.eval(js)


# ==========================================
# NHẬN MESSAGE
# ==========================================

def on_js_message(
    handled,
    message,
    context
):

    if message.startswith("blur:0:"):

        convert_hanzi()

        return handled


    if message.startswith("red:"):

        try:

            parts = message.split(":", 2)

            index = int(parts[1])

            ranges = json.loads(parts[2])

            sync_red(
                index,
                ranges
            )

        except Exception as e:

            print(
                "RED ERROR:",
                repr(e)
            )

        return handled


    return handled


gui_hooks.webview_did_receive_js_message.append(
    on_js_message
)


# ==========================================
# HANZI → PHỒN THỂ
# ==========================================

def convert_hanzi():

    global current_editor

    if current_editor is None:
        return

    note = current_editor.note

    if note is None:
        return

    hanzi = note["Hanzi"]

    if not hanzi.strip():
        return


    # --------------------------------------
    # Hanzi → Phồn thể
    # --------------------------------------

    note["Phồn thể"] = to_traditional(hanzi)


    # --------------------------------------
    # Pinyin
    #
    # Chỉ cập nhật nếu Field 4 đang rỗng.
    # Không lấy HTML/màu từ Hanzi.
    # --------------------------------------

    if not note["Pinyin"].strip():

        note["Pinyin"] = to_pinyin(hanzi)


    # --------------------------------------
    # KHÔNG ĐỘNG:
    #
    # Vietnamese
    # Nghĩa
    # Pinyin nếu đã có
    # --------------------------------------

    current_editor.setNote(
        note,
        hide=False
    )


# ==========================================
# ĐỒNG BỘ MÀU ĐỎ
# ==========================================

def sync_red(
    source_index,
    ranges
):

    global current_editor
    global syncing

    if syncing:
        return

    # --------------------------------------
    # Chỉ cho phép:
    #
    # 0 ↔ 1
    # --------------------------------------

    if source_index == HANZI:

        source_field = "Hanzi"
        target_field = "Phồn thể"
        direction = "s2t"

    elif source_index == TRADITIONAL:

        source_field = "Phồn thể"
        target_field = "Hanzi"
        direction = "t2s"

    else:

        return


    if current_editor is None:
        return

    note = current_editor.note

    if note is None:
        return


    try:

        syncing = True

        source_html = note[source_field]

        target_html = note[target_field]


        source_text = get_html_text(
                source_html
            )

        target_text = get_html_text(
                target_html
            )


        mapped = map_red_ranges(
                source_text,
                target_text,
                direction,
                ranges
            )


        note[target_field] = apply_red_ranges(
                target_html,
                mapped
            )


        current_editor.setNote(
            note,
            hide=False
        )


    except Exception as e:

        print(
            "SYNC RED ERROR:",
            repr(e)
        )

    finally:

        syncing = False


# ==========================================
# MENU
# ==========================================

action = QAction(
    "Hanzi → Phồn thể + Pinyin",
    mw
)

action.triggered.connect(
    convert_hanzi
)

mw.form.menuTools.addAction(
    action
)