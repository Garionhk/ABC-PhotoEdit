# ABC-PhotoEdit

[English](README.md) · **繁體中文**

一款輕量、適合初學者的桌面相片編輯器。它刻意只提供一小組精選的控制項，讓新手能夠
校正曝光、設定白平衡、裁切成列印尺寸並匯出，而不必面對 Lightroom / Capture One
的複雜度。

**設計原則：更少的控制項、清楚的回饋、誠實的警告。**

依據 [`photo_editor_spec.md`](photo_editor_spec.md) 開發。

## 功能

### 編輯
- **非破壞性編輯** — 原始檔案永遠不會被修改。每一項調整都只是 `EditState` 中的一個
  數值；管線會即時算出像素，而「重設」只是把這些數值歸零。
- **代理預覽、全解析度匯出** — 影像只解碼一次，成為全解析度的線性光源工作主檔；
  再產生一個縮小的代理（長邊約 2000 px）來驅動所有即時互動，完整管線只在匯出時於主檔
  上執行。解碼與匯出在背景工作執行緒進行，使介面保持流暢。
- **調整** — 曝光（±3 EV）、對比、色調範圍（黑色 / 陰影 / 亮部 / 白色，合併為單一
  參數化色調曲線 LUT），以及白平衡（色溫（K）＋ 綠↔洋紅色調 ＋ **自動白平衡**
  灰世界估計）。每個滑桿都有即時數值顯示，且**連按兩下滑桿或其標籤即可重設**。
- **即時 RGB 色階分佈圖**，並附**剪裁三角形指示**（亮部 / 陰影）— 這是最關鍵的教學
  工具，會隨著拖曳即時更新。
- **裁切** — 兩種模式：
  - **預設（印刷感知）：** 鎖定列印比例並提供可拖曳的控制點，即時顯示比例、像素尺寸與
    **有效 PPI**，在 ≥ 300 PPI 時顯示綠色、低於時顯示琥珀色（並以淺白話提示「列印時
    可能偏軟」）。預設包含 4×6、5×7、6×8、8×10、8×12、11×14、12×18、16×20、A4、
    **US Letter**、正方形，以及可自行輸入的**自訂**尺寸（吋／公分／公釐）。另有
    **橫向／直向**切換可翻轉比例方向（預設跟隨相片本身的方向）。
  - **像素（自由）：** 自由框選，不鎖定比例，僅回報原始像素尺寸。

  只要離開「裁切」分頁，預覽就會顯示已套用裁切的結果，所見即所得地匯出。
- **修改前／後對照**（按住工具列按鈕）與**全部重設**。

### 輸入／輸出
- **RAW 與點陣輸入：** 透過 `rawpy` 支援 CR2/CR3、NEF、ARW、RAF、DNG、ORF、RW2
  （以及 PEF、SRW、NRW、RWL），並透過 Pillow 支援 JPG / PNG / TIFF / BMP / WebP。
  RAW 會以中性設定解碼，提供完整的色溫（K）白平衡；JPG/PNG 則會誠實地顯示
  「JPG/PNG 受限」的提示，因為白平衡是對已沖洗的像素做近似處理。
- **匯出／轉換** — 輸出為 **JPG / PNG / TIFF**，每種格式都附一行用途提示：
  - **JPG** — 8 位元、內嵌 sRGB 色彩描述檔、寫入 DPI 中繼資料、品質滑桿（建議 90）。
  - **PNG** — 無損，**8 位元或真正的 16 位元**。
  - **TIFF** — **8 位元或真正的 16 位元**，可選 LZW / Deflate 壓縮。

  由於 Pillow 沒有真正的每通道 16 位元 RGB 模式，真正的 16 位元 PNG/TIFF 由一個無額外
  相依套件的小型編碼器（`raw_encoders.py`）寫出，並同樣會內嵌 sRGB 描述檔與 DPI。
- **兩種儲存方式**，皆會在全解析度主檔上執行完整管線：
  - 工具列的 **匯出目前畫面…**（Ctrl+E）— 一鍵操作；會跳出小視窗讓你當場選擇格式
    （以及 JPG 品質／位元深度），再儲存目前的調整**與**裁切。
  - **轉換**分頁 — 提供完整格式控制（位元深度、品質、TIFF 壓縮、DPI）與
    **轉換影像…** 按鈕，最適合將相片轉成其他格式。

### 無障礙與在地化（為長者設計）
- **字型大小** — 可從工具列選擇**小**或**中**；整個介面會即時縮放（字型、滑桿、控制點、
  控制項與側邊面板寬度）。
- **語言** — **英文**與**繁體中文**，可從工具列即時切換，無需重新啟動。

## 安裝與執行

```bash
pip install -r requirements.txt
python main.py
```

需要 Python 3.9 以上（在 3.12 上開發）。相依套件：**PySide6、rawpy、Pillow、
NumPy**。`rawpy` 已為 Windows 與 macOS 提供 libraw 套件；若你只編輯 JPG/PNG/TIFF，
RAW 解碼器採延遲匯入，要等到開啟 RAW 檔時才會用到。

## 打包成獨立應用程式

PyInstaller **不支援跨平台編譯** — 請在各作業系統上原生建置。

**Windows（單一 .exe）：** 直接執行 **`build.bat`**（雙擊即可）。它會安裝相依套件與
PyInstaller、必要時重新產生圖示包，並輸出一個含有應用程式圖示的獨立執行檔：

```
dist\ABC-PhotoEdit.exe
```

**macOS（.app）：** 請在 **Mac 上**執行 **`build.sh`**（PyInstaller 無法從 Windows
跨平台編譯）。它與 `build.bat` 對應，會透過 `iconutil` 產生精細的 `.icns`，並輸出
應用程式套件：

```bash
chmod +x build.sh
./build.sh                # → dist/ABC-PhotoEdit.app
```

**任何作業系統（直接透過 spec）：**

```bash
pip install pyinstaller
pyinstaller --noconfirm ABC-PhotoEdit.spec
```

- Windows → `dist\ABC-PhotoEdit.exe`（單一檔案，內嵌圖示）
- macOS → `dist/ABC-PhotoEdit.app`（若要在 App Store 之外散佈，需簽署並公證以避免
  Gatekeeper 警告；未簽署的版本首次啟動請用右鍵 →「打開」）

### 應用程式圖示

圖示位於 `abcphotoedit/assets/`（Windows 用 `icon.ico`、macOS 用 `icon.icns`、
應用程式視窗用 `icon.png`）。若要從原始圖檔重新產生整個圖示包：

```bash
python tools/make_icons.py            # 使用 abcphotoedit/assets/icon_source.png
```

## 架構

| 檔案 | 職責 |
|---|---|
| `abcphotoedit/edit_state.py` | 非破壞性參數儲存 ＋ JSON 序列化／還原 |
| `abcphotoedit/pipeline.py` | 曝光／白平衡／色調曲線 LUT、算圖、裁切、自動白平衡 |
| `abcphotoedit/image_io.py` | RAW 與點陣解碼、代理產生、匯出編碼 |
| `abcphotoedit/raw_encoders.py` | 無額外相依套件的真正 16 位元 PNG / TIFF 寫入器 |
| `abcphotoedit/presets.py` | 列印尺寸裁切預設 ＋ 有效 PPI 計算 |
| `abcphotoedit/workers.py` | 解碼／匯出的 `QThread` |
| `abcphotoedit/histogram.py` | 即時 RGB 色階分佈圖 ＋ 剪裁指示 |
| `abcphotoedit/canvas.py` | `QGraphicsView` 畫布、平移／縮放、裁切疊層 |
| `abcphotoedit/widgets.py` | 帶標籤滑桿（數值顯示 ＋ 連按兩下重設）、區段標題 |
| `abcphotoedit/panels.py` | 調整／裁切／匯出面板（含 `retranslate()`） |
| `abcphotoedit/main_window.py` | 整體協調、工具列、修改前／後、設定 |
| `abcphotoedit/theme.py` | 琥珀「玻璃」深色主題 ＋ 可縮放字型樣式表 |
| `abcphotoedit/i18n.py` | 英文／繁體中文翻譯（`tr()`） |
| `abcphotoedit/app.py` | 進入點、主題與字型設定 |
| `main.py` | 啟動器（`python main.py`） |

### 處理順序（刻意安排）

```
解碼 → 16 位元線性光源工作主檔
  1. 曝光        （線性相乘，2 ** EV）
  2. 白平衡      （各通道 RGB 增益）＋ 色調
  3. sRGB gamma 編碼
  4. 色調曲線    （黑色／陰影／亮部／白色 ＋ 對比，單一 LUT）
  → 裁切 → 編碼（JPG / PNG / TIFF，sRGB 描述檔 ＋ DPI）
```

代理會以此管線進行即時預覽；匯出則在全解析度主檔上執行完全相同的管線。

## 設計

介面採用帶琥珀色強調（`#FF8A1E → #FFB445`）的深色「玻璃」主題：圓角卡片面板、
膠囊式的「調整／裁切／匯出」分頁、漸層填色滑桿，以及等寬字型的數值顯示。色彩與尺寸
集中於 `theme.py`，尺寸會隨所選字型大小一同縮放。

## 已知限制（v1）

- 內部以 **sRGB** 運作；完整的 ICC／廣色域色彩管理不在範圍內。
- **單一影像**工作流程 — 無批次、目錄或圖庫功能。
- 無拉直／旋轉、汙點移除、遮罩或局部調整（可能於 v1.5 加入）。
- JPG/PNG 上的白平衡是對已沖洗像素的近似處理。
- 字型大小與語言的選擇不會在重新啟動後保留（應用程式以「小／英文」啟動）。
