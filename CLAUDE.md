# Image2Prompt-ComfyUI

ComfyUI-Node-Paket (V3-Schema). Eigenständiges Projekt ohne Abhängigkeit von anderen Repositories.

- Kernlogik in `image2prompt/` ohne ComfyUI- und torch-Import, damit sie mit pytest testbar bleibt. `nodes.py` ist nur die dünne ComfyUI-Schicht.
- `image2prompt/prompts.py` ist die einzige Quelle der Wahrheit für die Regeln. Hintergrund in `docs/design-notes.md`. Ändert man die Regeln, `test_rules_keep_their_safety_clauses` mitprüfen.
- Code muss lokal unter Python 3.9 laufen (Testumgebung), auf RunPod läuft 3.12: `from __future__ import annotations`, kein `match`.
- Der Gemini-Schlüssel kommt nur aus `GEMINI_API_KEY` oder `.env`, nie aus einem Node-Eingang, nie in Meldungen oder Logs.
- Kein automatischer Modellwechsel, auch nicht bei Fehlern.
- Tests: `.venv/bin/python -m pytest`
