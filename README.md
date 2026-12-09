# The Good Daily — Version 1 starter

This is a free, static Progressive Web App starter for the private beta.

## What works now
- Mobile-friendly daily briefing layout
- Category filters
- Saved stories (stored on the device/browser)
- Add-to-home-screen support after hosting over HTTPS
- Offline shell after first visit

## Important
The eight cards are clearly labeled sample placeholders. This build does **not** contain live news or automatic 6:00 AM publishing yet. The live news and verification pipeline is the next milestone.

## Free hosting with GitHub Pages
1. Create/sign in to a free GitHub account.
2. Create a new public repository named `the-good-daily`.
3. Upload `index.html`, `manifest.json`, and `sw.js` from this folder to the repository root.
4. In the repository, open **Settings → Pages**.
5. Under Build and deployment, choose **Deploy from a branch**, select `main` and `/ (root)`, then Save.
6. Wait for GitHub Pages to publish the site. GitHub will show the exact website address in the Pages settings.
7. Open that address in Safari on your iPhone, tap Share, then **Add to Home Screen**.

No Replit subscription or paid hosting is required for this private prototype. GitHub Pages is suitable for a static prototype; a production news pipeline may need a separate free-tier backend or scheduled service, depending on usage and provider limits.
