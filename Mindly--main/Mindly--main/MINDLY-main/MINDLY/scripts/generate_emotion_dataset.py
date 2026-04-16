import csv
import random
from pathlib import Path


# Lines 1-10: Configure the output dataset path and balanced sample generation settings.
BASE_DIR = Path(__file__).resolve().parents[1]
OUTPUT_PATH = BASE_DIR / "training" / "emotion_training_data.csv"
SAMPLES_PER_LABEL = 220
RANDOM_SEED = 42


# Lines 13-26: Build reusable sentence templates and normalize training text rows.
def _build_sentences(prefixes, feelings, closers, reasons):
    rows = []
    for prefix in prefixes:
        for feeling in feelings:
            for closer in closers:
                rows.append(f"{prefix} {feeling} {closer}".strip())
                for reason in reasons:
                    rows.append(f"{prefix} {feeling} {closer} {reason}".strip())
    return rows


def _normalize(text):
    return " ".join(text.split())


# Lines 29-219: Create synthetic labeled emotion samples for happy, sad, anxious, angry, and neutral classes.
def label_samples():
    happy = _build_sentences(
        prefixes=[
            "I feel",
            "I am feeling",
            "Today I feel",
            "This evening I feel",
            "Right now I feel",
            "Honestly I feel",
            "For once I feel",
        ],
        feelings=[
            "happy",
            "good",
            "really good",
            "calm and happy",
            "grateful",
            "cheerful",
            "peaceful",
            "hopeful",
            "optimistic",
            "lighter",
            "more joyful",
            "steady and positive",
            "comforted",
            "safe and relaxed",
        ],
        closers=[
            "today",
            "right now",
            "this morning",
            "tonight",
            "after everything",
            "for the first time in days",
            "for no major reason",
        ],
        reasons=[
            "because things are finally working out",
            "after talking to someone I trust",
            "after getting good rest",
            "because I handled the day well",
            "after spending time with family",
            "because my mind feels clear",
            "and I want to keep this feeling",
            "and it feels genuine",
        ],
    )

    sad = _build_sentences(
        prefixes=[
            "I feel",
            "I am feeling",
            "Today I feel",
            "This evening I feel",
            "Right now I feel",
            "Lately I feel",
            "Honestly I feel",
        ],
        feelings=[
            "sad",
            "down",
            "very low",
            "empty",
            "hopeless",
            "emotionally heavy",
            "broken",
            "drained and sad",
            "like crying",
            "not good",
            "not okay",
            "far from okay",
            "worn out and low",
            "deeply hurt",
        ],
        closers=[
            "today",
            "right now",
            "tonight",
            "this whole week",
            "after everything",
            "and I cannot shake it",
            "and it keeps getting worse",
        ],
        reasons=[
            "because nothing feels right",
            "and I do not have energy left",
            "because I feel alone",
            "and I just want to cry",
            "because everything feels heavy",
            "and I cannot find comfort",
            "because I am tired of pretending",
            "and I wish this pain would stop",
        ],
    )
    sad += [
        "I am not feeling good today",
        "I am feeling not good today",
        "I do not feel good today",
        "I don't feel good today",
        "I am not okay today",
        "I am feeling low and not good today",
        "I am not feeling fine today",
        "Today I am not feeling okay at all",
        "I feel bad and not good today",
        "I am not doing well emotionally today",
    ]

    anxious = _build_sentences(
        prefixes=[
            "I feel",
            "I am feeling",
            "Today I feel",
            "Right now I feel",
            "This evening I feel",
            "Since morning I feel",
            "Honestly I feel",
        ],
        feelings=[
            "anxious",
            "worried",
            "tense",
            "very nervous",
            "on edge",
            "restless",
            "unable to relax",
            "stressed and scared",
            "overwhelmed and worried",
            "mentally crowded",
            "like my thoughts are racing",
            "uneasy",
            "panicky",
            "not calm at all",
        ],
        closers=[
            "today",
            "right now",
            "about tomorrow",
            "about my work",
            "about everything",
            "and I cannot settle down",
            "and my chest feels tight",
        ],
        reasons=[
            "because my mind will not slow down",
            "because I keep overthinking",
            "and I am expecting the worst",
            "because everything feels uncertain",
            "and I cannot stop worrying",
            "because even small things feel huge",
            "and I am struggling to breathe calmly",
            "because I feel unsafe inside my own thoughts",
        ],
    )
    anxious += [
        "I am not feeling calm today",
        "I do not feel calm today",
        "I am not relaxed today",
        "I can't relax today",
        "I am worried and not feeling calm",
        "I feel stressed and not okay today",
    ]

    angry = _build_sentences(
        prefixes=[
            "I feel",
            "I am feeling",
            "Today I feel",
            "Right now I feel",
            "Honestly I feel",
            "Since morning I feel",
            "This evening I feel",
        ],
        feelings=[
            "angry",
            "frustrated",
            "annoyed",
            "very irritated",
            "fed up",
            "resentful",
            "furious",
            "close to exploding",
            "bitter and angry",
            "triggered",
            "mad at everyone",
            "upset and irritated",
            "tense and angry",
            "not calm because I am angry",
        ],
        closers=[
            "today",
            "right now",
            "after what happened",
            "because of people around me",
            "and I cannot let it go",
            "and it is obvious",
            "and it keeps building up",
        ],
        reasons=[
            "because nothing went right",
            "because I feel disrespected",
            "and every small thing is bothering me",
            "because this feels unfair",
            "and I keep replaying it in my head",
            "because I have reached my limit",
            "and I hate how reactive I feel",
            "because I am tired of being patient",
        ],
    )

    neutral = _build_sentences(
        prefixes=[
            "I feel",
            "I am feeling",
            "Today I feel",
            "Right now I feel",
            "Overall I feel",
            "At the moment I feel",
            "Honestly I feel",
        ],
        feelings=[
            "okay",
            "fine",
            "normal",
            "neutral",
            "pretty balanced",
            "mostly steady",
            "in the middle",
            "alright",
            "not too bad",
            "not too good",
            "fairly regular",
            "emotionally even",
            "just average",
            "calm but not excited",
        ],
        closers=[
            "today",
            "right now",
            "for most of the day",
            "without strong emotions",
            "and nothing stands out much",
            "and things feel routine",
            "with no big highs or lows",
        ],
        reasons=[
            "because it has been a normal day",
            "and I am just going through my routine",
            "because nothing major happened",
            "and I do not feel strongly either way",
            "because the day felt ordinary",
            "and that is okay with me",
            "because my mood stayed mostly flat",
            "and I am emotionally steady",
        ],
    )
    neutral += [
        "I am feeling okay today",
        "I am not feeling too bad today",
        "I am not feeling too good today",
        "Today feels normal to me",
        "I feel mostly okay and balanced today",
        "Nothing special happened and I feel fine",
    ]

    return {
        "Happy": happy,
        "Sad": sad,
        "Anxious": anxious,
        "Angry": angry,
        "Neutral": neutral,
    }


# Lines 222-233: Sample a balanced subset per label to produce the final training dataset.
def sample_balanced_rows():
    random.seed(RANDOM_SEED)
    dataset = []
    by_label = label_samples()
    for label, rows in by_label.items():
        cleaned = sorted({_normalize(row) for row in rows if row.strip()})
        if len(cleaned) < SAMPLES_PER_LABEL:
            raise RuntimeError(f"Not enough unique samples for {label}: {len(cleaned)}")
        selected = random.sample(cleaned, SAMPLES_PER_LABEL)
        dataset.extend({"text": text, "label": label} for text in selected)
    random.shuffle(dataset)
    return dataset


# Lines 236-243: Write the generated dataset CSV used by the model training script.
def main():
    rows = sample_balanced_rows()
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_PATH.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["text", "label"])
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} rows to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
