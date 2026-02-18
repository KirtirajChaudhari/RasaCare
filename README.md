<<<<<<< HEAD
# RasaCare - Ayurvedic Diet Portal

## Overview
RasaCare is a specific-purpose Ayurvedic diet & nutrition portal designed to connect doctors and patients. It allows doctors to generate personalized diet plans based on Ayurvedic principles (Prakriti, Vikriti) and patients to track their adherence.

## Features
- **Doctor Portal**:
  - Dashboard with Patient List & Search.
  - Create New Patient (Modal).
  - Patient Profile View.
  - **Diet Generator**: Input clinical data, generate Ayurvedic meals (Mocked AI), review warnings, and prescribe.
  - **Herbs Explorer**: Filterable list of herbs with Dosha/Rasa/Virya/Guna.
  - Prescription Management: View and download (PDF mock) prescriptions.
- **Patient Portal**:
  - Daily Plan: View today's meals and toggle completion.
  - Adherence Log: Track water, bowel movements, and mood.
  - My Prescriptions: View history.
  - Profile: View Ayurvedic attributes.
- **Shared**:
  - Authentication (Supabase Email/Password + metadata roles).
  - Responsive Mobile/Desktop UI.
  - Demo Mode toggle.

## Setup & Run
1. **Install Dependencies**:
   ```bash
   npm install
   ```

2. **Environment Variables**:
  Create a `.env.local` file with the following (values from your Supabase project + backend):
  ```env
  NEXT_PUBLIC_SUPABASE_URL=...
  NEXT_PUBLIC_SUPABASE_ANON_KEY=...
  NEXT_PUBLIC_IS_DEMO=true  # Set to true to use mock data
  NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/api/v1
  NEXT_PUBLIC_API_BEARER_TOKEN= # Optional: Dev JWT for FastAPI calls
  ```

3. **Run Development Server**:
   ```bash
   npm run dev
   ```
   Open [http://localhost:3000](http://localhost:3000).

## Demo Mode
To quickly test the application without Supabase credentials or backend connectivity:
1. Ensure `NEXT_PUBLIC_IS_DEMO=true` in `.env.local`, OR
2. Click the **"Demo Mode"** button on the landing page.
3. Login using any email/password (authentication is bypassed/mocked in pure demo mode, or use test credentials if Supabase is active).
   - **Doctor**: `doctor@rasacare.com` / `password`
   - **Patient**: `patient@rasacare.com` / `password`

## Project Structure
- `app/`: Next.js App Router pages.
- `components/`:
  - `features/`: Complex feature components (DietGenerator, PatientList).
  - `shared/`: Reusable components (Sidebar).
  - `patient/`: Patient-specific components.
- `lib/`: Utilities, API client (mock/real switch), Supabase config.
- `contexts/`: React Context (Auth).
- `backend/`: FastAPI application (users, patients, diet engine, Alembic migrations).

## Tech Stack
- Next.js 14 (App Router)
- React
- TailwindCSS
- Supabase Auth
- FastAPI + SQLAlchemy + Alembic
- Lucide React (Icons)
=======
