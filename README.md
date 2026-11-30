<div align="center">

# Gemini & Google Flow Watermark Remover

**Lossless pixel-recovery watermark remover for Google Flow and Gemini images using Reverse Alpha Blending.**

[![Author](https://img.shields.io/badge/Author-Zyrexx%20(%40zyrexxdaddy)-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/zyrexxdaddy)
[![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![OpenCV](https://img.shields.io/badge/OpenCV-4.8%2B-5C3EE8?style=for-the-badge&logo=opencv&logoColor=white)](https://opencv.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-22C55E?style=for-the-badge)](LICENSE)

</div>

---

## Why Reverse Alpha Blending?

Unlike crude circle-inpainting or blur filters that smear fine textures, film grain, and background details, **Google Flow** and **Gemini** composite their corner badges onto the image using standard sRGB alpha blending:

$$I_{\text{watermarked}} = (1 - \alpha) \cdot I_{\text{original}} + \alpha \cdot 255$$

Once the exact subpixel alpha matte $\alpha(y, x)$ is known, the underlying pixels can be mathematically inverted pixel-for-pixel:

$$I_{\text{original}} = \operatorname{clip}\left(\frac{I_{\text{watermarked}} - 255\,\alpha}{1 - \alpha},\; 0,\; 255\right)$$

---

## Key Features

- **Zero Background Smearing** — Recovers original textures, edges, and film grain directly from the composited pixels.
- **Dual-Badge Auto-Detection** — Automatically verifies normalized Sobel gradient correlation (`corr > 0.18`) and core luminance lift (`lift > 15.0`) before modifying any pixel.
- **Clean-Image Safe** — Images without a matching badge pass through untouched.
- **Resolution Scaling** — Calibrated `1376×768` coordinates and mattes scale proportionally to other image dimensions via Lanczos-4 resampling.
- **Batch Ready** — Clean a single image in place, export to a target path, or process an entire folder in one command.

---

## Calibrated Corner Mattes

| Badge Type | Alpha Matte File | Default `1376×768` ROI | Peak $\alpha$ | Post-Heal |
| :--- | :--- | :--- | :--- | :--- |
| **4-Pointed Spark Star** | `assets/flow_star_alpha_1376x768.npy` | `(610:670, 1218:1278)` | `~0.302` | Exact reverse alpha |
| **Rounded `AI` Pill** | `assets/flow_ai_pill_alpha_1376x768.npy` | `(698:738, 1292:1348)` | `~0.486` | Reverse alpha + 1 px outer AA rim heal |

---

## Installation

```bash
git clone https://github.com/zyrexxdaddy/gemini-flow-watermark-remover.git
cd gemini-flow-watermark-remover
pip install -r requirements.txt
```

---

## Usage

### Single Image (In-Place or Output Path)

```bash
python clean_watermark.py path/to/image.png
python clean_watermark.py path/to/image.png -o path/to/clean.png
```

### Batch Process a Folder

```bash
python clean_watermark.py path/to/raw_images/ -o path/to/clean_images/
```

### Python API

```python
from clean_watermark import clean_watermark

clean_watermark("shot_raw.png", "shot_clean.png")
```

---

## Tip for Best Results

When saving renders from Google Flow, prefer lossless `=s0` PNG URLs over compressed WebP previews (`=s1600-rw`) so JPEG/WebP ringing does not distort the 1 px anti-aliased edge of the corner badge.

---

## Author & License

Maintained by **Zyrexx** ([@zyrexxdaddy](https://github.com/zyrexxdaddy)).  
Released under the MIT License — see [LICENSE](LICENSE).
