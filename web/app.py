import os
import urllib.error
import urllib.request

from flask import Flask, Response, request, send_from_directory

app = Flask(__name__)

# Alamat service API (container lain). Dibaca dari environment variable.
API_URL = os.environ.get("API_URL", "http://api:80").rstrip("/")
BASE_DIR = os.path.dirname(os.path.abspath(__file__))


@app.route("/")
def index():
    return send_from_directory(BASE_DIR, "index.html")


@app.route("/health", methods=["GET"])
@app.route("/loans", methods=["GET", "POST"])
@app.route("/loans/<int:loan_id>", methods=["PUT", "DELETE"])
def forward(loan_id=None):
    """Teruskan request ke service API dan kembalikan jawabannya apa adanya."""
    req = urllib.request.Request(
        API_URL + request.full_path.rstrip("?"),
        data=request.get_data() or None,
        method=request.method,
        headers={"Content-Type": request.headers.get("Content-Type", "application/json")},
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            body, status = resp.read(), resp.status
    except urllib.error.HTTPError as err:
        body, status = err.read(), err.code
    except (urllib.error.URLError, TimeoutError):
        return Response('{"error": "Service API tidak dapat dijangkau"}', 502, mimetype="application/json")
    return Response(body, status, mimetype="application/json")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")))
