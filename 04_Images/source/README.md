# Image sources

`Cover.png` (1600 × 600, the README banner) and `GitHub social preview.png` (1280 × 640) are rendered from the HTML files here with headless Microsoft Edge (Chrome works the same way):

```bash
msedge --headless=new --hide-scrollbars --force-device-scale-factor=1 --virtual-time-budget=8000 \
  --screenshot=cover.png --window-size=1600,600 file:///<path>/cover.html
msedge --headless=new --hide-scrollbars --force-device-scale-factor=1 --virtual-time-budget=8000 \
  --screenshot=social.png --window-size=1280,640 file:///<path>/social.html
```

* **Numbers** come from the analysis report: D's gain by field type (+0.49, +0.51, +0.59 t/ha), field counts (62, 128, 207) and the −9% for targeted advice *[NB04 §4; NB03 §7; NB06 §3]*.
* **Photos** (`photo_cover.jpg`, `photo_social.jpg`) are crops of `presentation_background.png` from the project 1 repository (`maize-yield-optimization/04_Images/`), so the two projects share one visual family.
* **Fonts:** DM Serif Display and Inter (Google Fonts, loaded when rendering).
* **Colours:** the same dark green (#1f4a2c) and gold (#e0a52c) as project 1's cover.
