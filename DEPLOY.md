# AffiliatePilot — Deployment Guide

## Architecture

| Component | Platform | Directory |
|-----------|----------|-----------|
| **FastAPI Backend** | **Render** (Web Service) | `phase1_delivery/` |
| **Next.js Frontend** | **Vercel** | `phase1_delivery/web/` |
| **Database** | **Supabase** (already set up) | — |

---

## Prerequisites

1. Push your code to GitHub (repo: `Prospect-Engine-Ai/AffiliatePilot`)
2. Accounts on [Render](https://render.com) and [Vercel](https://vercel.com)
3. Your API keys ready (copy from `phase1_delivery/config/.env`)

> **IMPORTANT**: Make sure `config/.env` is **NOT** committed to git. It's already in `.gitignore`.

---

## PART 1 — Deploy Backend on Render

### Step 1: Push latest code to GitHub

```bash
cd /home/fadi/Documents/AffiliatePilot
git add -A
git commit -m "Prepare for deployment"
git push origin master
```

### Step 2: Create a new Web Service on Render

1. Go to [https://dashboard.render.com](https://dashboard.render.com)
2. Click **"New +"** → **"Web Service"**
3. Connect your GitHub repo: `Prospect-Engine-Ai/AffiliatePilot`
4. Configure the service:

| Setting | Value |
|---------|-------|
| **Name** | `affiliatepilot-api` |
| **Region** | Oregon (US West) or closest to you |
| **Branch** | `master` |
| **Root Directory** | `phase1_delivery` |
| **Runtime** | `Python 3` |
| **Build Command** | `pip install -r requirements.txt` |
| **Start Command** | `uvicorn api:app --host 0.0.0.0 --port $PORT` |
| **Instance Type** | Free (or Starter $7/mo for always-on) |

### Step 3: Add Environment Variables on Render

Go to your service → **Environment** tab → Add these one by one:

| Key | Value |
|-----|-------|
| `YOUTUBE_API_KEY` | `AIzaSyDLeocfBzAyAv0PxtNv4U-yiQIjFUfr_ro` |
| `SAMBANOVA_API_KEY` | `f789452a-105a-4bf8-a096-0d2ff120292d` |
| `MR_SCRAPPY_API_KEY` | `12682a8a060e47adb78a1f21c6cd6a4a42818cc2ebe` |
| `MR_SCRAPPY_URL` | `https://mrscrappy.onrender.com` |
| `SUPABASE_URL` | `https://hmeoqpauhozgzjgzmtbb.supabase.co` |
| `SUPABASE_KEY` | `eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImhtZW9xcGF1aG96Z3pqZ3ptdGJiIiwicm9sZSI6InNlcnZpY2Vfcm9sZSIsImlhdCI6MTc2OTQxNDk3NywiZXhwIjoyMDg0OTkwOTc3fQ.KebVgOj2bbW-NuK4OgVenP2sAMMfoe1aSVKTW-wA538` |
| `INSTANTLY_API_KEY` | `ODk3OTYyNjQtNzQzMC00M2QyLTgxODctODQ5ZWVhYmQ0YWMxOnJ3S1lzcWdaZFFRYw==` |
| `INSTANTLY_CAMPAIGN_ID` | `f6dab0c6-81c7-4552-a36a-eb0cd4fd724d` |
| `LOG_LEVEL` | `INFO` |
| `MAX_CONCURRENT_SCRAPES` | `5` |
| `PYTHON_VERSION` | `3.11.0` |

### Step 4: Deploy

Click **"Create Web Service"**. Render will:
- Clone your repo
- Run `pip install -r requirements.txt` inside `phase1_delivery/`
- Start `uvicorn api:app --host 0.0.0.0 --port $PORT`

Once deployed, you'll get a URL like:
```
https://affiliatepilot-api.onrender.com
```

### Step 5: Test the Backend

Open in browser or curl:
```bash
curl https://affiliatepilot-api.onrender.com/api/stats
```

> **Note**: Free tier on Render spins down after 15 min of inactivity. First request after sleep takes ~30s. Upgrade to Starter ($7/mo) for always-on.

---

## PART 2 — Deploy Frontend on Vercel

### Step 1: Go to Vercel

1. Go to [https://vercel.com](https://vercel.com)
2. Click **"Add New Project"**
3. Import your GitHub repo: `Prospect-Engine-Ai/AffiliatePilot`

### Step 2: Configure the project

| Setting | Value |
|---------|-------|
| **Framework Preset** | `Next.js` (auto-detected) |
| **Root Directory** | `phase1_delivery/web` |
| **Build Command** | `npm run build` (default) |
| **Output Directory** | `.next` (default) |
| **Install Command** | `npm install` (default) |

### Step 3: Add Environment Variable on Vercel

Go to **Settings** → **Environment Variables** and add:

| Key | Value |
|-----|-------|
| `NEXT_PUBLIC_API_URL` | `https://affiliatepilot-api.onrender.com` |

> Replace the URL with your actual Render backend URL from Part 1.

**Important**: The variable MUST start with `NEXT_PUBLIC_` so Next.js exposes it to the browser.

### Step 4: Deploy

Click **"Deploy"**. Vercel will:
- Install dependencies from `phase1_delivery/web/`
- Run `npm run build`
- Deploy the static + SSR app

You'll get a URL like:
```
https://affiliatepilot.vercel.app
```

### Step 5: Test

Open `https://affiliatepilot.vercel.app` in your browser. It should redirect to `/dashboard` and load data from your Render backend.

---

## Summary of What Was Changed

| File | Change |
|------|--------|
| `phase1_delivery/web/src/app/dashboard/page.tsx` | `API_BASE` now reads from `NEXT_PUBLIC_API_URL` env var (falls back to `localhost:8000` for local dev) |
| `render.yaml` | Blueprint file for Render (optional — you can use the dashboard instead) |
| `phase1_delivery/Procfile` | Tells Render how to start the app |
| `.gitignore` | Root-level gitignore to keep secrets out of git |

---

## Troubleshooting

### Backend returns 500 errors
- Check Render logs: Dashboard → your service → **Logs** tab
- Most likely cause: missing environment variable

### Frontend shows "Loading..." or no data
- Open browser DevTools → Console → look for CORS or fetch errors
- Verify `NEXT_PUBLIC_API_URL` is set correctly on Vercel (Settings → Environment Variables)
- After changing env vars on Vercel, **redeploy** (Deployments → click "..." → Redeploy)

### Render free tier is slow
- First request after sleep takes ~30 seconds
- Upgrade to Starter ($7/mo) for always-on

### CORS errors
- The backend already allows all origins (`allow_origins=["*"]`). If you want to restrict it later, add your Vercel domain.

---

## Quick Reference

```
Backend URL:  https://affiliatepilot-api.onrender.com
Frontend URL: https://affiliatepilot.vercel.app
GitHub Repo:  https://github.com/Prospect-Engine-Ai/AffiliatePilot
```
