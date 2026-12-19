from io import BytesIO
from flask import Flask, request, jsonify
from flask_cors import CORS
from PIL import Image
import pytesseract
import argostranslate.package
import argostranslate.translate

app = Flask(__name__)
CORS(app)

def ensure_ar_en_model():
    installed = argostranslate.translate.get_installed_languages()
    ar = next((l for l in installed if l.code == "ar"), None)
    en = next((l for l in installed if l.code == "en"), None)
    if ar and en and ar.get_translation(en):
        return

    argostranslate.package.update_package_index()
    available = argostranslate.package.get_available_packages()
    pkg = next((p for p in available if p.from_code == "ar" and p.to_code == "en"), None)
    if pkg:
        path = pkg.download()
        argostranslate.package.install_from_path(path)

ensure_ar_en_model()

def translate_ar_to_en(text: str) -> str:
    text = (text or "").strip()
    if not text:
        return ""
    installed = argostranslate.translate.get_installed_languages()
    ar = next((l for l in installed if l.code == "ar"), None)
    en = next((l for l in installed if l.code == "en"), None)
    if not ar or not en:
        raise RuntimeError("ar->en package not installed.")
    translator = ar.get_translation(en)
    return translator.translate(text)

@app.post("/translate")
def translate():
    data = request.get_json(force=True) or {}
    text = (data.get("q") or "").strip()
    if not text:
        return jsonify({"translatedText": ""})
    try:
        return jsonify({"translatedText": translate_ar_to_en(text)})
    except Exception as e:
        return jsonify({"translatedText": str(e)}), 500

@app.post("/ocr-translate")
def ocr_translate():
    file = request.files.get("image")
    if not file:
        return jsonify({"extractedText": "", "translatedText": "لم يتم إرسال صورة."}), 400

    try:
        img = Image.open(BytesIO(file.read())).convert("RGB")
        extracted_text = pytesseract.image_to_string(img, lang="ara").strip()
        translated_text = translate_ar_to_en(extracted_text) if extracted_text else ""
        return jsonify({
            "extractedText": extracted_text,
            "translatedText": translated_text
        })
    except Exception as e:
        return jsonify({
            "extractedText": "",
            "translatedText": f"خطأ في قراءة الصورة أو الترجمة: {e}"
        }), 500

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
