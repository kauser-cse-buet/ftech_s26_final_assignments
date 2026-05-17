# Portfolio Manager — Frontend

React + Vite single-page application for the Portfolio Manager backend.

## Prerequisites

- Node.js 18+ (tested with v20)
- The Flask backend running at `http://localhost:5000`
- An AWS Cognito User Pool with a Hosted UI domain configured

## Setup

### 1. Configure environment variables

Copy the example file and fill in your Cognito values:

```bash
cp .env.example .env.local
```

Edit `.env.local`:

```
VITE_COGNITO_DOMAIN=https://<your-cognito-domain>.auth.us-east-2.amazoncognito.com
VITE_COGNITO_CLIENT_ID=<your-app-client-id>
VITE_COGNITO_REDIRECT_URI=http://localhost:5173/callback
VITE_COGNITO_LOGOUT_URI=http://localhost:5173
VITE_API_BASE_URL=http://localhost:5000
```

### 2. Configure Cognito App Client

In the AWS Console → Cognito → User Pools → App clients → your client:

- **Allowed callback URLs**: `http://localhost:5173/callback`
- **Allowed sign-out URLs**: `http://localhost:5173`
- **OAuth 2.0 grant types**: Authorization code grant
- **OpenID Connect scopes**: email, openid, profile

### 3. Install dependencies

```bash
npm install
```

### 4. Start the dev server

```bash
npm run dev
```

The app will be available at `http://localhost:5173`.

## Authentication Flow

The app uses the OIDC Authorization Code Flow with PKCE:

1. User clicks "Sign in with AWS Cognito" — redirected to Cognito Hosted UI
2. After login, Cognito redirects back to `/callback?code=...`
3. The app exchanges the code for an ID token using PKCE
4. The ID token (JWT) is stored in `localStorage` and attached to all API requests
5. First-time users are automatically registered in the backend

## Features

- Sign in / sign out via AWS Cognito
- View, create, and delete portfolios
- View holdings per portfolio
- Place buy and sell orders
- View transaction history per portfolio
