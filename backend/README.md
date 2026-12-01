# Q-SHIELD Backend

Python/FastAPI service for the quantum-state simulator and adversarial experiment engine.

## Setup

Python 3.12 is recommended.

\`\`\`bash
python -m venv .venv
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn qshield.main:app --reload
\`\`\`

Open the API documentation at http://127.0.0.1:8000/docs.

## Tests

From this directory:

\`\`\`bash
python -m pytest -q
\`\`\`

## API

- \`GET /api/health\`
- \`GET /api/states\`
- \`GET /api/attacks\`
- \`GET /api/bell-states\`
- \`POST /api/teleport\`
- \`POST /api/attack\`
- \`POST /api/qotp/roundtrip\`
- \`POST /api/security/false-accept-bound\`

## Attack simulation semantics

Channel/state attacks are applied probabilistically according to \`strength\`. Verification samples ideal swap-test outcomes against the known reference state. The returned detection rate is conditional on trials where the attack was actually applied. False-positive rate is reported separately for trials where no attack was applied.

Replay and impersonation are represented by abstract session-freshness and signer-identity guard checks. They are placeholders for later protocol integration, not real authentication mechanisms.

All output is experimental evidence under a simplified model, not a cryptographic security proof.
