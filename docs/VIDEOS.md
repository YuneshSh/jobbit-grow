# Lesson videos: YouTube with an R2 backup

Every lesson video plays inside the site, in a pop-up player.

- **YouTube first.** When a lesson has a YouTube link, the site always tries YouTube. Unlisted videos embed fine, so they play from YouTube even before their publish time, with a banner: *"Early access: this video premieres on YouTube on Mon, 14 Dec, 7:30 PM GMT+5:30."* (in each viewer's own time zone). The "Open on YouTube" link stays hidden until the publish time.
- **R2 as the fallback.** If YouTube can't play it (a scheduled video is private until it publishes, or it was removed or is blocked on the viewer's network), the site switches to our own copy on Cloudflare R2, with the same early-access banner before the publish time.
- **No YouTube link yet:** the R2 copy plays.
- Under every video there is a **Subscribe** button for How It Clicks. It opens YouTube's own subscribe prompt; nothing is locked behind it.

The videos themselves are never edited: every banner lives on the site.

## The one file to edit: `topics/videos.json`

```json
"r2Base": "https://pub-xxxxxxxx.r2.dev",
...
"sql": {
  "01": {"file": "SQ-EP01-Joins.mp4", "youtube": "https://youtu.be/AbCdEfGhIjK", "live": "2026-12-14T19:30:00+05:30"},
```

- `r2Base`: the bucket's public address, no slash at the end. Set it once.
- `file`: the mp4's name in the bucket. Already filled in for SQL, Selenium, Java and k6 (69 videos), using the episode names from the HowItClicks folders, e.g. `SE-EP01-Locators.mp4`.
- `youtube`: the YouTube link. Leave it empty until you have it; the R2 copy plays meanwhile with a "Coming to YouTube soon" banner.
- `live`: the date and time the video goes public on YouTube, with `+05:30` for Colombo time.

Playwright videos are already public, so their YouTube links stay in `topics/playwright.json`. Their R2 copies are listed in `videos.json` as a backup only.

The bucket is flat, so every file name must be unique across all courses. SQL, Selenium, Java and k6 use episode names with a course prefix (`SQ-`, `SE-`, `JA-`, `K6-`), so they never clash. Playwright keeps its older names; its lesson 05 is uploaded as `pw-05-page-object-model.mp4`.

Live bucket: `https://videos.jobbit.me` (custom domain on the `grow-videos` bucket).

## One-time setup: the R2 bucket (free tier)

All 34 videos are about 0.4 GB. R2's free tier gives 10 GB of storage and free downloads, so this costs nothing. Cloudflare may ask you to add a payment method before it turns R2 on; you are not charged within the free tier.

1. Cloudflare dashboard → **R2 Object Storage** (left sidebar, under Storage & databases) → **Create bucket**.
2. Name it `grow-videos`, leave the location on **Automatic**, click **Create bucket**.
3. Open the bucket → **Settings** → **Public access**:
   - **Recommended:** under **Custom Domains**, click **Add**, enter `videos.jobbit.me`, and confirm. Cloudflare adds the DNS record for you. Your `r2Base` is `https://videos.jobbit.me`.
   - **Quick start:** under **Public Development URL** (r2.dev), click **Enable** and type `allow`. Copy the `https://pub-….r2.dev` address; that is your `r2Base`. Cloudflare limits how much traffic the r2.dev address can take, so switch to the custom domain before the site gets busy.
4. Open the bucket's **Objects** tab → **Upload** → drag in every `SQ-EP…`, `SE-EP…`, `JA-EP…` and `K6-EP…` `.mp4` from the `HowItClicks` series folders (leave out the `00-sample…` and preview files). Upload them straight into the bucket, not into a folder, and keep the file names as they are.
5. Check one: open `r2Base` + `/SQ-EP01-Joins.mp4` in a browser. It should play.
6. Send the `r2Base` address, and it goes into `topics/videos.json`.
