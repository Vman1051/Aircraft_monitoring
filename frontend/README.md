# Aircraft Monitoring Frontend

React/Vite frontend for the aircraft monitoring backend.

## Run

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

By default the app calls:

```text
http://127.0.0.1:8000
```

To override it, create `.env` from `.env.example` and set `VITE_API_BASE_URL`.

If `npm` is blocked by PowerShell execution policy, use `npm.cmd` as shown above.

Workflow actions are executed only after confirmation in the modal dialog.
