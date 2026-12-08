# FDA SafeWatch

Public food-safety complaint reporting and action tracking platform built with **React**, **Node.js/Express**, **MongoDB**, JWT auth, and Multer uploads.

## Public site behavior

- **Frontend** runs at `http://localhost:5173`
- **API** runs at `http://localhost:5000`
- **Report an Issue** requires citizen login/registration first
- **Track Issue** is public — anyone with a tracking code can check status
- **Admin panel is not linked** on the public site. Officers use the hidden URL: `http://localhost:5173/#admin`

## Run locally
.
1. Install dependencies:

   ```bash
   npm install
   npm run install:all
   ```

2. Create `server/.env` from `.env.example`. Set `CLIENT_ORIGIN=http://localhost:5173` for local development.

3. Start MongoDB locally, or set `MONGO_URI` to an Atlas connection string.

4. Seed officer accounts:

   ```bash
   npm run seed
   ```

5. Start the app:

   ```bash
   npm run dev
   ```

Open `http://localhost:5173`. The backend is available separately at `http://localhost:5000`.

## Decision Tree analytics (officer Analytics page only)

The protected officer Analytics tab can separately show Decision Tree predictions for open-complaint outcomes, complaint type, and district risk. Actual status, type, district-density, and hotspot counts are never replaced. Predictions are not stored on complaints and are not displayed on submission, tracking, public, or mobile screens.

The bundled severity dataset is synthetic and is not used by the Decision Tree trainer. Supply a verified historical CSV with `description`, `category`, `district`, `status`, and `createdAt`, then train the models. Status training uses only final `resolved`, `closed`, and `fake` records; risk labels are following-30-day volume tertiles and its features use only preceding windows.

The Analytics trend chart also fits ARIMA(1,0,1) to the authorised officer's dated, live complaint-volume history and shows a clearly separated seven-day forecast. It does not produce a forecast unless it has at least 14 days of varying dated history.

In a second terminal, start the ML service before starting the Node API:

```bash
cd ml-service
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python train_decision_trees.py data/verified_complaints.csv
python main.py
```

Set `ML_SERVICE_URL=http://127.0.0.1:8000` in `server/.env` (this is the default). If it is not running, the existing analytics stay available and the Analytics tab shows an ML-unavailable state.

Run the relevant tests with:

```bash
cd server && npm test
cd ../ml-service && python -m unittest discover -s tests
```

## Deploy separately

1. Deploy the `server` folder as a Node service. Set its `MONGO_URI`, `JWT_SECRET`, other server variables, and `CLIENT_ORIGIN` to the deployed frontend URL.
2. Deploy the `client` folder as a static site with build command `npm run build` and publish directory `dist`.
3. Before the frontend build, set `SAFEWATCH_API_BASE_URL` in `client/public/config.js` to the deployed API URL. Set the public Carto and Google client values there too if used.

## Publish an Android app update

The Android app checks `GET /api/app-version` at launch and offers to download and install a newer APK. To publish a release:

1. Increment `expo.version` in `mobile-app/app.json` and build a new Android APK with EAS (for example, `eas build --platform android --profile production`).
2. Upload the APK to a public HTTPS location that provides a direct file download.
3. Set these environment variables on the deployed API service, then redeploy it:
   - `APP_VERSION`: the same version as `expo.version` in the APK.
   - `APP_APK_URL`: the direct HTTPS APK download URL.
   - `APP_RELEASE_NOTES`: optional text shown in the update prompt.
   - `APP_FORCE_UPDATE`: optional `true` to hide the Later action; defaults to `false`.

With `APP_APK_URL` empty, the endpoint reports no installable update and the app will not show an update prompt. Android may ask users to allow FDA SafeWatch to install unknown apps before opening the downloaded APK. This APK flow applies to Android; iOS releases must go through the App Store.

The client has no server secrets. Do not copy the backend `.env` file into it.

## Demo credentials

**Super admin**

- Phone: `9999999999`
- Password: `Admin@12345`
- Admin URL: `http://localhost:5173/#admin`

**Citizens**

- Register at `http://localhost:5000/#login` before submitting a complaint

## Stack

| Layer    | Technology                          |
|----------|-------------------------------------|
| Frontend | React 18 (CDN, no build step)       |
| Backend  | Node.js + Express                   |
| Database | MongoDB + Mongoose                  |
| Auth     | JWT (citizens + officers)           |
| Uploads  | Multer (evidence photos/videos)     |

## API routes

| Method | Route                              | Access   |
|--------|------------------------------------|----------|
| POST   | `/api/auth/users/register`         | Public   |
| POST   | `/api/auth/users/login`            | Public   |
| POST   | `/api/auth/login`                  | Officer  |
| POST   | `/api/complaints/check-duplicates` | Citizen  |
| POST   | `/api/complaints`                  | Citizen  |
| GET    | `/api/complaints/track/:code`      | Public   |
| GET    | `/api/complaints`                  | Officer  |
| GET    | `/api/complaints/:id`              | Officer  |
| PATCH  | `/api/complaints/:id/status`       | Officer  |
