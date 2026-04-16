import os

import joblib
from textblob import TextBlob


# Lines 1-28: Define questionnaire text and emotion-model loading configuration.
PHQ9_QUESTIONS = [
    "Little interest or pleasure in doing things",
    "Feeling down, depressed, or hopeless",
    "Trouble falling or staying asleep, or sleeping too much",
    "Feeling tired or having little energy",
    "Poor appetite or overeating",
    "Feeling bad about yourself or that you have let yourself or your family down",
    "Trouble concentrating on things",
    "Moving or speaking slowly, or being restless",
    "Thoughts that you would be better off dead or hurting yourself",
]


GAD7_QUESTIONS = [
    "Feeling nervous, anxious, or on edge",
    "Not being able to stop or control worrying",
    "Worrying too much about different things",
    "Trouble relaxing",
    "Being so restless that it is hard to sit still",
    "Becoming easily annoyed or irritable",
    "Feeling afraid as if something awful might happen",
]

EMOTION_MODEL_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "models", "emotion_model.joblib")
EMOTION_CONFIDENCE_FLOOR = 0.40
_emotion_model_bundle = None
_emotion_model_load_attempted = False


# Lines 31-47: Sentiment scoring helpers used by journal analysis and trend summaries.
def analyze_sentiment(text):
    score = TextBlob(text).sentiment.polarity
    return score, classify_sentiment(score)


def classify_sentiment(score):
    if score > 0.15:
        return "Positive"
    if score < -0.15:
        return "Negative"
    return "Neutral"


def _phrase_override_emotion(text):
    lowered = text.lower()

    neutral_patterns = [
        "not too bad",
        "not too good",
        "okay, just average",
        "okay just average",
    ]
    if any(pattern in lowered for pattern in neutral_patterns):
        return "Neutral"

    anxious_patterns = [
        "not feeling calm",
        "not feel calm",
        "not calm today",
        "cannot relax",
        "can't relax",
        "unable to relax",
        "on edge",
        "keep worrying",
        "keep overthinking",
        "thoughts are racing",
    ]
    if any(pattern in lowered for pattern in anxious_patterns):
        return "Anxious"

    sad_patterns = [
        "not feeling good",
        "not feel good",
        "don't feel good",
        "do not feel good",
        "feeling not good",
        "not doing well emotionally",
        "not feeling fine",
        "not feeling okay",
        "not feel okay",
        "not okay today",
        "far from okay",
        "want to cry",
    ]
    if any(pattern in lowered for pattern in sad_patterns):
        return "Sad"

    return None


# Lines 50-94: Rule-based emotion inference to support journal tagging when ML is absent or uncertain.
def infer_emotion(text, score):
    lowered = text.lower()
    override = _phrase_override_emotion(text)
    if override:
        return override
    if any(word in lowered for word in ["anxious", "panic", "worried", "stress"]):
        return "Anxious"
    if any(word in lowered for word in ["sad", "cry", "empty", "low", "alone"]):
        return "Sad"
    if any(word in lowered for word in ["angry", "frustrated", "annoyed"]):
        return "Angry"
    if any(word in lowered for word in ["happy", "grateful", "joy", "excited", "calm"]):
        return "Happy"
    if score < -0.2:
        return "Sad"
    if score > 0.2:
        return "Happy"
    return "Neutral"


# Lines 97-112: Load the trained emotion model once and reuse it across requests.
def _load_emotion_model():
    global _emotion_model_bundle, _emotion_model_load_attempted
    if _emotion_model_bundle is not None:
        return _emotion_model_bundle
    if _emotion_model_load_attempted:
        return None
    _emotion_model_load_attempted = True
    if not os.path.exists(EMOTION_MODEL_PATH):
        return None
    try:
        _emotion_model_bundle = joblib.load(EMOTION_MODEL_PATH)
    except Exception:
        _emotion_model_bundle = None
    return _emotion_model_bundle


# Lines 115-148: Predict the journal emotion using ML first, then fall back to rules if needed.
def predict_journal_emotion(text, score=None):
    score = 0 if score is None else score
    override = _phrase_override_emotion(text)
    if override:
        return {
            "emotion": override,
            "confidence": 1.0,
            "source": "rules",
        }
    bundle = _load_emotion_model()
    if bundle:
        model = bundle.get("model")
        labels = bundle.get("labels", [])
        if model is not None and hasattr(model, "predict"):
            try:
                sample = [[text]]
                predicted_label = model.predict(sample)[0]
                confidence = None
                if hasattr(model, "predict_proba"):
                    probabilities = model.predict_proba(sample)[0]
                    confidence = float(max(probabilities))
                    label_index = int(probabilities.argmax())
                    if labels and 0 <= label_index < len(labels):
                        predicted_label = labels[label_index]
                if confidence is None or confidence >= EMOTION_CONFIDENCE_FLOOR:
                    return {
                        "emotion": predicted_label,
                        "confidence": round(confidence or 0.0, 4),
                        "source": "ml",
                    }
            except Exception:
                pass

    return {
        "emotion": infer_emotion(text, score),
        "confidence": 0.0,
        "source": "rules",
    }


# Lines 151-186: Score PHQ-9 and GAD-7 assessments and derive user-facing risk labels.
def score_assessment(phq9_answers, gad7_answers):
    phq9_score = sum(int(value) for value in phq9_answers)
    gad7_score = sum(int(value) for value in gad7_answers)
    total_score = phq9_score + gad7_score

    depression_risk = "Minimal"
    if phq9_score >= 20:
        depression_risk = "Severe"
    elif phq9_score >= 15:
        depression_risk = "Moderately Severe"
    elif phq9_score >= 10:
        depression_risk = "Moderate"
    elif phq9_score >= 5:
        depression_risk = "Mild"

    anxiety_risk = "Minimal"
    if gad7_score >= 15:
        anxiety_risk = "Severe"
    elif gad7_score >= 10:
        anxiety_risk = "Moderate"
    elif gad7_score >= 5:
        anxiety_risk = "Mild"

    overall_risk = "Low"
    if phq9_score >= 15 or gad7_score >= 15:
        overall_risk = "High"
    elif phq9_score >= 10 or gad7_score >= 10:
        overall_risk = "Moderate"

    note = "Maintain your routine and keep monitoring your mood."
    if overall_risk == "Moderate":
        note = "Try low-pressure routines, journaling, and grounding exercises this week."
    if overall_risk == "High":
        note = "Please consider professional mental health support and stronger day-to-day support."

    return {
        "phq9_score": phq9_score,
        "gad7_score": gad7_score,
        "total_score": total_score,
        "depression_risk": depression_risk,
        "anxiety_risk": anxiety_risk,
        "overall_risk": overall_risk,
        "note": note,
    }

# Lines 189-206: Estimate near-term mood risk from journals, habits, assessments, and sentiment ratios.
def mood_prediction(journals, habit_summary, assessments, sentiment_percentages):
    score = 55
    if journals:
        recent_sentiments = [journal["sentiment"] or 0 for journal in journals[-5:]]
        score += sum(recent_sentiments) * 10 / max(len(recent_sentiments), 1)
    if assessments:
        latest = assessments[-1]
        score -= latest["score"] * 0.8
    score += habit_summary["completion_rate"] * 0.2
    score -= sentiment_percentages["negative"] * 0.25
    score = max(0, min(100, round(score)))

    risk = "Low"
    if score < 40:
        risk = "High"
    elif score < 65:
        risk = "Moderate"

    insight = "Your current routines suggest a stable mood trend."
    if risk == "Moderate":
        insight = "Tomorrow may feel emotionally mixed. Keeping structure around sleep and habits will help."
    if risk == "High":
        insight = "There are signals of a possible mood dip. Prioritize lighter goals, support, and calming routines."
    return {"score": score, "risk": risk, "insight": insight}


# Lines 209-247: Build personalized recommendation cards from risk level, sentiment, and habit consistency.
def recommendation_bundle(risk_level, last_sentiment, habit_summary, predicted_mood):
    suggestions = []
    if risk_level == "High":
        suggestions.append({
            "type": "Support",
            "title": "Professional help is worth considering",
            "desc": "Your recent indicators are elevated. A counselor, therapist, or helpline can add real support."
        })
        suggestions.append({
            "type": "Grounding",
            "title": "Try a 4-7-8 breathing cycle",
            "desc": "Use four rounds whenever your mind feels flooded or restless."
        })
    elif risk_level == "Moderate":
        suggestions.append({
            "type": "Routine",
            "title": "Use journaling prompts tonight",
            "desc": "Write what is stressing you, what you can control, and one small step for tomorrow."
        })
        suggestions.append({
            "type": "Recovery",
            "title": "Protect your sleep window",
            "desc": "A predictable sleep routine can reduce next-day anxiety and irritability."
        })
    else:
        suggestions.append({
            "type": "Maintenance",
            "title": "Keep your current routine going",
            "desc": "Your indicators look stable. Consistency is currently your best strategy."
        })

    if last_sentiment == "Negative":
        suggestions.append({
            "type": "Emotion",
            "title": "Take a self-compassion pause",
            "desc": "Name what you are feeling and answer yourself as you would answer a close friend."
        })

    if habit_summary["completion_rate"] < 50:
        suggestions.append({
            "type": "Motivation",
            "title": "Shrink the goal for one week",
            "desc": "Reduce habit difficulty temporarily so momentum comes back before intensity does."
        })

    if predicted_mood["risk"] == "High":
        suggestions.append({
            "type": "Planning",
            "title": "Lower tomorrow's pressure",
            "desc": "Plan one essential task, one health habit, and one safe person to contact."
        })

    return suggestions
