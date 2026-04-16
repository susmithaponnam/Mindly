from datetime import datetime

from flask import Blueprint, jsonify, request, session

import database
from utils.mental_ai import GAD7_QUESTIONS, PHQ9_QUESTIONS, score_assessment

assessment_bp = Blueprint("assessment", __name__)


# Lines 1-24: Expose PHQ-9 and GAD-7 questions plus the frontend scoring options.
@assessment_bp.route("/api/assessment/questions", methods=["GET"])
def assessment_questions():
    return jsonify(
        {
            "phq9": [{"id": index + 1, "text": text} for index, text in enumerate(PHQ9_QUESTIONS)],
            "gad7": [{"id": index + 1, "text": text} for index, text in enumerate(GAD7_QUESTIONS)],
            "options": [
                {"value": 0, "label": "Not at all"},
                {"value": 1, "label": "Several days"},
                {"value": 2, "label": "More than half the days"},
                {"value": 3, "label": "Nearly every day"},
            ],
        }
    )


# Lines 27-79: Save completed assessments, calculate risk, and return assessment history.
@assessment_bp.route("/api/assessment", methods=["GET", "POST"])
def assessment():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401

    user_id = session["user_id"]
    if request.method == "GET":
        rows = database.get_assessments(user_id)
        return jsonify(
            [
                {
                    "id": row["id"],
                    "date": row["date"],
                    "score": row["score"],
                    "risk_level": row["risk_level"],
                    "phq9_score": row["phq9_score"],
                    "gad7_score": row["gad7_score"],
                    "note": row["recommendation_note"],
                }
                for row in rows
            ]
        )

    data = request.get_json(silent=True) or {}
    phq9_answers = data.get("phq9_answers")
    gad7_answers = data.get("gad7_answers")

    if phq9_answers is None or gad7_answers is None:
        legacy_score = int(data.get("score", 0))
        risk = "Low"
        if legacy_score >= 35:
            risk = "High"
        elif legacy_score >= 20:
            risk = "Moderate"
        database.add_assessment(
            user_id,
            datetime.utcnow().strftime("%Y-%m-%d"),
            legacy_score,
            risk,
            answers={"legacy_score": legacy_score},
            note="Legacy assessment submission recorded.",
        )
        return jsonify({"message": "Assessment saved", "risk": risk, "score": legacy_score})

    if len(phq9_answers) != len(PHQ9_QUESTIONS) or len(gad7_answers) != len(GAD7_QUESTIONS):
        return jsonify({"error": "Assessment answers are incomplete"}), 400

    result = score_assessment(phq9_answers, gad7_answers)
    database.add_assessment(
        user_id,
        datetime.utcnow().strftime("%Y-%m-%d"),
        result["total_score"],
        result["overall_risk"],
        phq9_score=result["phq9_score"],
        gad7_score=result["gad7_score"],
        answers={"phq9": phq9_answers, "gad7": gad7_answers},
        note=result["note"],
    )

    return jsonify(
        {
            "message": "Assessment saved",
            "risk": result["overall_risk"],
            "score": result["total_score"],
            "phq9_score": result["phq9_score"],
            "gad7_score": result["gad7_score"],
            "depression_risk": result["depression_risk"],
            "anxiety_risk": result["anxiety_risk"],
            "note": result["note"],
        }
    )
