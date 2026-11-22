# Image2Prompt-ComfyUI

ComfyUI-Node-Paket (V3-Schema), Gegenstück zur Electron-App in ../BildPrompter.

- Kernlogik in `image2prompt/` ohne ComfyUI- und torch-Import, damit sie mit pytest testbar bleibt. `nodes.py` ist nur die dünne ComfyUI-Schicht.
- Regeln in `image2prompt/prompts.py` müssen mit `../BildPrompter/src/main/prompts/analysis.ts` übereinstimmen (Test `test_rules_match_the_app_if_available`).
- Code muss lokal unter Python 3.9 laufen (Testumgebung), auf RunPod läuft 3.12: `from __future__ import annotations`, kein `match`.
- Der Gemini-Schlüssel kommt nur aus `GEMINI_API_KEY` oder `.env`, nie aus einem Node-Eingang, nie in Meldungen oder Logs.
- Kein automatischer Modellwechsel, auch nicht bei Fehlern.
- Tests: `.venv/bin/python -m pytest`
