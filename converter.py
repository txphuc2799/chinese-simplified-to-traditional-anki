from opencc import OpenCC
from pypinyin import lazy_pinyin, Style
import jieba
import logging

jieba.setLogLevel(logging.WARNING)


cc = OpenCC("s2t")


def to_traditional(text):
    return cc.convert(text)


def to_pinyin(text):
    words = jieba.lcut(text)

    result = []

    for word in words:
        if not word.strip():
            continue

        # Dấu câu
        if all(
            not char.isalnum()
            and not '\u4e00' <= char <= '\u9fff'
            for char in word
        ):
            result.append(word)
            continue

        pinyin_word = lazy_pinyin(
            word,
            style=Style.TONE,
            neutral_tone_with_five=True
        )

        result.append("".join(pinyin_word))

    output = " ".join(result)

    # Xóa khoảng trắng trước dấu câu
    punctuation = "，。！？；：、（）【】《》“”‘’…—"

    for mark in punctuation:
        output = output.replace(" " + mark, mark)

    # Viết hoa chữ đầu câu
    if output:
        output = output[0].upper() + output[1:]

    return output