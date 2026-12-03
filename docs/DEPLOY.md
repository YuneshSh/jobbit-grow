# Deploy Grow to Cloudflare Pages at grow.jobbit.me

Pages is free and redeploys automatically on every push to `main`. You only do this once.

## 1. Connect the GitHub repo

1. Open the Cloudflare dashboard and go to **Workers & Pages** (left sidebar, under Compute).
2. Click **Create application**, open the **Pages** tab (if you only see Workers options, click the "Looking to deploy Pages? Get started" link), then choose **Import an existing Git repository**.
3. Click **Connect GitHub**, sign in, and allow Cloudflare access to **YuneshSh/jobbit-grow** (choosing "Only select repositories" is fine).
4. Select **jobbit-grow** and click **Begin setup**.
5. Set:
   - Project name: `jobbit-grow` (this gives you `jobbit-grow.pages.dev`; if taken, use another name and note it for step 3 below)
   - Production branch: `main`
   - Framework preset: **None**
   - Build command: *(leave empty)*
   - Build output directory: `/`
6. Click **Save and Deploy**. After about a minute the site is live at `https://jobbit-grow.pages.dev`.

From now on, every push to `main` deploys to production, and every other branch gets its own preview link.

## 2. Add grow.jobbit.me

Always add the domain inside the Pages project first. Adding only a DNS record, without this step, gives a 522 error.

1. In the **jobbit-grow** Pages project, open **Custom domains** and click **Set up a custom domain**.
2. Enter `grow.jobbit.me` and continue.

Then follow the case that matches where jobbit.me's DNS is managed.

### Case A: jobbit.me is already on Cloudflare

Click **Activate domain**. Cloudflare creates the DNS record for you (a CNAME `grow` pointing to `jobbit-grow.pages.dev`, proxied). Done.

Check: in the jobbit.me zone, **DNS > Records** should list `grow  CNAME  jobbit-grow.pages.dev`.

### Case B: jobbit.me is with another provider (GoDaddy, Namecheap, etc.)

1. Log in to that provider's DNS settings for jobbit.me.
2. Add a record:
   - Type: **CNAME**
   - Name / Host: `grow`
   - Value / Target: `jobbit-grow.pages.dev`
   - TTL: Auto (or 1 hour)
3. Save, then go back to Cloudflare and click **Check DNS records** on the custom domain.

This only affects `grow.jobbit.me`. The rest of jobbit.me (website, email) is untouched.

## 3. Wait for SSL

The domain shows **Verifying**, then **Active**. Usually a few minutes, sometimes up to a day while DNS spreads. Cloudflare issues the HTTPS certificate automatically. Then open https://grow.jobbit.me.

## Troubleshooting

- **522 error**: the domain wasn't added under the Pages project's Custom domains. Do step 2.1.
- **Stuck on Verifying (Case B)**: check the CNAME has Name `grow` (not `grow.jobbit.me.jobbit.me`) and target exactly `jobbit-grow.pages.dev`. Some providers need the target with a trailing dot.
- **CAA records**: if jobbit.me has CAA records, they must allow Cloudflare's certificate authorities (letsencrypt.org, pki.goog, ssl.com), or the certificate can't be issued.
- **Old content after a push**: check the deployment finished under the project's **Deployments** tab, then hard-refresh.
