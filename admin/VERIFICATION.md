# Admin Portal Verification Checklist

Complete this checklist to verify the admin portal is working correctly before deployment.

## Local Development Setup

### Prerequisites
- [ ] Node.js 18+ installed (`node --version`)
- [ ] npm installed (`npm --version`)
- [ ] Git configured with SSH keys
- [ ] GitHub repo cloned locally

### Initial Setup
- [ ] `admin/.env.local` created from `.env.example`
- [ ] All environment variables filled in:
  - [ ] `NEXT_PUBLIC_SUPABASE_URL` (valid Supabase URL)
  - [ ] `NEXT_PUBLIC_SUPABASE_ANON_KEY` (valid JWT key)
  - [ ] `NEXT_PUBLIC_API_BASE_URL` (backend API URL)
  - [ ] `NEXT_PUBLIC_ADMIN_EMAIL` (matches Supabase user)

### Installation
- [ ] `npm install` completes without errors
- [ ] No critical security vulnerabilities: `npm audit`
- [ ] TypeScript compiles: `npm run build` succeeds
- [ ] No TypeScript errors in source files

## Local Testing

### Development Server
- [ ] `npm run dev` starts without errors
- [ ] Dev server accessible at `http://localhost:3001`
- [ ] Page loads in browser (no white screen)
- [ ] Navigation bar appears at top
- [ ] No console errors in browser DevTools

### Authentication

#### Login Page
- [ ] Redirects to `/login` when not authenticated
- [ ] Login form displays correctly
- [ ] Email field works with valid Supabase account
- [ ] Password field shows/hides password toggle
- [ ] Admin-only warning appears
- [ ] Form validates empty fields
- [ ] Incorrect credentials show error message

#### Login with Admin Account
- [ ] Correct email + password logs in successfully
- [ ] Redirects to `/dashboard` after login
- [ ] JWT token stored in Supabase session
- [ ] Token sent in Authorization header for API calls

#### Non-Admin Account
- [ ] Cannot login with non-admin email
- [ ] Shows "Access restricted" error message
- [ ] Stays on login page

#### Logout
- [ ] Logout button visible in navigation
- [ ] Clicking logout clears session
- [ ] User token removed from localStorage
- [ ] Redirects to `/login`
- [ ] Cannot access protected routes after logout

### Navigation

#### Desktop Navigation
- [ ] Logo links to `/dashboard`
- [ ] All nav items visible: Dashboard, Users, Audit, Settings
- [ ] Current page highlighted
- [ ] User email displayed
- [ ] Logout button visible

#### Mobile Navigation
- [ ] Hamburger menu appears on small screens
- [ ] Menu toggles open/closed
- [ ] All nav items in mobile menu
- [ ] Menu closes after selecting item

### Dashboard Page (`/dashboard`)

#### Access Control
- [ ] Only accessible when logged in as admin
- [ ] Redirects to `/login` if not admin

#### Content Display
- [ ] "Dashboard" heading appears
- [ ] Welcome message shows admin email
- [ ] System health status displays
  - [ ] Green when backend is healthy
  - [ ] Yellow when backend is degraded
  - [ ] Red when backend is down
- [ ] 4 metric cards appear:
  - [ ] Doctors count
  - [ ] Patients count
  - [ ] Herbs database count
  - [ ] Recipes available count

#### Metrics
- [ ] All metric cards have appropriate icons
- [ ] Icons have correct colors (green, blue, purple, orange)
- [ ] Metric values load correctly from backend
- [ ] Shows "—" if API call fails

#### Quick Links
- [ ] "Manage Users" links to `/users`
- [ ] "View Audit Logs" links to `/audit`
- [ ] "System Settings" links to `/settings`

#### System Info Card
- [ ] Shows admin email
- [ ] Shows current date/time
- [ ] Updates on page refresh

#### Refresh Button
- [ ] "Refresh Dashboard" button present
- [ ] Shows loading spinner while refreshing
- [ ] Updates metrics on click
- [ ] Disabled while loading

### Users Page (`/users`)

#### Access Control
- [ ] Only accessible when logged in
- [ ] Protected routes redirect to login

#### Tabs
- [ ] "Doctors" tab shows doctor users
- [ ] "Patients" tab shows patient users
- [ ] Tab count badges show correct numbers
- [ ] Switching tabs loads correct data

#### Doctors Tab
- [ ] List displays doctor email addresses
- [ ] Displays doctor role
- [ ] Shows joined date in correct format
- [ ] Table has 5 columns: Email, Role, Joined, Actions, more

#### Patients Tab
- [ ] List displays patient names
- [ ] Shows patient RC codes
- [ ] Displays patient email
- [ ] Shows joined date

#### Search
- [ ] Search input appears
- [ ] Placeholder changes per tab
- [ ] Search button triggers search
- [ ] Results filter correctly
- [ ] Empty search resets to all users

#### Refresh
- [ ] Refresh button reloads data
- [ ] Shows loading state

#### Empty States
- [ ] No results message when no users
- [ ] No results message for search with no matches

### Audit Logs Page (`/audit`)

#### Access Control
- [ ] Only accessible when logged in

#### Filters
- [ ] Action filter dropdown populated
- [ ] Search box accepts input
- [ ] Refresh button loads logs

#### Log Display
- [ ] Audit logs display with:
  - [ ] Action badge (color-coded)
  - [ ] User ID or "System"
  - [ ] Timestamp
  - [ ] Details JSON (if available)
- [ ] Logs ordered newest first
- [ ] Pagination controls work

#### Badges
- [ ] "LOGIN" badge is green
- [ ] "DELETE" badge is red
- [ ] "UPDATE" badge is yellow
- [ ] "CREATE" badge is blue

#### Search & Filter
- [ ] Filter by action type
- [ ] Search by user or action
- [ ] Clear filters shows all logs

### Settings Page (`/settings`)

#### Access Control
- [ ] Only accessible when logged in

#### Backend Status
- [ ] Shows current backend status
- [ ] Green icon when healthy
- [ ] Red/yellow when not healthy
- [ ] Refresh updates status

#### Environment Variables
- [ ] Displays API_BASE_URL
- [ ] Displays SUPABASE_URL
- [ ] Displays ADMIN_EMAIL
- [ ] Copy button for each variable
- [ ] "Copied" confirmation message

#### Documentation Links
- [ ] Main app link works
- [ ] Swagger API docs link works
- [ ] ReDoc link works
- [ ] External links open in new tab

## API Integration Tests

### Backend Connectivity
- [ ] Backend API is running and accessible
- [ ] Health check endpoint responds
- [ ] CORS headers allow admin domain

### User API
- [ ] GET /users returns user list
- [ ] Authorization header sent with requests
- [ ] Errors handled gracefully

### Patient API
- [ ] GET /patients returns patient list
- [ ] Patient search works
- [ ] Results format matches expectations

### Audit API
- [ ] GET /audit/logs returns logs
- [ ] Pagination works
- [ ] Action filter works

### Stats API
- [ ] GET /stats/counts returns counts
- [ ] Herb count is accurate
- [ ] Recipe count is accurate

### Health Check
- [ ] GET /health returns status
- [ ] Status field indicates health
- [ ] Version displayed correctly

## Error Handling

### Network Errors
- [ ] API timeout shows user-friendly error
- [ ] Network error displays retry option
- [ ] Loader appears during API calls
- [ ] Error messages clear when resolved

### Invalid Input
- [ ] Empty email field shows validation error
- [ ] Invalid email format rejected
- [ ] Empty password field shows error
- [ ] Search doesn't break with special characters

### Access Denied
- [ ] Non-admin emails rejected at login
- [ ] Expired token redirects to login
- [ ] 401 responses redirect to login
- [ ] 403 responses show access denied

## Performance

### Page Load Time
- [ ] Dashboard loads in under 2 seconds
- [ ] Users page loads quickly
- [ ] No console warnings about performance
- [ ] Images/icons load properly

### Memory Usage
- [ ] No memory leaks after 5+ minutes
- [ ] DevTools shows stable memory
- [ ] No console errors about memory

### Responsiveness
- [ ] No janky animations
- [ ] Buttons respond immediately
- [ ] Forms respond to input instantly

## Browser Compatibility

### Chrome/Edge (Latest)
- [ ] All features work
- [ ] Layout renders correctly
- [ ] No console errors

### Firefox (Latest)
- [ ] All features work
- [ ] Layout correct
- [ ] No compatibility issues

### Safari (Latest)
- [ ] All features work
- [ ] Touch interactions work
- [ ] Layout responds

### Mobile Browsers
- [ ] Responsive design works
- [ ] Touch interactions responsive
- [ ] Menu works on mobile
- [ ] No horizontal scroll

## Responsive Design

### Desktop (1920px)
- [ ] Full layout visible
- [ ] All navigation visible
- [ ] Tables have room
- [ ] Cards in grid layout

### Tablet (768px)
- [ ] Layout stacks appropriately
- [ ] Navigation works
- [ ] Tables scrollable if needed
- [ ] Mobile menu not shown

### Mobile (375px)
- [ ] Single column layout
- [ ] Hamburger menu visible
- [ ] Buttons touch-friendly
- [ ] Form fields full-width
- [ ] No horizontal scroll

## Security Validation

### Authentication
- [ ] Passwords not logged anywhere
- [ ] Tokens stored securely (httpOnly not applicable, Supabase handles)
- [ ] Session cleared on logout
- [ ] Cross-site request forgery (CSRF) protected

### Data Protection
- [ ] Sensitive data not displayed in URL
- [ ] API calls use HTTPS/SSL
- [ ] No sensitive data in console
- [ ] Environment variables not exposed to client (except NEXT_PUBLIC_)

### Admin Access
- [ ] Only specified admin email can login
- [ ] No backdoor access methods
- [ ] Audit log shows all admin actions
- [ ] Session timeout possible (implement as enhancement)

## Build & Deployment

### Production Build
- [ ] `npm run build` succeeds
- [ ] Build output size reasonable (<500MB)
- [ ] No warnings during build
- [ ] `npm start` runs successfully
- [ ] Production server runs on correct port

### Environment Files
- [ ] `.env.local` not committed to git
- [ ] `.env.example` is committed
- [ ] No secrets in code
- [ ] All vars documented

### Docker Build
- [ ] `docker build` succeeds
- [ ] `docker run` starts container
- [ ] Container responds to requests
- [ ] Health check passes

## Pre-Deployment Final Tests

### Complete User Flow
- [ ] New browser session
- [ ] Navigate to login page
- [ ] Login as admin
- [ ] View dashboard
- [ ] Check users
- [ ] Review audit logs
- [ ] Check settings
- [ ] Logout
- [ ] Cannot access without login

### All Pages Functional
- [ ] Dashboard loads metrics
- [ ] Users page lists users
- [ ] Audit page shows logs
- [ ] Settings shows backend status

### Error Scenarios
- [ ] Backend down shows error
- [ ] Invalid token handled
- [ ] Network error recoverable
- [ ] No unhandled exceptions

### Browser Console
- [ ] No JavaScript errors
- [ ] No TypeScript errors
- [ ] No deprecation warnings
- [ ] No security warnings

## Deployment to Staging

### Pre-Staging
- [ ] Code committed and pushed
- [ ] All tests pass locally
- [ ] No uncommitted changes

### Staging Deployment
- [ ] Deployed to staging environment
- [ ] Environment variables configured
- [ ] SSL certificate installed
- [ ] Domain pointing to staging

### Staging Testing
- [ ] Login works on staging
- [ ] All features functional
- [ ] API connectivity works
- [ ] Logs visible in admin panel
- [ ] Performance acceptable

## Post-Deployment Production

### Production Setup
- [ ] Deployed to production domain
- [ ] Environment variables correct
- [ ] HTTPS/SSL active
- [ ] Health checks passing

### Production Validation
- [ ] Admin can login
- [ ] Dashboard metrics accurate
- [ ] Users list complete
- [ ] Audit logs functional
- [ ] Settings accessible
- [ ] No errors in logs

### Monitoring
- [ ] Error tracking configured
- [ ] Logs being collected
- [ ] Performance metrics visible
- [ ] Alerts configured

### Documentation
- [ ] README.md completed
- [ ] DEPLOYMENT.md accurate
- [ ] Environment vars documented
- [ ] Support contacts listed

## Rollback Testing (If Needed)

- [ ] Previous deployment accessible
- [ ] Can rollback in <5 minutes
- [ ] Data not corrupted on rollback
- [ ] Users notified of rollback

---

**Status**: [ ] Not Started [ ] In Progress [ ] Complete

**Completed By**: _________________ **Date**: _________

**Notes**:
```
[Add any issues or observations here]
```

---

**All checks must pass before production deployment!**
