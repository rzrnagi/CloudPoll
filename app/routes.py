from flask import render_template, request, redirect, url_for, jsonify, abort
from app import app
from app import models


@app.route("/", methods=["GET"])
def index():
    return render_template("index.html")


@app.route("/poll", methods=["POST"])
def create_poll():
    question = request.form.get("question", "").strip()
    options = [o.strip() for o in request.form.getlist("options") if o.strip()]

    if not question or len(options) < 2:
        return render_template("index.html", error="Please provide a question and at least 2 options.")

    creator_ip = request.headers.get("X-Forwarded-For", request.remote_addr)
    poll = models.create_poll(question, options, creator_ip)
    return redirect(url_for("view_poll", poll_id=poll["poll_id"]))


@app.route("/poll/<poll_id>", methods=["GET"])
def view_poll(poll_id):
    poll = models.get_poll(poll_id)
    if not poll:
        abort(404)
    tally = models.tally_votes(poll_id, poll["options"])
    return render_template("poll.html", poll=poll, tally=tally)


@app.route("/poll/<poll_id>/vote", methods=["POST"])
def cast_vote(poll_id):
    poll = models.get_poll(poll_id)
    if not poll:
        abort(404)

    try:
        option_index = int(request.form.get("option_index", -1))
    except ValueError:
        option_index = -1

    if option_index < 0 or option_index >= len(poll["options"]):
        abort(400)

    voter_ip = request.headers.get("X-Forwarded-For", request.remote_addr)
    models.cast_vote(poll_id, option_index, voter_ip)
    return redirect(url_for("results", poll_id=poll_id))


@app.route("/poll/<poll_id>/results", methods=["GET"])
def results(poll_id):
    poll = models.get_poll(poll_id)
    if not poll:
        abort(404)
    tally = models.tally_votes(poll_id, poll["options"])
    analytics = models.get_analytics_from_s3(poll_id)
    return render_template("results.html", poll=poll, tally=tally, analytics=analytics)


@app.route("/api/poll/<poll_id>", methods=["GET"])
def api_poll_results(poll_id):
    poll = models.get_poll(poll_id)
    if not poll:
        return jsonify({"error": "Poll not found"}), 404
    tally = models.tally_votes(poll_id, poll["options"])
    return jsonify({
        "poll_id": poll_id,
        "question": poll["question"],
        "options": poll["options"],
        "counts": tally["counts"],
        "total": tally["total"],
    })


@app.errorhandler(404)
def not_found(e):
    return render_template("404.html"), 404
