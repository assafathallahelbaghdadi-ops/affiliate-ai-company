# Affiliate AI Company — MVP v1

A starter project for an affiliate marketing operation using AliExpress affiliate links.
It imports products from an authorized CSV export, scores them, creates multilingual
draft content, builds a static product catalogue, and can send a Telegram report.

## Important limits
- This version does **not** scrape AliExpress or bypass access controls.
- It does not yet call the AliExpress API. Add an official API/feed integration only
  after you have the required publisher/API access and credentials.
- Product publication to the Netlify website can be automated by GitHub Actions.
- Telegram reports are optional and require a bot token and chat ID.
- Social-network auto-posting requires each platform's official API and approval.
- No earnings or traffic are guaranteed. Review affiliate terms and local tax rules.

## Quick start on Android
1. Create a new, empty GitHub repository named `affiliate-ai-company`.
2. Upload all files and folders from this ZIP into the repository root.
3. In GitHub, open **Settings → Secrets and variables → Actions** and add:
   - `TELEGRAM_BOT_TOKEN` (optional)
   - `TELEGRAM_CHAT_ID` (optional)
4. Open `data/products.csv` and replace the example rows with products and affiliate
   URLs obtained through your AliExpress Affiliate account or an authorized feed.
5. Enable GitHub Actions if prompted. The workflow runs daily and can also be started
   manually from **Actions → Daily product pipeline → Run workflow**.
6. In Netlify, import the GitHub repository. Build command: leave blank.
   Publish directory: `site`.

## CSV columns
`product_id,title,category,price,currency,commission_rate,rating,orders,affiliate_url,image_url,language`

- `commission_rate`: use a decimal such as `0.09` for 9%.
- `rating`: 0–5; `orders`: numeric count if available.
- Use only product/image URLs permitted by your affiliate program.
- Keep `affiliate_url` as your tracked affiliate link, not a normal product URL.

## Project structure
- `src/pipeline.py`: import, scoring, content generation, site build, report.
- `src/scoring.py`: transparent product scoring.
- `src/content.py`: Arabic, English and French copy templates.
- `src/telegram_report.py`: optional Telegram report.
- `data/products.csv`: starter input file.
- `site/`: static website published by Netlify.
- `.github/workflows/daily.yml`: daily automation.

## Next integration milestone
Confirm the exact AliExpress affiliate data source available in your account
(API, product feed, or CSV export), plus its permitted fields and rate limits.
Then implement that official source in `src/importers/` without sharing passwords,
OTP codes, bank details, or private account tokens in chat.
