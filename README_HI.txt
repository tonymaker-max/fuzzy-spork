DEVA LOVES DEVI — Render deployment bundle

FILES
- bot.py: Telegram bot (credentials are read from environment variables)
- requirements.txt: Python dependencies
- render.yaml: Render web service configuration

IMPORTANT SECURITY
The uploaded source contained a real-looking Telegram bot token and a password.
They have NOT been copied into this bundle. Revoke/regenerate that bot token in
@BotFather before deploying, because the old token was exposed in the uploaded file.
Use the NEW token as BOT_TOKEN in Render.

RENDER DEPLOY
1. Extract this ZIP on your device.
2. Upload the extracted files to a new private GitHub repository.
3. In Render, choose New + -> Blueprint and connect that repository
   (or create a Web Service with Python runtime).
4. Render reads render.yaml. Set these Environment Variables:
   BOT_TOKEN   = your newly generated Telegram bot token
   OWNER_ID    = your Telegram numeric user ID
   BOT_PASSWORD= a new private password of your choice
5. Deploy and check the Render logs.

NOTES / LIMITATIONS
- This is configured as a FREE web service. Render free web services can spin down
  after inactivity; when asleep, Telegram polling may stop responding until the
  service wakes. It is not guaranteed 24/7 hosting.
- This bot accepts uploaded scripts and runs them as subprocesses. Only use it
  with files you trust; running strangers' scripts can compromise the service.
- ZIP uploads are not implemented in the supplied bot code.
- JavaScript uploads need Node.js, which is not installed by this Python-only
  deployment configuration. Python uploads are the intended path here.
- Render's filesystem on free services is not durable; uploaded files and
  menu_media.json may be lost after redeploy/restart.
