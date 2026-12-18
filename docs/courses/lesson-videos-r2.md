# Lesson videos on Cloudflare R2 (Plan AV)

Admins upload each SQL lesson's video in **Admin > Practice > Courses > SQL > Lesson videos**
(`/admin/practice-courses/sql/videos`). The browser sends the file straight to a Cloudflare R2 bucket with a
short-lived signed address; the API only signs the address, checks the stored file and saves one record per lesson
(MongoDB `course_videos`). Course mode and the lesson page then play the video instead of "Video coming soon".
Code: `backend/app/courses/videos.py`, `frontend/src/pages/admin/live/LessonVideosAdmin.jsx`,
`frontend/src/lib/lessons/videos.js`.

## One-time setup in Cloudflare

1. Cloudflare dashboard > **R2 Object Storage** > **Create bucket**. Name: `nm7-course-videos`. Location: Automatic.
   Default storage class: Standard.
2. Open the bucket > **Settings** > **Public access** > **R2.dev subdomain** > **Allow** (type `allow` to confirm).
   Copy the **Public R2.dev Bucket URL** (looks like `https://pub-0123abcd.r2.dev`). This is `R2_PUBLIC_BASE_URL`.
3. Same Settings page > **CORS policy** > **Add CORS policy**, paste exactly this and save:

   ```json
   [
     {
       "AllowedOrigins": ["https://nm7.si", "https://www.nm7.si"],
       "AllowedMethods": ["PUT", "GET", "HEAD"],
       "AllowedHeaders": ["Content-Type"],
       "ExposeHeaders": ["ETag"],
       "MaxAgeSeconds": 3600
     }
   ]
   ```

   Without it the admin page says the upload was blocked (CORS). Add `http://localhost:5173` to `AllowedOrigins`
   only if you upload from a local build.
4. R2 overview page > **Manage R2 API Tokens** (Account details, right side) > **Create API token**.
   Name: `nm7 course videos`. Permissions: **Object Read & Write**. Specify bucket(s): **Apply to specific buckets
   only** > `nm7-course-videos`. TTL: Forever. Create. Copy the **Access Key ID** and the **Secret Access Key** now
   (the secret is shown once). Do not use the "Token value" or the S3 endpoint shown there; they are not needed.
5. The **Account ID** is on the R2 overview page (Account details). It is also the first part of the S3 endpoint
   `https://<account id>.r2.cloudflarestorage.com`.

## The five values in Render (service nm7-api > Environment)

| Key | Value |
| --- | --- |
| `R2_ACCOUNT_ID` | the Account ID (step 5) |
| `R2_ACCESS_KEY_ID` | the Access Key ID (step 4) |
| `R2_SECRET_ACCESS_KEY` | the Secret Access Key (step 4) |
| `R2_BUCKET` | `nm7-course-videos` |
| `R2_PUBLIC_BASE_URL` | the Public R2.dev Bucket URL (step 2), no slash at the end |

Save; Render redeploys. Until all five are set the page says "Video storage not set up", the upload buttons are
hidden and every lesson keeps "Video coming soon".

## Notes

- Files: MP4 or WebM, up to 500 MB. Each upload address works for 15 minutes and only for that exact type and size.
  Stored as `courses/sql/<lesson id>/<time>.mp4`; replacing deletes the old file after the new one is saved.
- The site's Content-Security-Policy (`frontend/vercel.json`) allows uploads to `https://*.r2.cloudflarestorage.com`
  and playing from `https://*.r2.dev`. A custom domain for the bucket (for example `videos.nm7.si`, Cloudflare's
  recommendation for production traffic; r2.dev is rate limited) must be added to `media-src` there, and then
  `R2_PUBLIC_BASE_URL` changed to it. Already saved videos keep their old URL until uploaded again.
- An upload that is started but never saved (the tab closed half way) leaves a file in the bucket that nothing uses.
  Optional: bucket > Settings > Object lifecycle rules can delete such files, but a rule on the `courses/` prefix
  would also delete live videos, so delete them by hand if it ever matters.
- Not personal data: a record holds the uploading admin's user id, never a student's. Every save, replace and remove
  is in the admin audit log (`course_video.save`, `course_video.replace`, `course_video.remove`).
