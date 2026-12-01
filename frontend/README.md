# Q-SHIELD Dashboard

React + TypeScript + Vite dashboard for the Q-SHIELD FastAPI research backend.

## Run

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

Open http://localhost:5173. The API defaults to http://127.0.0.1:8000. Override it with VITE_API_URL in .env.

Start the backend in a separate terminal:

```bash
cd backend
python -m pip install -r requirements.txt
python -m uvicorn qshield.main:app --reload
```

## Production build

```bash
npm run build
npm run preview
```

The dashboard includes attack configuration and metrics, teleportation and QOTP demonstrations, a false-acceptance bound calculator, and browser-session experiment history.

This is a research interface, not a production security console. Simulation outputs are model-dependent and are not formal security proofs.
