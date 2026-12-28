# EEGAMORA – One TechBridge, Zero Hunger

Responsive frontend prototype for a food donation and redistribution platform connecting food donors with NGOs and community receivers.

## Included
- Dashboard overview and impact summary
- Add and browse food donations
- Search by food, donor or location; filter by category
- Create food requests and view request status
- Basic category analytics
- Responsive desktop/mobile layout
- Browser localStorage demo persistence and reset option

## Technology
HTML5, CSS3 and vanilla JavaScript. No package installation or build step is needed.

## Run
1. Extract `EEGAMORA_Frontend.zip`.
2. Open `index.html` in Chrome, Edge or Firefox.

For development, open the folder in VS Code and use the Live Server extension.

## Files
- `index.html` – interface and forms
- `styles.css` – styling and responsive layout
- `app.js` – sample data, navigation, donation/request interactions
- `README.md` – setup and usage guide

## Test the prototype
1. Open Food donations and add a listing.
2. Search/filter the donation list.
3. Click Request food on a listing.
4. Open Requests to view the request.
5. Open Analytics to view category counts.
6. Reset demo data to restore sample entries.

## Important limitation
This is a frontend-only prototype. Entries are saved in the current browser using localStorage; they are not shared with other users/devices. There is no real login, Python API, MySQL database, role-based access, live donor notification, geolocation matching or AI prediction yet. Do not store passwords in localStorage.

## Suggested backend API contract
- `POST /api/auth/register`, `POST /api/auth/login`
- `GET /api/donations`, `POST /api/donations`
- `GET /api/requests`, `POST /api/requests`
- `PATCH /api/requests/:id/status`
- `GET /api/analytics/summary`
- `GET /api/matching/suggestions`

Connect these endpoints in `app.js` when the Python backend and MySQL schema are ready. The backend should validate quantities, expiry, contact information, food-safety details and user permissions.

## Four-member team mapping
1. Member 1: UI structure, navigation, user registration/login screens and profile.
2. Member 2: donor dashboard, donation form, listing and filters.
3. Member 3: receiver requests, request status and donor–receiver matching.
4. Member 4: admin view, analytics and AI demand-prediction integration.

Food-safety note: only list food that has been safely prepared, handled, stored and transported. Add allergen and pickup information in the production version.
