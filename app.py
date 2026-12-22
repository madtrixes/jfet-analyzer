"""Lab 06: FET Bias & Q-Point Analyzer Flask Web Server."""

from __future__ import annotations
import sys
from pathlib import Path
from typing import Any
from flask import Flask, render_template, request, jsonify

# Add project root to path for reliable imports
sys.path.insert(0, str(Path(__file__).resolve().parent))

from src.fet_calc import (
    SUPPORTED_TOPOLOGIES,
    REFERENCE_PRESETS,
    analyze_fet,
)

app = Flask(__name__)


@app.route("/")
def index():
    """Render main interactive engineering dashboard."""
    return render_template(
        "index.html",
        topologies=SUPPORTED_TOPOLOGIES,
        presets=REFERENCE_PRESETS,
    )


@app.route("/api/analyze", methods=["POST"])
def api_analyze():
    """Execute DC bias & Q-point analysis on requested FET configuration."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Malformed request. Expected JSON object."}), 400

    device = data.get("device")
    bias = data.get("bias")
    params = data.get("params")

    if not device or not isinstance(device, str):
        return jsonify({"error": "Missing or invalid 'device' field."}), 400

    if not bias or not isinstance(bias, str):
        return jsonify({"error": "Missing or invalid 'bias' field."}), 400

    if not isinstance(params, dict):
        return jsonify({"error": "Missing or invalid 'params' dictionary."}), 400

    try:
        result = analyze_fet(device.strip(), bias.strip(), params)
        return jsonify(result)
    except Exception as exc:
        return jsonify({
            "error": "Unexpected calculation error",
            "message": str(exc),
        }), 400


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
