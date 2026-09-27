# RasaCare Admin Portal

Professional administrative dashboard for RasaCare clinical system. Provides centralized management of users, audit logging, system monitoring, and configuration.

## Features

- **Secure Admin Access**: Single-admin authentication via Supabase with role-based access control
- **Dashboard**: Real-time metrics including active users, prescriptions, system status
- **User Management**: Browse and manage doctors and patients with detailed profiles
- **Search & Filters**: Advanced search with filtering capabilities
- **Audit Logs**: Complete audit trail of system actions and user activities
- **System Monitoring**: Backend health checks, API uptime monitoring, system status
- **Configuration Panel**: Environment variables, API documentation links
- **Responsive Design**: Works seamlessly on desktop and mobile devices

## Tech Stack

- **Framework**: Next.js 16 (App Router)
- **Styling**: Tailwind CSS
- **Authentication**: Supabase
- **API Client**: Fetch (native)
- **Icons**: Lucide React
- **Language**: TypeScript

## Setup

### 1. Environment Configuration

Copy the example environment file:

```bash
cp .env.example .env.local
```

Update `.env.local` with your credentials:

```env
NEXT_PUBLIC_SUPABASE_URL=<your-supabase-url>
NEXT_PUBLIC_SUPABASE_ANON_KEY=<your-supabase-anon-key>
NEXT_PUBLIC_API_BASE_URL=https://rasacare-api.onrender.com
NEXT_PUBLIC_ADMIN_EMAIL=introvertkirtiraj@gmail.com
```

### 2. Install Dependencies

```bash
npm install
```

### 3. Run Development Server

```bash
npm run dev
```

The portal will be available at `http://localhost:3001`

## Architecture

### Directory Structure

```
admin/
├── app/
│   ├── api/          # API routes (if needed)
│   ├── audit/        # Audit logs page
│   ├── dashboard/    # Main dashboard
│   ├── login/        # Authentication page
│   ├── settings/     # System settings
│   ├── users/        # User management
│   ├── globals.css   # Global styles
│   ├── layout.tsx    # Root layout
│   └── protected-route.tsx
├── components/       # Shared UI components
│   └── Navigation.tsx
├── contexts/         # React contexts
│   └── AuthContext.tsx
├── lib/              # Utilities
│   ├── api.ts        # API client
│   └── supabase.ts   # Supabase client
└── package.json
```

### Authentication Flow

1. Admin user navigates to `/login`
2. Submits email and password
3. AuthContext verifies email matches `NEXT_PUBLIC_ADMIN_EMAIL`
4. Supabase authenticates the password
5. JWT token is stored and used for subsequent API calls
6. Navigation middleware checks `isAdmin` status on protected routes

### API Integration

The admin portal uses the existing RasaCare FastAPI backend:

- **Base URL**: `https://rasacare-api.onrender.com/api/v1`
- **Auth**: Bearer token from Supabase session
- **Endpoints**:
  - `GET /users` - List all users (admin only)
  - `GET /patients` - List all patients
  - `GET /audit/logs` - Audit trail (paginated)
  - `GET /stats/counts` - System statistics
  - `GET /health` - Backend health check

See `lib/api.ts` for all available endpoints.

## Deployment

### Option 1: Vercel (Recommended)

1. Push code to GitHub
2. Connect repo to Vercel
3. Add environment variables in Vercel dashboard:
   - `NEXT_PUBLIC_SUPABASE_URL`
   - `NEXT_PUBLIC_SUPABASE_ANON_KEY`
   - `NEXT_PUBLIC_API_BASE_URL`
   - `NEXT_PUBLIC_ADMIN_EMAIL`
4. Deploy with `npm run build && npm run start`

### Option 2: Render

1. Create new Web Service on Render
2. Connect GitHub repo
3. Set build command: `npm install && npm run build`
4. Set start command: `npm start`
5. Add environment variables
6. Deploy to custom domain: `admin.rasacare.app`

### Option 3: Docker

```dockerfile
FROM node:20-alpine

WORKDIR /app

COPY package*.json ./
RUN npm ci

COPY . .
RUN npm run build

EXPOSE 3001

CMD ["npm", "start"]
```

Build and run:

```bash
docker build -t rasacare-admin .
docker run -p 3001:3000 \
  -e NEXT_PUBLIC_SUPABASE_URL=... \
  -e NEXT_PUBLIC_SUPABASE_ANON_KEY=... \
  -e NEXT_PUBLIC_API_BASE_URL=... \
  rasacare-admin
```

## Security Considerations

- **Admin-Only Access**: Portal restricts login to single authorized email
- **Supabase Auth**: Uses industry-standard JWT tokens
- **Environment Variables**: Sensitive data stored in `.env.local` (not committed)
- **API Authorization**: All backend calls include auth token
- **HTTPS Required**: Always deploy with SSL/TLS
- **CORS**: Backend CORS configured to allow admin subdomain
- **Activity Logging**: All admin actions are logged in audit trail

## User Roles

RasaCare uses role-based access:

- **Admin**: Full system access (this portal)
- **Doctor**: Can manage patients, generate diet plans
- **Patient**: Can view prescriptions, daily plans

The admin portal is exclusively for the admin email configured in `.env.local`.

## Features in Detail

### Dashboard

- Real-time system metrics
- Backend health status
- Quick links to other sections
- System information display
- One-click refresh

### User Management

- List all doctors and patients
- Search and filter users
- View user profiles
- Account creation dates
- Patient RC codes
- Doctor contact information

### Audit Logs

- Complete action history
- Filterable by action type
- User attribution
- Timestamp tracking
- Details JSON for complex operations
- Pagination for large datasets

### System Settings

- Backend service status
- Environment configuration review
- API documentation links
- System version information
- Deployment information

## Troubleshooting

### Login Issues

- Verify admin email matches `NEXT_PUBLIC_ADMIN_EMAIL`
- Check Supabase project exists and is accessible
- Ensure backend API is running
- Check browser console for error details

### API Connection Errors

- Verify `NEXT_PUBLIC_API_BASE_URL` is correct
- Check CORS is enabled on backend
- Ensure Bearer token is present in requests
- Check network tab in browser DevTools

### Styling Issues

- Run `npm install` to ensure Tailwind is installed
- Check `tailwind.config.ts` includes all paths
- Clear `.next` cache and rebuild: `rm -rf .next && npm run build`

## Development

### Adding New Pages

1. Create folder in `app/`
2. Add `page.tsx` with 'use client'
3. Use `useAuth()` for auth check
4. Import API functions from `lib/api.ts`

### Adding New API Endpoints

1. Add function to `lib/api.ts`
2. Follow naming convention: `getXxx`, `postXxx`, etc.
3. Include auth header automatically
4. Handle errors gracefully

### Styling

- Use Tailwind classes
- Reference brand colors from `tailwind.config.ts`
- Use layer components defined in `app/globals.css`
- Maintain responsive design (mobile-first)

## Environment Variables Reference

| Variable | Required | Example | Purpose |
|----------|----------|---------|---------|
| `NEXT_PUBLIC_SUPABASE_URL` | Yes | `https://abc123.supabase.co` | Supabase project URL |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | Yes | `eyJhbGc...` | Supabase public key |
| `NEXT_PUBLIC_API_BASE_URL` | Yes | `https://rasacare-api.onrender.com` | FastAPI backend |
| `NEXT_PUBLIC_ADMIN_EMAIL` | No | `admin@example.com` | Authorized admin email |

## Support & Documentation

- **Main App**: https://rasacare.onrender.com
- **API Docs**: https://rasacare-api.onrender.com/docs (Swagger)
- **ReDoc**: https://rasacare-api.onrender.com/redoc

## License

Same as main RasaCare project.

---

**Admin Portal v1.0.0** — Built with Next.js, Tailwind CSS, and Supabase
