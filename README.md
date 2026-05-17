## Running the Application

### Prerequisites

- Python 3.11+ with a virtual environment at `asn1/`
- Node.js 20+
- A `.env` file at the project root (see Backend Setup)
- A `frontend/.env.local` file (see Frontend Setup)

---

### Backend (Flask)

#### 1. Install Python dependencies

```bash
.\asn1\Scripts\pip.exe install -r requirements.txt
```

#### 2. Configure environment variables

Create a `.env` file at the project root:

```
SQLALCHEMY_DATABASE_URI=sqlite:///app.db
ALPHA_VANTAGE_API_KEY=<your-key>
COGNITO_REGION=us-east-2
COGNITO_USER_POOL_ID=<your-user-pool-id>
COGNITO_CLIENT_ID=<your-app-client-id>
```

#### 3. Start the server

```bash
.\asn1\Scripts\python.exe run.py
```

The API will be available at `http://localhost:5000`.

---

### Frontend (React + Vite)

#### 1. Install Node dependencies

```bash
cd frontend
npm install
```

#### 2. Configure environment variables

Create `frontend/.env.local`:

```
VITE_COGNITO_DOMAIN=https://<your-cognito-domain>.auth.us-east-2.amazoncognito.com
VITE_COGNITO_CLIENT_ID=<your-app-client-id>
VITE_COGNITO_CLIENT_SECRET=<your-app-client-secret>
VITE_COGNITO_REDIRECT_URI=http://localhost:5173/callback
VITE_COGNITO_LOGOUT_URI=http://localhost:5173
VITE_API_BASE_URL=/api
```

> `VITE_COGNITO_CLIENT_SECRET` is only required if your Cognito App Client was created with a client secret. Leave it out for public clients (no secret).

#### 3. Start the dev server

```bash
cd frontend
npm run dev
```

The app will be available at `http://localhost:5173`.

---

### Running Both Together

Open two terminal windows from the project root:

**Terminal 1 — Backend:**
```bash
.\asn1\Scripts\python.exe run.py
```

**Terminal 2 — Frontend:**
```bash
cd frontend
npm run dev
```

Then open `http://localhost:5173` in your browser.

---

### Notes

- The frontend proxies all `/api/*` requests to the Flask backend via Vite's dev server proxy — no CORS configuration is needed in the browser.
- On first login, the app automatically registers the authenticated Cognito user in the backend database.
- The SQLite database is created at `instance/app.db` on first run.
- `.env` and `frontend/.env.local` are git-ignored and must never be committed.
