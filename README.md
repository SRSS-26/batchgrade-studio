# BatchGrade Studio

**Edit once, apply to all.** A free, offline batch photo editor: pick a look, tune it on one photo, then grade, watermark, resize and export a whole folder in one go.

Your photos never leave your device. There is no upload, no account and no server.

![BatchGrade Studio](docs/screenshot.png)

> ⭐ Want more looks? **[Get the Pro Preset Pack](https://buy.polar.sh/polar_cl_8OLuKtACsp2WbbUrmF5QBywhrhxH1gqTumLKE2d8U8q)**: 12 premium presets, one-time purchase.

## Features

- **15 presets**, including Hasselblad-inspired looks (HB Natural, HB Portrait, HB Film Curve, HB HDR), an iPhone-style Smart HDR look, Cinematic, Golden Hour, Cool Film, B&W, Vintage, Vivid, Matte, Emerald and Noir
- **Fine adjustments:** brightness, contrast, saturation, warmth, sharpness, vignette, highlights and shadows recovery
- **Retouch:** skin smoothing (skin tones only, so eyes and edges stay sharp), film grain, one-tap auto-enhance
- **Watermark:** text, position, size and opacity
- **Export:** resize, JPEG / WebP / PNG with quality control, and a ZIP of the whole batch
- **Before/after split preview** with a filmstrip of every photo

> The "HB" and "iPhone" presets are emulations of those looks, based on how their colour science is publicly described. They are not affiliated with or endorsed by Hasselblad or Apple.

## Preset packs

Add more looks by loading a **preset pack**, a small `.json` file:

- **Browser/phone:** Presets → **+ Load preset pack (.json)**. The app remembers it.
- **Python:** `python batch_grade.py in/ out/ --preset-file pack.json --preset soft-daylight`

Try the free [sample pack](presets/free-sample-pack.json), or make your own with the [preset format guide](presets/PRESET_FORMAT.md).

### ⭐ BatchGrade Pro Preset Pack

12 premium looks: Wedding Airy, Wedding Classic, Portrait Warm, Portrait Clean, Street Gritty, Teal & Orange, Food Fresh, Landscape Vivid, Landscape Moody, Warm Film 400, Slide Film and B&W Silver. It's a one-time purchase, works in both the app and Python, and supports this free project.

[![Buy BatchGrade Pro](https://img.shields.io/badge/Buy%20BatchGrade%20Pro-12%20presets-f0a53c?style=for-the-badge)](https://buy.polar.sh/polar_cl_8OLuKtACsp2WbbUrmF5QBywhrhxH1gqTumLKE2d8U8q)

## Three ways to use it

### 1. In your browser
Download [`app/`](app) and open `app/index.html` in Chrome, Edge or Firefox. That's it.

### 2. As a phone app (PWA)
Host the `app/` folder on any static host (GitHub Pages, Netlify Drop), open the address on your phone in Chrome, then tap **⋮ → Add to Home screen**. It installs with its own icon and works offline after the first visit.

### 3. Python command line, for big folders
```bash
cd python
pip install -r requirements.txt
python batch_grade.py photos/ out/ --preset hncs --auto --shadows 20 --skin-smooth 30 --grain 10
python batch_grade.py photos/ out/ --preset cinematic --width 1920 --quality 85 --watermark "© Your Name 2026"
python batch_grade.py --help   # every option
python batch_grade.py --list-presets
```

## Contributing

Bug reports, new presets and translations are welcome. Open an issue first for anything big.

## License

MIT, see [LICENSE](LICENSE). Bundles [JSZip](https://stuk.github.io/jszip/) (MIT, see `app/jszip-LICENSE.md`).

<sub>Design & Developed By S-RAHMAN</sub>
