# last30days Multi-Topic News - iPad Widget

Runs **`mvanhorn/last30days-skill`** automatically on **GitHub Actions every day at 06:00 WIB (23:00 UTC)** for **any topics you put in `topics.json`** (with **AI first** by default).

Publishes:
- `site/index.html` - iPad web app with topic tabs (**AI** first, plus **Tech**, **Indonesia**, or anything else you add)
- `site/all-news.json` - combined feed for the web app
- `site/feeds/<slug>.json` - individual JSON feed per topic for **Scriptable iPad Home Screen widgets**
- `site/ai-news.json` - default AI feed alias

Works even when your Windows PC is off. Zero API keys required (Hacker News, Polymarket, GitHub, and keyless fallbacks run free).

## Add or change any topic
Edit **`topics.json`** - keep `ai` first so it stays your main focus, and add as many topics as you want (gaming, crypto, design, football, finance, Indonesia, etc.). Each topic automatically gets:
- Its own tab in the iPad web app
- Its own `feeds/<slug>.json` URL for a dedicated iPad widget

## Setup (3 minutes)

### 1. Push this folder to GitHub
Create a **public** repo named `last30days-ipad-widget`, then run:

```powershell
cd C:\Users\lenov\.gemini\antigravity\scratch\last30days-ipad-widget
git init
git add .
git commit -m "Initial multi-topic last30days iPad widget"
git branch -M main
git remote add origin https://github.com/juanvalno/last30days-ipad-widget.git
git push -u origin main
```

### 2. Turn on GitHub Pages
**Settings** -> **Pages** -> **Source: GitHub Actions**.

### 3. Run it once now
**Actions** -> **Daily AI News (last30days)** -> **Run workflow**.

### 4. Add widgets to your iPad Home Screen (Scriptable)
1. Install free **Scriptable** from the App Store.
2. Paste `ipad/last30days-ai-widget.js` (`BASE_URL` is already set to `https://juanvalno.github.io/last30days-ipad-widget`).
3. Add a **Scriptable** widget (Medium or Large) to your Home Screen:
   - Leave **Parameter** blank -> shows **AI** (your #1 focus)
   - Add a second widget with **Parameter** set to `tech` or `indonesia` (or any slug from `topics.json`) -> shows that topic!

### Optional: Add more sources later
Add `SCRAPECREATORS_API_KEY` or `X_BEARER_TOKEN` in **Settings -> Secrets and variables -> Actions** and uncomment them in `.github/workflows/daily-ai-news.yml`.
