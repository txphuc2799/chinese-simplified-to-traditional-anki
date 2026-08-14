from bs4 import BeautifulSoup, NavigableString
from opencc import OpenCC
from pypinyin import lazy_pinyin, Style

import jieba
import logging
import difflib


# ==========================================
# CONFIG
# ==========================================

jieba.setLogLevel(logging.WARNING)

s2t = OpenCC("s2t")
t2s = OpenCC("t2s")


# ==========================================
# HANZI → PHỒN THỂ
# ==========================================

def to_traditional(html):

    soup = BeautifulSoup(
        html or "",
        "html.parser"
    )

    for node in list(
        soup.find_all(string=True)
    ):

        if not isinstance(
            node,
            NavigableString
        ):
            continue

        node.replace_with(
            s2t.convert(str(node))
        )

    return soup.decode()


# ==========================================
# HANZI → PINYIN
# ==========================================

def to_pinyin(html):

    soup = BeautifulSoup(
        html or "",
        "html.parser"
    )

    # Chỉ lấy text, bỏ toàn bộ HTML / màu
    text = soup.get_text()

    if not text:
        return ""

    words = jieba.lcut(text)

    result = []

    for word in words:

        if not word:
            continue

        # Không phải tiếng Trung
        if not any(
            "\u4e00" <= c <= "\u9fff"
            for c in word
        ):
            result.append(word)
            continue

        # ======================================
        # Một từ → các âm tiết PINYIN DÍNH NHAU
        # ======================================

        py = lazy_pinyin(
            word,
            style=Style.TONE,
            neutral_tone_with_five=True
        )

        pinyin_word = "".join(py)

        result.append(pinyin_word)

    # ==========================================
    # Các từ cách nhau bằng khoảng trắng
    # ==========================================

    output = " ".join(result)

    # Xóa khoảng trắng trước dấu câu
    for mark in (
        "，。！？；：、"
        "（）【】《》"
        "“”‘’…—"
        ",.!?;:"
    ):
        output = output.replace(
            " " + mark,
            mark
        )

    # Xóa khoảng trắng thừa
    output = " ".join(
        output.split()
    )

    # ==========================================
    # Viết hoa chữ đầu dòng
    # ==========================================

    if output:
        output = (
            output[0].upper()
            + output[1:]
        )

    return output

# ==========================================
# HTML → TEXT
# ==========================================

def get_html_text(html):

    soup = BeautifulSoup(
        html or "",
        "html.parser"
    )

    return soup.get_text()


# ==========================================
# KIỂM TRA MÀU ĐỎ
# ==========================================

def is_red(tag):

    if not tag:
        return False

    color = (
        tag.get("color", "")
        .lower()
        .replace(" ", "")
    )

    style = (
        tag.get("style", "")
        .lower()
        .replace(" ", "")
    )

    return (
        color == "red"
        or color == "#ff0000"
        or "color:red" in style
        or "color:#ff0000" in style
        or "color:rgb(255,0,0)" in style
    )


# ==========================================
# LẤY VỊ TRÍ ĐỎ
# ==========================================

def get_red_ranges(html):

    soup = BeautifulSoup(
        html or "",
        "html.parser"
    )

    ranges = []

    position = 0


    def walk(node, red=False):

        nonlocal position


        if isinstance(
            node,
            NavigableString
        ):

            text = str(node)

            if red and text:

                ranges.append(
                    (
                        position,
                        position + len(text)
                    )
                )

            position += len(text)

            return


        current_red = red

        if getattr(node, "name", None):

            if is_red(node):

                current_red = True


        for child in node.children:

            walk(
                child,
                current_red
            )


    for child in soup.contents:

        walk(child)


    return merge_ranges(ranges)


# ==========================================
# MERGE RANGE
# ==========================================

def merge_ranges(ranges):

    if not ranges:
        return []


    ranges = sorted(ranges)

    result = [
        list(ranges[0])
    ]


    for start, end in ranges[1:]:

        last = result[-1]

        if start <= last[1]:

            last[1] = max(
                last[1],
                end
            )

        else:

            result.append(
                [start, end]
            )


    return [
        tuple(x)
        for x in result
    ]


# ==========================================
# MAP HANZI ↔ PHỒN THỂ
# ==========================================

def map_red_ranges(
    source,
    target,
    direction,
    ranges
):

    if not source or not target:
        return []


    if direction == "s2t":

        converted = s2t.convert(source)

    else:

        converted = t2s.convert(source)


    matcher = difflib.SequenceMatcher(
        None,
        converted,
        target,
        autojunk=False
    )


    mapping = {}


    for (
        tag,
        a1,
        a2,
        b1,
        b2
    ) in matcher.get_opcodes():

        if tag == "equal":

            for i in range(
                min(
                    a2 - a1,
                    b2 - b1
                )
            ):

                mapping[
                    a1 + i
                ] = b1 + i


        elif tag == "replace":

            a_len = a2 - a1
            b_len = b2 - b1

            if a_len and b_len:

                for i in range(a_len):

                    pos = (
                        b1 +
                        int(
                            i *
                            b_len /
                            a_len
                        )
                    )

                    pos = min(
                        pos,
                        b2 - 1
                    )

                    mapping[
                        a1 + i
                    ] = pos


    result = []


    for start, end in ranges:

        positions = [
            mapping[i]
            for i in range(start, end)
            if i in mapping
        ]


        if positions:

            result.append(
                (
                    min(positions),
                    max(positions) + 1
                )
            )


    return merge_ranges(result)


# ==========================================
# ÁP DỤNG MÀU ĐỎ
# ==========================================

def apply_red_ranges(
    html,
    ranges
):

    soup = BeautifulSoup(
        html or "",
        "html.parser"
    )


    # ======================================
    # XÓA MÀU ĐỎ CŨ
    # ======================================

    for tag in soup.find_all(
        ["span", "font"]
    ):

        if not is_red(tag):
            continue


        if tag.name == "font":

            if tag.has_attr("color"):
                del tag["color"]


        else:

            style = tag.get(
                "style",
                ""
            )


            parts = []

            for item in style.split(";"):

                if ":" not in item:
                    continue

                name, value = item.split(
                    ":",
                    1
                )

                if name.strip().lower() != "color":

                    parts.append(
                        item.strip()
                    )


            if parts:
                tag["style"] = "; ".join(parts)

            elif tag.has_attr("style"):
                del tag["style"]


        if not tag.attrs:
            tag.unwrap()


    # ======================================
    # TÔ ĐỎ
    # ======================================

    position = 0

    nodes = list(
        soup.find_all(string=True)
    )


    for node in nodes:

        text = str(node)

        start = position
        end = position + len(text)


        overlaps = []

        for r1, r2 in ranges:

            a = max(
                start,
                r1
            )

            b = min(
                end,
                r2
            )

            if a < b:

                overlaps.append(
                    (
                        a - start,
                        b - start
                    )
                )


        if not overlaps:

            position = end
            continue


        pieces = []

        cursor = 0


        for a, b in overlaps:

            if a > cursor:

                pieces.append(
                    NavigableString(
                        text[cursor:a]
                    )
                )


            span = soup.new_tag(
                "span"
            )

            span["style"] = "color: red;"

            span.append(
                NavigableString(
                    text[a:b]
                )
            )

            pieces.append(span)

            cursor = b


        if cursor < len(text):

            pieces.append(
                NavigableString(
                    text[cursor:]
                )
            )


        for piece in pieces:

            node.insert_before(
                piece
            )


        node.extract()

        position = end


    return soup.decode()