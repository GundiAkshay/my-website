# Deploying to Vercel

1. Copy these files over your project folder, then run:
   git add .
   git commit -m "configure Vercel deployment"
   git push
2. In Vercel, import the repository. Root Directory: the repository root. Framework: Services.
3. Create a Postgres database (Neon, from the project's Storage tab). Check that DATABASE_URL exists.
4. Add environment variables:
   - JWT_SECRET: output of  python -c "import secrets; print(secrets.token_urlsafe(48))"
   - PUBLIC_URL: https://your-project.vercel.app
5. Deploy (redeploy if you added variables after the first deploy).
6. Open the site and create the administrator account immediately.

## Not available on Vercel
- The daily scheduled scan and its email alerts (no always-running process).
- The local Nginx lab targets and MailHog (they need Docker).
- Very long "scan all" runs can time out; scan sites one at a time.

Docker Compose on your own computer still works as before.
