# Admin Portal Deployment Guide

Complete step-by-step guide to deploy the RasaCare Admin Portal to production.

## Pre-Deployment Checklist

- [ ] All environment variables configured in `.env.local`
- [ ] Backend API is running and accessible
- [ ] Supabase project is created and functional
- [ ] Admin email is configured correctly
- [ ] All tests pass locally
- [ ] Code is committed to GitHub
- [ ] Domain registered: `admin.rasacare.app`

## Option 1: Vercel Deployment (Recommended)

### Step 1: Prepare Repository

Ensure your repo is on GitHub with the admin folder committed:

```bash
git add admin/
git commit -m "Add admin portal"
git push origin main
```

### Step 2: Create Vercel Project

1. Go to [vercel.com](https://vercel.com)
2. Click "Add New..." → "Project"
3. Import your GitHub repository
4. Select the project
5. Choose "Other" as framework (or "Next.js" if detected)
6. Set root directory: `admin`

### Step 3: Configure Environment Variables

In the Vercel project settings, add:

```env
NEXT_PUBLIC_SUPABASE_URL=https://xxxxx.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=eyJhbGciOiJIUzI1NiIs...
NEXT_PUBLIC_API_BASE_URL=https://rasacare-api.onrender.com
NEXT_PUBLIC_ADMIN_EMAIL=introvertkirtiraj@gmail.com
```

### Step 4: Deploy

1. Click "Deploy"
2. Wait for build to complete (~2-3 min)
3. Verify deployment succeeds
4. Test login at deployment URL

### Step 5: Connect Custom Domain

1. In Vercel Dashboard → Project Settings → Domains
2. Add domain: `admin.rasacare.app`
3. Add DNS records to your registrar:
   - Type: `CNAME`
   - Name: `admin`
   - Value: `cname.vercel-dns.com`
4. Wait for DNS propagation (5-30 min)
5. Verify with `nslookup admin.rasacare.app`

### Step 6: Enable HTTPS

Vercel automatically issues SSL certificates. Verify in Project Settings.

## Option 2: Render Deployment

### Step 1: Create Web Service

1. Go to [render.com](https://render.com)
2. Click "New +" → "Web Service"
3. Connect GitHub repository
4. Select repo and allow access
5. Configure:
   - Name: `rasacare-admin`
   - Environment: Node
   - Region: US East
   - Branch: main
   - Root Directory: `admin`
   - Build Command: `npm install && npm run build`
   - Start Command: `npm start`

### Step 2: Add Environment Variables

In Render dashboard, add all variables:

```
NEXT_PUBLIC_SUPABASE_URL
NEXT_PUBLIC_SUPABASE_ANON_KEY
NEXT_PUBLIC_API_BASE_URL
NEXT_PUBLIC_ADMIN_EMAIL
```

### Step 3: Deploy

1. Click "Deploy"
2. Monitor logs for errors
3. Wait for "Service Live" message
4. Test on Render URL

### Step 4: Add Custom Domain

1. In Service Settings → Custom Domain
2. Add: `admin.rasacare.app`
3. Add CNAME record to DNS:
   - Type: `CNAME`
   - Name: `admin`
   - Value: `<your-render-domain>`
4. Wait for verification
5. Enable auto-renewal

## Option 3: Self-Hosted (Docker)

### Step 1: Build Docker Image

```bash
cd admin

# Build the image
docker build -t rasacare-admin:latest .

# Test locally
docker run -p 3001:3000 \
  -e NEXT_PUBLIC_SUPABASE_URL=https://xxxxx.supabase.co \
  -e NEXT_PUBLIC_SUPABASE_ANON_KEY=eyJhbGc... \
  -e NEXT_PUBLIC_API_BASE_URL=https://rasacare-api.onrender.com \
  -e NEXT_PUBLIC_ADMIN_EMAIL=introvertkirtiraj@gmail.com \
  rasacare-admin:latest

# Visit http://localhost:3001
```

### Step 2: Push to Registry

```bash
# Docker Hub
docker tag rasacare-admin:latest yourusername/rasacare-admin:latest
docker push yourusername/rasacare-admin:latest

# Or use Container Registry (GCR, ECR, etc.)
docker tag rasacare-admin:latest gcr.io/project-id/rasacare-admin:latest
docker push gcr.io/project-id/rasacare-admin:latest
```

### Step 3: Deploy to Server

#### Using Docker Compose:

```yaml
version: '3.8'

services:
  admin:
    image: yourusername/rasacare-admin:latest
    ports:
      - "3000:3000"
    environment:
      NEXT_PUBLIC_SUPABASE_URL: ${SUPABASE_URL}
      NEXT_PUBLIC_SUPABASE_ANON_KEY: ${SUPABASE_KEY}
      NEXT_PUBLIC_API_BASE_URL: https://rasacare-api.onrender.com
      NEXT_PUBLIC_ADMIN_EMAIL: introvertkirtiraj@gmail.com
    restart: always
    networks:
      - rasacare-network

networks:
  rasacare-network:
    driver: bridge
```

Run with:

```bash
docker-compose up -d
```

### Step 4: Setup Reverse Proxy (Nginx)

```nginx
server {
    listen 443 ssl http2;
    server_name admin.rasacare.app;

    ssl_certificate /etc/letsencrypt/live/admin.rasacare.app/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/admin.rasacare.app/privkey.pem;

    location / {
        proxy_pass http://localhost:3000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
    }
}

server {
    listen 80;
    server_name admin.rasacare.app;
    return 301 https://$server_name$request_uri;
}
```

Reload Nginx:

```bash
sudo systemctl reload nginx
```

## Post-Deployment Verification

### 1. Health Check

```bash
curl https://admin.rasacare.app/health
# Should redirect to dashboard if not logged in

# Or check backend:
curl https://rasacare-api.onrender.com/health
# Response: {"status":"healthy","service":"RasaCare API","version":"1.0.0"}
```

### 2. Login Test

1. Visit `https://admin.rasacare.app`
2. Should redirect to `/login`
3. Try login with admin credentials
4. Should see dashboard

### 3. Backend Connectivity

1. Navigate to Settings page
2. Should show "All Systems Operational"
3. Should display current backend version

### 4. API Calls

1. Go to Users page
2. Should load and display users
3. Go to Audit page
4. Should load recent logs

### 5. CORS Test

```bash
curl -X OPTIONS https://admin.rasacare.app \
  -H "Origin: https://admin.rasacare.app"
# Should return CORS headers
```

## Monitoring & Maintenance

### Setup Error Tracking (Sentry)

1. Create Sentry project
2. Get DSN
3. Install: `npm install @sentry/nextjs`
4. Add to environment variables
5. Wrap app with Sentry

### Setup Logging

Configure structured logging:

```typescript
// lib/logger.ts
export function log(level: 'info' | 'error' | 'warn', message: string, data?: any) {
  const timestamp = new Date().toISOString();
  console.log(JSON.stringify({ timestamp, level, message, data }));
}
```

### Regular Updates

- Check for security patches weekly
- Update dependencies monthly: `npm audit fix`
- Monitor error logs daily
- Review audit logs weekly

### Backup Strategy

- Database: Supabase handles automatic backups
- Code: Stored in GitHub
- Configurations: Store in secure secret manager

## Troubleshooting Deployment

### Build Fails on Vercel/Render

Check build logs:

1. Look for TypeScript errors
2. Verify all env vars are set
3. Check `tsconfig.json` for errors
4. Ensure Node version is 18+

Fix:

```bash
# Clean build
rm -rf .next node_modules
npm install
npm run build
```

### Environment Variables Not Loading

1. Verify exact names match (case-sensitive)
2. Check `NEXT_PUBLIC_` prefix
3. Restart deployment after changing vars
4. Check `.env.local` not committed

### Domain Not Resolving

1. Check DNS records are added
2. Wait 24 hours for propagation
3. Use `nslookup admin.rasacare.app`
4. Verify CNAME points to correct service

### API Connection Timeout

1. Verify backend API is running
2. Check `NEXT_PUBLIC_API_BASE_URL` is correct
3. Check CORS is enabled on backend
4. Check firewall rules allow outbound requests

### High Memory Usage

1. Check for memory leaks in browser DevTools
2. Verify no infinite loops in useEffect
3. Check Render/Vercel memory settings
4. Consider splitting large components

## Rollback Procedure

### Vercel

1. Go to Deployments tab
2. Find previous successful deployment
3. Click "Redeploy"
4. Confirm

### Render

1. Go to Deploys
2. Click on previous deployment
3. Click "Redeploy"

### Docker

```bash
# Switch to previous image
docker pull yourusername/rasacare-admin:v1.0.0
docker-compose down
# Update image tag in docker-compose.yml
docker-compose up -d
```

## Security Checklist

- [ ] HTTPS/SSL enabled on domain
- [ ] Environment variables not in code
- [ ] Admin email access verified
- [ ] Backend auth token in headers
- [ ] CORS properly configured
- [ ] Rate limiting in place
- [ ] Audit logs being captured
- [ ] Error tracking configured
- [ ] Dependencies up to date

## Performance Optimization

1. Enable image optimization
2. Use dynamic imports for heavy components
3. Implement code splitting
4. Cache API responses where appropriate
5. Monitor Core Web Vitals
6. Use CDN for static assets

---

**Need Help?** Check logs, review ERRORS.md, or contact maintainers.
