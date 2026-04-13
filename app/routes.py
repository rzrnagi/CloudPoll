from flask import request, jsonify, send_from_directory, abort
import os
from app import app
from app import models


# ------------------------------------------------------------------
# SPA entry point — serve React's index.html for all non-API routes
# ------------------------------------------------------------------
DIST = os.path.join(os.path.dirname(__file__), "..", "static", "dist")


@app.route("/", defaults={"path": ""})
@app.route("/<path:path>")
def spa(path: str):
    """Serve static assets from the Vite build, fall back to index.html."""
    index = os.path.join(DIST, "index.html")
    if not os.path.isfile(index):
        return (
            "<h2>Frontend not built</h2>"
            "<p>Run <code>cd frontend && npm install && npm run build</code></p>"
            "<p>Or open <strong>http://localhost:5173</strong> (Vite dev server) instead.</p>"
        ), 200
    target = os.path.join(DIST, path)
    if path and os.path.isfile(target):
        return send_from_directory(DIST, path)
    return send_from_directory(DIST, "index.html")


# ------------------------------------------------------------------
# JSON API
# ------------------------------------------------------------------

@app.route("/api/poll", methods=["POST"])
def api_create_poll():
    data = request.get_json(force=True)
    question = (data.get("question") or "").strip()
    options = [o.strip() for o in (data.get("options") or []) if str(o).strip()]

    if not question:
        return jsonify({"error": "question is required"}), 400
    if len(options) < 2:
        return jsonify({"error": "at least 2 options required"}), 400
    if len(options) > 8:
        return jsonify({"error": "max 8 options allowed"}), 400

    creator_ip = request.headers.get("X-Forwarded-For", request.remote_addr)
    poll = models.create_poll(question, options, creator_ip)
    return jsonify({"poll_id": poll["poll_id"]}), 201


@app.route("/api/poll/<poll_id>", methods=["GET"])
def api_get_poll(poll_id: str):
    poll = models.get_poll(poll_id)
    if not poll:
        return jsonify({"error": "Poll not found"}), 404
    return jsonify({
        "poll_id": poll["poll_id"],
        "question": poll["question"],
        "options": poll["options"],
        "created_at": poll["created_at"],
        "expires_at": poll["expires_at"],
    })


@app.route("/api/poll/<poll_id>/results", methods=["GET"])
def api_get_results(poll_id: str):
    poll = models.get_poll(poll_id)
    if not poll:
        return jsonify({"error": "Poll not found"}), 404
    tally = models.tally_votes(poll_id, poll["options"])
    analytics = models.get_analytics_from_s3(poll_id)
    return jsonify({
        "poll_id": poll_id,
        "question": poll["question"],
        "options": poll["options"],
        "counts": tally["counts"],
        "total": tally["total"],
        "flagged_votes": analytics.get("flagged_votes", 0) if analytics else 0,
    })


@app.route("/api/poll/<poll_id>/vote", methods=["POST"])
def api_cast_vote(poll_id: str):
    poll = models.get_poll(poll_id)
    if not poll:
        return jsonify({"error": "Poll not found"}), 404

    data = request.get_json(force=True)
    try:
        option_index = int(data.get("option_index", -1))
    except (TypeError, ValueError):
        return jsonify({"error": "invalid option_index"}), 400

    if option_index < 0 or option_index >= len(poll["options"]):
        return jsonify({"error": "option_index out of range"}), 400

    voter_ip = request.headers.get("X-Forwarded-For", request.remote_addr)
    models.cast_vote(poll_id, option_index, voter_ip)
    return jsonify({"ok": True})
