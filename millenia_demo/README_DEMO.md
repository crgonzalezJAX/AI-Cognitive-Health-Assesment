# Option B: Live Demo App

A presentation-ready front end for the Cognitive Health Assessment project.
It lives in its own `demo/` folder and **does not change any original file**.
It reuses `data_utils.py`, `prompts.py`, the Excel dataset, and the notes from the main folder.

## What it adds
- Dataset preloaded (no upload step)
- Clinical notes + handwritten notes load correctly
- **Try it yourself**: anyone can enter a fictional profile and ask Millenia
- QR code + access code for a live audience demo
- Handwritten-note OCR pre-computed into `ocr_cache.json` (same easyocr settings),
  so the hosted demo doesn't need PyTorch

## Run locally
```
cd demo
pip install -r requirements.txt
copy .streamlit\secrets.toml.example .streamlit\secrets.toml   (then add your key)
streamlit run demo_app.py
```

## Deploy (Streamlit Community Cloud)
Main file path: `demo/demo_app.py`. Paste secrets in the app's Settings → Secrets.
