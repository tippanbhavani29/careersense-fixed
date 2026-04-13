from flask import Blueprint, session, jsonify, request

skills_bp = Blueprint("skills", __name__)

@skills_bp.route("/skills", methods=["GET"])
def get_skills():
    return jsonify({
        "skills": session.get("skills", [])
    })

@skills_bp.route("/skills", methods=["POST"])
def update_skills():
    data = request.json
    new_skills = data.get("skills", [])

    if "skills" not in session:
        session["skills"] = []

    session["skills"] = list(set(session["skills"] + new_skills))

    return jsonify({"success": True})