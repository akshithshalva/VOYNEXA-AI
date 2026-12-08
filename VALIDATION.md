# Build and validation notes

- Python syntax compilation: passed (`python -m compileall -q backend/app backend/tests`).
- Backend unit tests: passed in the available Python 3.13 environment (`cd backend; pytest -q`, 5 passed).
- Frontend production build: not run in this environment. `npm install` could not complete because package registry DNS/network access was unavailable. Run `npm install` and `npm run build` on the Windows development machine.
- Live provider integration: not exercised here because Duffel, OpenAI, Geoapify and Amadeus credentials were not supplied. Test/live behavior is reported from actual provider responses; no sample provider inventory is generated.

The deployment README includes Windows PowerShell setup and Docker instructions.
