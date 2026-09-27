# Quick Start Guide — RasaCare Admin Portal

Get up and running in 5 minutes.

## 1. Setup Environment (2 min)

```bash
# Copy environment template
cp .env.example .env.local

# Edit .env.local with your values
nano .env.local
```

Required values:
```env
NEXT_PUBLIC_SUPABASE_URL=https://xxxxx.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=eyJhbGc...
NEXT_PUBLIC_API_BASE_URL=https://rasacare-api.onrender.com
NEXT_PUBLIC_ADMIN_EMAIL=introvertkirtiraj@gmail.com
```

## 2. Install & Run (2 min)

```bash
# Install dependencies
npm install

# Start development server
npm run dev
```

Visit: **http://localhost:3001**

## 3. Login (1 min)

1. Enter admin email: `introvertkirtiraj@gmail.com`
2. Enter Supabase password
3. Click "Login"

You're in! 🎉

## Common Issues

### "Cannot find module" error
```bash
rm -rf node_modules
npm install
```

### "Environment variable not found"
- Check all vars in `.env.local`
- Restart dev server after editing `.env.local`
- Check `NEXT_PUBLIC_` prefix is present

### "API connection failed"
- Verify backend API is running
- Check `NEXT_PUBLIC_API_BASE_URL` is correct
- Test: `curl https://rasacare-api.onrender.com/health`

### Port 3001 already in use
```bash
# Use different port
npm run dev -- --port 3002
```

## Next Steps

- [ ] Read [README.md](./README.md) for features
- [ ] Check [DEPLOYMENT.md](./DEPLOYMENT.md) to deploy
- [ ] Review [VERIFICATION.md](./VERIFICATION.md) before production
- [ ] Explore dashboard at http://localhost:3001

## File Structure

```
admin/
├── app/              # Pages & routes
│   ├── dashboard/    # Main dashboard
│   ├── users/        # User management
│   ├── audit/        # Audit logs
│   ├── settings/     # System settings
│   ├── login/        # Login page
│   └── layout.tsx    # Root layout
├── components/       # UI components
├── contexts/         # React contexts (auth)
├── lib/              # Utilities (API, Supabase)
├── public/           # Static files
└── package.json      # Dependencies
```

## Available Scripts

```bash
npm run dev      # Start dev server on :3001
npm run build    # Build for production
npm start        # Run production build
npm run lint     # Run ESLint
```

## Troubleshooting

### TypeScript Errors
```bash
npm run build   # Compile and show errors
```

### Clear Cache
```bash
rm -rf .next node_modules
npm install
npm run build
```

### Check Dependencies
```bash
npm list
npm audit
```

## Documentation

- **Features**: [README.md](./README.md)
- **Deployment**: [DEPLOYMENT.md](./DEPLOYMENT.md)
- **Verification**: [VERIFICATION.md](./VERIFICATION.md)
- **API Docs**: Check backend at `/docs` endpoint

## Architecture Overview

```
┌─────────────────────────────────────────┐
│     RasaCare Admin Portal (Next.js)    │
├─────────────────────────────────────────┤
│  Pages (Dashboard, Users, Audit, Settings)
│  Components (Navigation, Cards, Tables)
│  Auth Context (Supabase)
│  API Client (Fetch)
└────────┬─────────────────────┬──────────┘
         │                     │
         v                     v
    ┌────────────┐    ┌──────────────────┐
    │ Supabase   │    │ RasaCare FastAPI │
    │ (Auth)     │    │ (Backend)        │
    └────────────┘    └──────────────────┘
```

## Key Features

✅ Admin-only authentication  
✅ Real-time system metrics  
✅ User management (doctors & patients)  
✅ Audit log viewer  
✅ System health monitoring  
✅ Responsive design (mobile-friendly)  
✅ Professional UI with Tailwind CSS  

## API Integration

The portal calls these backend endpoints:

| Endpoint | Purpose |
|----------|---------|
| `GET /health` | Backend status |
| `GET /users` | List doctors (admin only) |
| `GET /patients` | List patients |
| `GET /audit/logs` | Audit trail |
| `GET /stats/counts` | System stats |

All requests automatically include the Supabase JWT token.

## Security Notes

- Admin email is hardcoded in `.env.local`
- Only that email can login
- All API calls require valid JWT token
- Backend validates admin role
- Activity is logged in audit trail

## Need Help?

1. **Local issues?** → Check `.env.local` and dependencies
2. **API errors?** → Verify backend is running
3. **Auth issues?** → Check Supabase project exists
4. **Deployment?** → See [DEPLOYMENT.md](./DEPLOYMENT.md)

---

**Ready to deploy?** See [DEPLOYMENT.md](./DEPLOYMENT.md)

**Last Updated**: Sep 27, 2026  
**Version**: 1.0.0
