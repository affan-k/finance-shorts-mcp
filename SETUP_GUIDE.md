# Finance Shorts MCP: setup guide (no coding needed)

You will do 6 parts, about 60 minutes in total, all in your web browser.
At the end, Claude has its own buttons to make videos and upload them to your channel as PRIVATE.

What you need: the Google account that owns your YouTube channel, a debit/credit card for Google Cloud billing
(the free tier covers this channel's normal use, but Google asks for a card), and your GitHub repo `affan-k/finance-shorts-mcp`.

---

## Part 1: Create a Google Cloud project (10 min)

1. Open https://console.cloud.google.com and sign in with your YouTube channel's Google account.
2. At the top, click the project picker, then **New project**. Name it `finance-shorts`. Click **Create**.
3. Make sure `finance-shorts` is selected at the top.
4. Left menu, **Billing**: link a billing account (add your card if asked).
   Tip: in Billing, open **Budgets & alerts** and create a budget of ₹500 with email alerts, so you are warned early.

## Part 2: Switch on the 3 Google services (5 min)

1. Left menu, **APIs & Services**, then **Library**.
2. Search and click **Enable** on each of these:
   - **YouTube Data API v3** (upload and stats)
   - **Cloud Text-to-Speech API** (the voice)
   - **Cloud Run Admin API** (hosting the server)

## Part 3: Give the server permission to use your YouTube channel (15 min)

**A. Consent screen**
1. **APIs & Services**, then **OAuth consent screen** (may be called **Google Auth Platform**).
2. User type: **External**. App name: `Finance Shorts`. Add your email in both email boxes. Save.
3. On the **Audience** page, add your own Gmail under **Test users**.
4. Important: set **Publishing status** to **In production** (click **Publish app**).
   If you leave it in "Testing", your permission expires every 7 days and uploads stop.
   Google will say the app is "unverified": that is fine for an app only you use.

**B. Client ID**
1. **APIs & Services**, then **Credentials**, then **Create credentials**, then **OAuth client ID**.
2. Application type: **Web application**. Name: `finance-shorts`.
3. Under **Authorized redirect URIs**, add exactly: `https://developers.google.com/oauthplayground`
4. Click **Create**. Copy the **Client ID** and **Client secret** into a notepad.

**C. Get your refresh token (the long-lasting key)**
1. Open https://developers.google.com/oauthplayground
2. Click the gear icon (top right). Tick **Use your own OAuth credentials**. Paste your Client ID and Client secret.
3. In the left box "Input your own scopes", paste this one line:
   `https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly`
4. Click **Authorize APIs**. Pick your channel's Google account. If it warns "Google hasn't verified this app",
   click **Advanced**, then **Go to Finance Shorts**, then **Allow**.
5. Click **Exchange authorization code for tokens**. Copy the **Refresh token** into your notepad.

Your notepad now has 3 secrets: Client ID, Client secret, Refresh token. Treat them like passwords.

(Alternative for people with Python: put the downloaded `client_secret.json` next to `get_youtube_token.py`
and run `python get_youtube_token.py`.)

## Part 4: Get a free Pexels key (3 min)

1. Open https://www.pexels.com/api and create a free account.
2. Request an API key (describe it as "personal YouTube channel"). Copy the key into your notepad.

## Part 5: Put the server online with Cloud Run (15 min)

1. In Google Cloud, click the **Cloud Shell** icon (a `>_` box, top right). A terminal opens at the bottom.
2. Paste this and press Enter. It downloads your code from GitHub and makes a secret:
   ```
   git clone https://github.com/affan-k/finance-shorts-mcp && cd finance-shorts-mcp && python3 -c "import secrets; print(secrets.token_urlsafe(32))"
   ```
   It prints a long random text. Copy it into your notepad as **MCP_SECRET**.
   (If the repo is private, Cloud Shell asks you to log in to GitHub: use your GitHub username and a
   personal access token as the password, or make the repo public for this step. The code has no secrets in it.)
3. Paste the command below, but first replace each `PASTE_...` with the value from your notepad
   and `@YourChannel` with your channel handle:
   ```
   gcloud run deploy finance-shorts --source . --region asia-south1 \
     --allow-unauthenticated --memory 2Gi --cpu 2 --timeout 900 --max-instances 2 \
     --set-env-vars "MCP_SECRET=PASTE_SECRET,PEXELS_API_KEY=PASTE_PEXELS,YT_CLIENT_ID=PASTE_ID,YT_CLIENT_SECRET=PASTE_CLIENT_SECRET,YT_REFRESH_TOKEN=PASTE_REFRESH,CHANNEL_NAME=@YourChannel,DEFAULT_VOICE=en-IN-Chirp3-HD-Charon"
   ```
   If it asks questions, answer **Y**. It takes about 5 minutes.
4. At the end it prints a **Service URL** like `https://finance-shorts-abc123-el.a.run.app`.
   Your MCP address is: `SERVICE_URL/mcp/YOUR_MCP_SECRET`
   Example: `https://finance-shorts-abc123-el.a.run.app/mcp/Xy7...`
   The secret in the address is what stops strangers from using your server, so never share this address.

**Updating later:** when Claude improves the code in GitHub, open Cloud Shell and run
`cd finance-shorts-mcp && git pull && gcloud run deploy finance-shorts --source . --region asia-south1`
(your secret settings are kept).

## Part 6: Plug it into Claude (2 min)

1. In Claude, open **Customize**, then **Connectors**.
2. Click **Add**, hover over **Custom**, choose **Web**.
3. Name: `Finance Shorts`. URL: your full MCP address from Part 5. No authentication needed.
4. Click **Continue** / **Add**.
5. Come back to the YouTube pipeline chat and say "my connector is ready". Claude will test every button,
   make the first real video, and then switch on the daily scheduled task.

---

## The buttons Claude gets

| Button | What it does |
|---|---|
| `search_youtube_trends` | Finds money videos with the most views recently |
| `find_footage` | Searches free real-people clips on Pexels |
| `list_voices` | Lists Google voices (Indian or American English, etc.) |
| `preview_video` | Draws one still per scene so Claude can check the look first |
| `make_and_upload_video` | Makes the full Short and uploads it as PRIVATE |
| `my_channel_stats` | Reads views, likes and comments to learn what works |

## Costs (normal use: one Short a day)

- **YouTube API:** free (uploads have their own limit of 100 per day).
- **Google voice:** about 600 characters per Short, about 18,000 a month, inside Google's monthly free allowance for most voices.
- **Cloud Run:** charged only while a video is being made (about 1–2 minutes a day); usually inside the free tier.
- **Pexels:** free. Credits to the video makers are added to each description automatically.

## Safety built in

- The server can only upload as **private** or **unlisted**. You always press Publish yourself.
- Every video says "Educational only · Not financial advice", and so does the description.
- Uploads are marked as containing AI-made (synthetic) content.
- The server refuses requests that do not include the secret in the address.

## If something goes wrong

- **"invalid_grant" error:** your refresh token expired or was revoked. Redo Part 3C, then in Cloud Run open the
  service, **Edit & deploy new revision**, **Variables**, and paste the new `YT_REFRESH_TOKEN`.
- **Voice error:** check that Cloud Text-to-Speech API is enabled (Part 2). Claude can call `list_voices` to pick another voice.
- **Footage error:** check the Pexels key.
