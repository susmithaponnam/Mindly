from pathlib import Path
import sys

# Lines 1-5: Resolve the internal application package and expose it from the project root entry file.
PROJECT_DIR = Path(__file__).resolve().parent / "MINDLY"
sys.path.insert(0, str(PROJECT_DIR))

from app import app  # noqa: E402


# Lines 10-12: Run the Flask development server for the website from the root launcher.
if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5002)
