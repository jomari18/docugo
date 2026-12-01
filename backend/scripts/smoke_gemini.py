"""Manual check against the real Gemini API. Needs GEMINI_API_KEY in backend/.env.
Run from backend/: python scripts/smoke_gemini.py  (never prints the key)"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.ai import GeminiProvider  # noqa: E402
from app.config import get_settings  # noqa: E402
from app.models import Excerpt  # noqa: E402

settings = get_settings()
if not settings.gemini_api_key:
    sys.exit("GEMINI_API_KEY is not set in backend/.env")

provider = GeminiProvider(settings)
vec = provider.embed(["Barangay clearance fee"], "query")[0]
print(f"embed model {settings.embed_model}: length {len(vec)}")

excerpt = Excerpt(
    "E1", "d1", "Guide.pdf", 4, "The processing fee for a barangay clearance is 50 pesos.", 0.1
)
print(f"answer model {settings.answer_model}:")
print(provider.answer("Magkano ang barangay clearance?", [excerpt]))
