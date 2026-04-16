import re

from flask import Blueprint, jsonify, session

import database
from utils.mental_ai import mood_prediction, recommendation_bundle

analytics_bp = Blueprint("analytics", __name__)


# Lines 1-49: Helper functions to summarize journal sentiment, keywords, and the latest mood label.
def _journal_sentiment_trend(journals):
    grouped = {}
    for journal in journals:
        sentiment = journal.get("sentiment")
        if sentiment is None:
            continue
        if sentiment > 0.15:
            label = "Positive"
        elif sentiment < -0.15:
            label = "Negative"
        else:
            label = "Neutral"
        week_start = journal["date"]
        grouped.setdefault(week_start, {"Positive": 0, "Negative": 0, "Neutral": 0})
        grouped[week_start][label] += 1
    return grouped


def _common_words_from_journals(journals, top_n=8):
    stop_words = {
        "the", "and", "that", "this", "with", "have", "about", "just", "been", "feel",
        "today", "from", "your", "what", "when", "they", "them", "then", "were", "there",
        "would", "could", "should", "into", "because", "really", "very", "like", "dont",
        "want", "much", "more", "been", "im", "ive",
    }
    counter = {}
    for journal in journals:
        text = (journal.get("journal_text") or "").lower()
        for token in re.findall(r"\b[a-zA-Z']+\b", text):
            if len(token) <= 2 or token in stop_words:
                continue
            counter[token] = counter.get(token, 0) + 1
    return sorted(counter.items(), key=lambda item: item[1], reverse=True)[:top_n]


def _latest_journal_sentiment_label(journals):
    for journal in reversed(journals):
        sentiment = journal.get("sentiment")
        if sentiment is None:
            continue
        if sentiment > 0.15:
            return "Positive"
        if sentiment < -0.15:
            return "Negative"
        return "Neutral"
    return "Neutral"


# Lines 59-87: Build cross-feature analytics from journals, habits, assessments, and sentiment history.
@analytics_bp.route("/api/analytics", methods=["GET"])
def get_analytics():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401

    user_id = session["user_id"]
    journals = database.get_journals(user_id)
    assessments = database.get_assessments(user_id)
    habit_summary = database.get_habit_completion_summary(user_id)
    counts, percentages = database.get_sentiment_summary(user_id)
    weekly_breakdown = _journal_sentiment_trend(journals)
    predicted = mood_prediction(journals, habit_summary, assessments, percentages)

    latest_risk = assessments[-1]["risk_level"] if assessments else "Low"
    last_sentiment = _latest_journal_sentiment_label(journals)

    return jsonify(
        {
            "sentiment_counts": counts,
            "sentiment_percentages": percentages,
            "weekly_sentiment_trend": [
                {
                    "week_start": week_start,
                    "positive": values["Positive"],
                    "negative": values["Negative"],
                    "neutral": values["Neutral"],
                }
                for week_start, values in sorted(weekly_breakdown.items())
            ],
            "most_common_words": [{"word": word, "count": count} for word, count in _common_words_from_journals(journals)],
            "habit_summary": habit_summary,
            "mood_prediction": predicted,
            "recommendations": recommendation_bundle(latest_risk, last_sentiment, habit_summary, predicted),
        }
    )


# Lines 90-109: Predict future mood risk from recent mental health and routine data.
@analytics_bp.route("/api/predict_mood", methods=["GET"])
def predict_mood():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401

    user_id = session["user_id"]
    journals = database.get_journals(user_id)
    assessments = database.get_assessments(user_id)
    _, percentages = database.get_sentiment_summary(user_id)
    habit_summary = database.get_habit_completion_summary(user_id)
    prediction = mood_prediction(journals, habit_summary, assessments, percentages)
    return jsonify(
        {
            "predicted_risk_level": prediction["risk"],
            "prediction_score": prediction["score"],
            "prediction_insight": prediction["insight"],
        }
    )


# Lines 112-134: Generate personalized recommendation cards for the website recommendations view.
@analytics_bp.route("/api/recommendations", methods=["GET"])
def recommendations():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401

    user_id = session["user_id"]
    journals = database.get_journals(user_id)
    assessments = database.get_assessments(user_id)
    _, percentages = database.get_sentiment_summary(user_id)
    habit_summary = database.get_habit_completion_summary(user_id)

    latest_risk = assessments[-1]["risk_level"] if assessments else "Low"
    last_sentiment = _latest_journal_sentiment_label(journals)
    prediction = mood_prediction(journals, habit_summary, assessments, percentages)

    return jsonify(
        {
            "current_risk": latest_risk,
            "predicted_mood": prediction,
            "suggestions": recommendation_bundle(latest_risk, last_sentiment, habit_summary, prediction),
        }
    )
