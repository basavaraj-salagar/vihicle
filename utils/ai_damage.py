import base64
import json
import mimetypes
import os
import requests
from flask import current_app


PRELIMINARY_NOTICE = (
    "Preliminary AI visual assessment only. A certified mechanic must inspect the "
    "vehicle in person before final repair scope or pricing is confirmed."
)


def analyze_vehicle_damage(relative_image_path: str) -> dict:
    """
    Analyze a vehicle damage image using the configured Gemini Vision API.
    If no API key is configured, returns an honest unconfigured response without
    fabricating AI results.
    """
    api_key = current_app.config.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return {
            "connected": False,
            "status": "not_configured",
            "message": "AI vision model is not connected (GEMINI_API_KEY not set). Image saved for manual mechanic inspection.",
            "preliminary_notice": PRELIMINARY_NOTICE,
            "detections": [],
        }

    abs_path = os.path.join(current_app.config["UPLOAD_FOLDER"], relative_image_path)
    if not os.path.exists(abs_path):
        return {
            "connected": False,
            "status": "error",
            "message": "Uploaded image file could not be located for analysis.",
            "preliminary_notice": PRELIMINARY_NOTICE,
            "detections": [],
        }

    mime_type, _ = mimetypes.guess_type(abs_path)
    mime_type = mime_type or "image/jpeg"
    with open(abs_path, "rb") as f:
        img_b64 = base64.b64encode(f.read()).decode("utf-8")

    model = current_app.config.get("GEMINI_VISION_MODEL", "gemini-2.5-flash")
    endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"

    prompt = (
        "You are an automotive damage inspection assistant. Inspect the uploaded vehicle photo "
        "and return ONLY valid JSON with keys: "
        '{"is_vehicle_photo": bool, "summary": str, '
        '"detections": [{"area": str, "damage_type": str, "severity": "Minor|Moderate|Severe", "confidence": float}], '
        '"recommended_services": [str]}. '
        "Confidence must be between 0.0 and 1.0. If no damage is visible, return an empty detections list."
    )

    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt},
                    {"inline_data": {"mime_type": mime_type, "data": img_b64}},
                ]
            }
        ],
        "generationConfig": {"responseMimeType": "application/json"},
    }

    try:
        resp = requests.post(endpoint, json=payload, timeout=25)
        resp.raise_for_status()
        data = resp.json()
        raw_text = data["candidates"][0]["content"]["parts"][0]["text"]
        parsed = json.loads(raw_text)
        return {
            "connected": True,
            "status": "completed",
            "model": model,
            "summary": parsed.get("summary", "Visual inspection completed."),
            "is_vehicle_photo": parsed.get("is_vehicle_photo", True),
            "detections": parsed.get("detections", []),
            "recommended_services": parsed.get("recommended_services", []),
            "preliminary_notice": PRELIMINARY_NOTICE,
        }
    except Exception as exc:
        return {
            "connected": True,
            "status": "error",
            "message": f"AI vision request failed: {str(exc)[:180]}",
            "preliminary_notice": PRELIMINARY_NOTICE,
            "detections": [],
        }
