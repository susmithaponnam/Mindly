import os

from flask import Blueprint, jsonify, request, session
from werkzeug.utils import secure_filename

import database
from utils.mental_ai import analyze_sentiment, predict_journal_emotion

journal_bp = Blueprint('journal', __name__)

# Lines 1-11: Configure the journal blueprint and ensure the media upload folder exists.
UPLOAD_FOLDER = os.environ.get("UPLOAD_FOLDER", os.path.join(database.DATA_DIR, 'media'))
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Lines 14-73: Load journal entries by date, save new text, analyze emotion, and persist uploaded images.
@journal_bp.route('/api/journals', methods=['GET', 'POST'])
def journals():
    if 'user_id' not in session: return jsonify({"error": "Unauthorized"}), 401
    uid = session['user_id']
    
    if request.method == 'GET':
        date = request.args.get('date')
        if date:
            j = database.get_journal_by_date(uid, date)
            if j:
                return jsonify({
                    "id": j["id"],
                    "date": j["date"],
                    "text": j["journal_text"],
                    "emotion": j["emotion"],
                    "emotion_confidence": j.get("emotion_confidence"),
                    "emotion_source": j.get("emotion_source"),
                    "sentiment": j["sentiment"],
                    "images": [j["image1"], j["image2"], j["image3"]]
                })
            return jsonify(None)
        rows = database.get_journals(uid)
        return jsonify([{"id": j["id"], "date": j["date"], "text": j["journal_text"], "emotion": j["emotion"]} for j in rows])
        
    elif request.method == 'POST':
        date = request.form.get('date')
        text = request.form.get('text')
        remove_images = {
            int(slot)
            for slot in (request.form.get('remove_images') or '').split(',')
            if slot.strip().isdigit() and int(slot.strip()) in {1, 2, 3}
        }
        
        if not date or not text:
            return jsonify({"error": "Date and text are required"}), 400
            
        sentiment, detected_label = analyze_sentiment(text)
        emotion_result = predict_journal_emotion(text, sentiment)
        emotion = emotion_result["emotion"]
        
        images = ['', '', '']
        # Handle file uploads
        for i in range(1, 4):
            file = request.files.get(f'image{i}')
            if file and file.filename:
                filename = secure_filename(f"{uid}_{date}_{i}_{file.filename}")
                file.save(os.path.join(UPLOAD_FOLDER, filename))
                images[i-1] = f"/media/{filename}"
                
        database.add_journal(
            uid,
            date,
            text,
            emotion,
            sentiment,
            images[0],
            images[1],
            images[2],
            remove_images=remove_images,
            emotion_confidence=emotion_result["confidence"],
            emotion_source=emotion_result["source"],
        )
        return jsonify(
            {
                "message": "Journal entry saved successfully!",
                "sentiment": detected_label,
                "emotion": emotion,
                "emotion_confidence": emotion_result["confidence"],
                "emotion_source": emotion_result["source"],
            }
        )
