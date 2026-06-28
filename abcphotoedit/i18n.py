"""Tiny in-app translation layer (English + Traditional Chinese).

Strings are keyed by their English source text. ``tr("Adjust")`` returns the
translation for the current language, or the English source if no translation
exists. Templated strings keep their ``{placeholders}`` — translate first, then
``.format(...)``.
"""

from __future__ import annotations

# (native display name, code) — names stay in their own script so a user can
# always find their language regardless of the current setting.
LANGUAGES = [("English", "en"), ("繁體中文", "zh_Hant")]

_lang = "en"


def set_language(code: str) -> None:
    global _lang
    _lang = code if code in (c for _, c in LANGUAGES) else "en"


def get_language() -> str:
    return _lang


def tr(source: str) -> str:
    if _lang == "en":
        return source
    return _TRANSLATIONS.get(_lang, {}).get(source, source)


_TRANSLATIONS = {
    "zh_Hant": {
        # --- Toolbar / global ---
        "Open…": "開啟…",
        "Open image": "開啟影像",
        "Reset all": "全部重設",
        "Hold for Before": "按住顯示原圖",
        "Fit": "符合視窗",
        "100%": "100%",
        "Export current view…": "匯出目前畫面…",
        "Export the current view — all adjustments and the crop — at full "
        "resolution, using the Export tab's format settings.":
            "以全解析度匯出目前畫面（包含所有調整與裁切），並使用「匯出」分頁的格式設定。",
        "Font Size": "字型大小",
        "Language": "語言",
        "Small": "小",
        "Medium": "中",
        "No image": "沒有影像",

        # --- Tabs ---
        "Adjust": "調整",
        "Crop": "裁切",
        "Export": "匯出",
        "Convert": "轉換",
        "Cancel": "取消",
        "Export current view": "匯出目前畫面",

        # --- Adjust panel ---
        "Histogram": "色階分佈圖",
        "Reset all adjustments": "重設所有調整",
        "Clear every adjustment (keeps the crop)": "清除所有調整（保留裁切）",
        "Exposure": "曝光",
        "Contrast": "對比",
        "Tonal range": "色調範圍",
        "White": "白色",
        "Highlight": "亮部",
        "Shadow": "陰影",
        "Black": "黑色",
        "White balance": "白平衡",
        "Auto WB": "自動白平衡",
        "Temperature": "色溫",
        "Tint": "色調",
        "Green ↔ Magenta  (+ = magenta, − = green)":
            "綠 ↔ 洋紅（＋為洋紅，−為綠）",
        "Green ↔ Magenta  ·  double-click to reset":
            "綠 ↔ 洋紅 · 連按兩下可重設",
        "Double-click to reset": "連按兩下可重設",
        "Full Kelvin white-balance control (RAW).":
            "完整的色溫（K）白平衡控制（RAW）。",
        "Limited on JPG/PNG — WB is approximated on already-developed "
        "pixels, so recovery is partial.":
            "JPG/PNG 受限 — 白平衡是對已沖洗的像素近似處理，可校正的程度有限。",

        # --- Crop panel ---
        "Drag the handles on the image to set the crop. Switch between a "
        "print-aware preset (locked ratio + sharpness check) and free "
        "pixel mode.":
            "拖曳影像上的控制點以設定裁切。可在「印刷預設」（鎖定比例＋銳利度檢查）"
            "與「自由像素」模式之間切換。",
        "Mode": "模式",
        "Preset (print-aware)": "預設（印刷感知）",
        "Pixel (free)": "像素（自由）",
        "Print size": "列印尺寸",
        "Custom…": "自訂…",
        "Custom": "自訂",
        "Type any width × height:": "輸入任意寬 × 高：",
        "Width": "寬",
        "Height": "高",
        "Orientation:": "方向：",
        "Landscape": "橫向",
        "Portrait": "直向",
        "Reset crop": "重設裁切",
        "Reset the crop to the full image": "將裁切重設為完整影像",
        "Aspect": "比例",
        "Pixels": "像素",
        "Effective PPI": "有效 PPI",
        "sharp for print": "適合印刷的清晰度",
        "may look soft in print (fine on screen)":
            "列印時可能偏軟（螢幕上沒問題）",

        # --- Export panel ---
        "Format": "格式",
        "Best for photo prints and sharing. 8-bit, sRGB embedded, DPI written.":
            "最適合相片列印與分享。8 位元、內嵌 sRGB、寫入 DPI。",
        "Lossless. For graphics, screenshots, transparency. 8 or 16-bit.":
            "無損。適合圖形、螢幕截圖、透明背景。8 或 16 位元。",
        "For further editing in Photoshop / design work. 8 or 16-bit.":
            "適合在 Photoshop／設計工作中進一步編輯。8 或 16 位元。",
        "Bit depth": "位元深度",
        "8-bit": "8 位元",
        "16-bit": "16 位元",
        "JPG quality": "JPG 品質",
        "Suggested: 90 — a good balance of quality and file size for prints "
        "and sharing.":
            "建議：90 — 在列印與分享時兼顧品質與檔案大小。",
        "TIFF compression": "TIFF 壓縮",
        "None": "無",
        "LZW (lossless)": "LZW（無損）",
        "Deflate (lossless)": "Deflate（無損）",
        "Print DPI": "列印 DPI",
        "Resolution metadata written into the file so the print size is honored.":
            "將解析度中繼資料寫入檔案，使列印尺寸正確呈現。",
        "Export image…": "匯出影像…",
        "Convert image…": "轉換影像…",
        "Render the full-resolution image and save": "以全解析度算圖並儲存",

        # --- Status / dialogs ---
        "Open an image to begin.": "開啟影像以開始。",
        "Decoding image…": "正在解碼影像…",
        "Rendering full-resolution export…": "正在算圖（全解析度匯出）…",
        "Could not open image": "無法開啟影像",
        "Open failed.": "開啟失敗。",
        "All adjustments reset.": "已重設所有調整。",
        "Export complete": "匯出完成",
        "Export failed": "匯出失敗",
        "Export failed.": "匯出失敗。",
        "Open an image first.": "請先開啟影像。",
        "Showing BEFORE (original)": "顯示原圖（修改前）",
        "Export image": "匯出影像",
        "Loaded {w}×{h} {kind} — original untouched.":
            "已載入 {w}×{h} {kind} — 原始檔案未更動。",
        "RAW": "RAW",
        "image": "影像",
        "Auto WB → {temp} K, tint {tint}": "自動白平衡 → {temp} K，色調 {tint}",
        "Exported → {path}": "已匯出 → {path}",
        "Saved:\n{path}\n\nOriginal file unchanged.":
            "已儲存：\n{path}\n\n原始檔案未更動。",
        "Decoding {name}…": "正在解碼 {name}…",
    }
}
