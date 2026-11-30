# ============================================================
# app.py — local web UI for OphthoAI (ophtho_local.py)
# Run with: python app.py, then open http://127.0.0.1:5000
# ============================================================
from flask import Flask, render_template, request, jsonify

import ophtho_local as ophtho
import storage

app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/history")
def history():
    """
    The saved conversation for whatever session is currently active, so
    a page refresh or a server restart doesn't lose it - the assistant's
    own in-memory conversation_history is gone on restart, but the
    SQLite log survives, and get_current_session_id() picks the same
    session back up rather than starting a new one.
    """
    session_id = storage.get_current_session_id()
    return jsonify({"session_id": session_id, "turns": storage.get_session_turns(session_id)})


@app.route("/api/sessions")
def sessions():
    """Past conversations for the sidebar, newest first."""
    current = storage.get_current_session_id()
    return jsonify({"sessions": storage.list_sessions(), "current_session_id": current})


@app.route("/api/sessions/<session_id>/select", methods=["POST"])
def select_session(session_id):
    """
    Makes a past conversation (picked from the sidebar) the active one -
    both in the database (so it's what /api/history and future logging
    point at) and in the assistant's own in-memory state (so a follow-up
    question typed right after resolves against ITS topic, not
    whatever was active before switching).
    """
    storage.select_session(session_id)
    turns = storage.get_session_turns(session_id)
    ophtho.resume_session(turns)
    return jsonify({"status": "ok", "turns": turns})


@app.route("/api/sessions/<session_id>", methods=["DELETE"])
def delete_session(session_id):
    """
    Permanently deletes a past conversation. If it's the one currently
    active, the in-memory topic/history also has to be reset here, not
    just its database rows - otherwise a follow-up question typed right
    after deleting the active conversation would still resolve against
    the topic of a conversation that no longer exists anywhere.
    """
    was_active = session_id == storage.get_current_session_id()
    storage.delete_session(session_id)
    if was_active:
        ophtho.clear_history()
    return jsonify({"status": "ok"})


def _ensure_session_active(session_id):
    """
    Re-syncs the assistant's in-memory topic/history to match the
    conversation THIS request actually belongs to, before answering -
    not whatever conversation some other browser tab left active.

    ophtho_local keeps current_topic/conversation_history as module-level
    state shared by every request, and until this existed, only explicit
    actions (the sidebar's select/new/delete) ever touched it - an
    ordinary chat message just trusted whatever was already loaded.
    Confirmed live this breaks with two tabs open: open a conversation
    about glaucoma, open a second one about uveitis in another tab, then
    switch back to the glaucoma tab and ask a follow-up - the server
    still had uveitis loaded as "current" from the other tab's last
    message, so the follow-up was answered about uveitis and silently
    logged into the uveitis conversation instead of the one on screen.

    Every chat request now names its own session_id (the tab already
    knows this, from page load or its last explicit switch), and this
    reloads that conversation's real state first if it isn't already
    the one loaded - cheap when it's already correct (one id comparison),
    correct regardless of how many tabs are open or how the user
    switches between them.
    """
    if session_id == storage.get_current_session_id():
        return
    storage.select_session(session_id)
    turns = storage.get_session_turns(session_id)
    ophtho.resume_session(turns)


@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    question = (data.get("message") or "").strip()
    session_id = data.get("session_id")
    if not question:
        return jsonify({"error": "Empty message."}), 400
    if session_id:
        _ensure_session_active(session_id)
    try:
        answer = ophtho.ask_ophthalmology_assistant(question)
    except Exception as exc:
        # ask_ophthalmology_assistant already turns a dead Ollama server
        # into a plain-language answer internally - reaching this means
        # something else entirely unexpected broke, so this stays as a
        # last-resort safety net, not the primary error path.
        return jsonify({"error": f"Internal error: {exc}"}), 500
    return jsonify({"answer": answer, "session_id": storage.get_current_session_id()})


@app.route("/api/clear", methods=["POST"])
def clear():
    ophtho.clear_history()
    storage.start_new_session()
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    print("=" * 60)
    print("OphthoAI web UI ready — open http://127.0.0.1:5000")
    print("=" * 60)
    app.run(host="127.0.0.1", port=5000, debug=False, use_reloader=False)
