# Chinese Simplified → Traditional for Anki

Automatically convert Simplified Chinese to Traditional Chinese and generate **Pinyin with tone marks** while editing notes in Anki.

## Features

- ✅ Automatically convert **Simplified Chinese → Traditional Chinese**
- ✅ Automatically generate **Pinyin with tone marks**
- ✅ Trigger automatically when leaving the **Hanzi** field
- ✅ Works with **Anki 26.x**
- ✅ Offline (no Internet required)
- ✅ Fast and lightweight

---

## Supported Fields

Your note type must contain these fields:

| Field | Description |
|-------|-------------|
| Hanzi | Simplified Chinese |
| Phồn thể | Traditional Chinese |
| Vietnamese | Vietnamese translation (manual) |
| Nghĩa | Notes / Meaning |
| Pinyin | Automatically generated |

The field names must match exactly.

---

## Example

Input:

```
Hanzi

中国人喜欢学习汉语
```

Output:

```
Phồn thể

中國人喜歡學習漢語
```

```
Pinyin

Zhōngguó rén xǐhuān xuéxí hànyǔ
```

---

## How it works

1. Type Simplified Chinese into the **Hanzi** field.
2. Press **Tab** or move to another field.
3. The add-on automatically fills:

- Phồn thể
- Pinyin

---

## Installation

### Method 1

Download the latest release.

Copy the add-on folder into:

Windows

```
%AppData%\Anki2\addons21\
```

Restart Anki.

---

## Dependencies

Included inside the add-on.

- OpenCC
- pypinyin

No additional installation is required.

---

## Compatibility

- Anki 26.x
- Windows

(Tested on Anki 26.08.1)

---

## Project Structure

```
chinese_simplified_to_traditional/
│
├── __init__.py
├── converter.py
└── vendor/
    ├── opencc/
    └── pypinyin/
```

---

## Roadmap

- [x] Simplified → Traditional
- [x] Pinyin with tone marks
- [ ] Automatic Vietnamese translation
- [ ] Custom field mapping
- [ ] Settings window

---

## License

MIT License

---

## Author

GitHub

https://github.com/txphuc2799