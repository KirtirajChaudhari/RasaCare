# RasaCare Frontend

Next.js frontend for the RasaCare Ayurvedic Clinical Diet & Nutrition Portal.

## Local Development

```bash
npm install
cp .env.example .env.local
npm run dev
```

The app runs on `http://localhost:3000` by default.

## Environment Variables

Set these in your deployment provider:

```env
NEXT_PUBLIC_SITE_URL=https://your-frontend-domain.com
NEXT_PUBLIC_API_URL=https://your-backend-domain.com/api/v1
NEXT_PUBLIC_API_PORT=8000
NEXT_PUBLIC_API_PATH=/api/v1
NEXT_PUBLIC_IS_DEMO=false
NEXT_PUBLIC_SUPABASE_URL=https://your-project.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=your-supabase-anon-key
NEXT_PUBLIC_HCAPTCHA_SITE_KEY=your-hcaptcha-sitekey
```

For local development, `NEXT_PUBLIC_API_URL` can stay as `http://localhost:8000/api/v1`.

## Deploy

Use the frontend repository root as this folder. Typical settings:

- Build command: `npm run build`
- Start command: `npm run start`
- Install command: `npm install`
- Output: Next.js managed output
