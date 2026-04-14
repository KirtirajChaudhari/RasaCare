# 🔒 SECURITY FIX GUIDE - NEXT STEPS

## ✅ What's Done
- Removed `backend/.env` from git history
- Fixed `.gitignore` to prevent future `.env` commits
- Created `.env.example` templates

## ⚠️ CRITICAL - Rotate Your Credentials NOW

Since credentials were exposed in git history, **rotate them immediately** in these services:

### 1. **Supabase** (Database)
- Go to https://app.supabase.com
- Project: <SUPABASE_PROJECT_REF>
- **Settings → Database → Reset password**
- Save the new password

### 2. **Neo4j**
- Access your Neo4j instance
- Change password from the old default to a strong password
- Update `backend/.env` with new password

### 3. **Generate New SECRET_KEY**
```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

## 📝 Update Your Local `.env` Files

### `backend/.env`
```
DATABASE_URL=postgresql://postgres.YOUR_NEW_PASSWORD@aws-1-ap-southeast-1.pooler.supabase.com:5432/postgres
SECRET_KEY=YOUR_NEW_SECRET_KEY
SUPABASE_URL=https://<SUPABASE_PROJECT_REF>.supabase.co
SUPABASE_KEY=YOUR_NEW_ANON_KEY
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=YOUR_NEW_NEO4J_PASSWORD
```

### `.env.local` (Frontend)
```
NEXT_PUBLIC_API_URL=http://localhost:8000
```

## 🚀 Push Clean History to GitHub

Once you've updated your credentials locally:

```bash
# Commit the .env.example templates (for documentation)
git add .env.example backend/.env.example .gitignore
git commit -m "Add .env templates and update .gitignore to exclude sensitive files"

# Force push the cleaned history (BE CAREFUL - this overwrites remote)
# ⚠️ Only do this if you're the only developer or coordinate with your team
git push origin main --force-with-lease

# Verify the push was successful
git log --oneline -5
```

## ✅ Verification
```bash
# Make sure .env files are excluded
git ls-files | grep .env
# (should return nothing if successful)

# Check git history no longer contains credentials
git log -p -- backend/.env | grep PASSWORD
# (should return nothing)
```

## 📚 Reference
- `.env.example` files show all required environment variables
- Never commit `.env` files (now in `.gitignore`)
- Use environment variables for all sensitive data in production
