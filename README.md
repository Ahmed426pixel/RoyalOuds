# RoyaleOuds: the shop and its admin panel

The scroll-film site, with a working shop behind it:

- **Ordering:** customers pick a size and quantity on any product page or on the **Shop** page (`/shop`). The order goes into the bag (the drawer that slides in from the right), then to checkout.
- **Delivery:** every order is delivered by **Daewoo Fastex**. The courier's name and logo are shown on product pages, in the bag, at checkout and on every order page.
- **Paying, two ways only**, each switched on or off in the admin:
  - **cash on delivery**, paid to the Daewoo Fastex courier (with an optional upper limit)
  - **bank transfer** to the MCB account. The customer then sends the **payment screenshot on WhatsApp to 0327 9619800**: their order page shows the account details, three simple steps and a green "Send payment screenshot on WhatsApp" button with the order number and amount already written.
- **WhatsApp support:** a green WhatsApp button sits in the corner of every page (0327 9619800).
- **Admin panel** at `/admin`. Everything is editable there:
  - orders
  - products: name, web address, sizes in mg, g, ml, tola, kg or l, prices, old ("was") prices, stock, photos, the words over each film, and the title and description Google shows
  - every heading, button and sentence on the site, the questions and answers (FAQ) and the text about oud
  - the craft section and the policy pages
  - WhatsApp, e-mail, phone, delivery charges, the courier and its logo, ways to pay, bank details, e-mail alerts
  - Google: search words, Search Console and Bing verification, Instagram / Facebook / TikTok / YouTube links
  - viewing requests

## Run it on your computer (Windows, PowerShell, inside this folder)

    py -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe app.py

Then open http://localhost:5000 for the site and http://localhost:5000/admin for the admin.

## The admin login (fixed)

The username and password are fixed; there is no setup code any more. The username is in `config.py` (`ADMIN_USER`) and the password is kept there only as a secure hash (the password itself is not written anywhere in the code).

**To change the password:** open a console in this folder and run

    python set_admin_password.py

Type the new password twice (at least 12 characters), then reload the website. Every device that was logged in is logged out.

Safety built in: a login lasts 12 hours; after 6 wrong tries from one connection, logins from it are blocked for 15 minutes.

## After logging in for the first time

1. Open **Settings** and check:
   - the WhatsApp number (already 0327 9619800)
   - your real e-mail (the one there now is a placeholder)
   - **The Daewoo Fastex logo:** upload the official logo in **Settings → Delivery → Delivery company logo**.

     A PNG with a clear background looks best. The logo then replaces the truck icon and name everywhere. Until there is one, the name "Daewoo Fastex" is shown.
   - your website address, once you have bought your domain
2. The **Overview** page lists anything still left to set up.

The bank details are already filled in under **Settings → Bank account** (title, MCB Bank, account number, IBAN).

## Google and search (SEO)

Built in:
- a title, description and search words on every page, each editable (**Site text → Google and search engines**, and per product under **Products**). Product titles follow the way people search in Pakistan: "Oud Kinam (50 ml) Price in Pakistan | RoyalOuds".
- structured data that Google reads: the store, every product with its price in PKR, stock and delivery, breadcrumbs, the product list and the FAQ (so answers can show directly on Google)
- `sitemap.xml` (with product photos) and `robots.txt`, made automatically from your products
- share cards for WhatsApp, Facebook and X (the picture, title and price shown when a link is shared)
- a text section about oud and attar and a 10-question FAQ on the home page, written around what people search for
- the site icon (favicon) that Google shows next to your name
- private pages (admin, checkout, orders) are kept out of Google
- old links keep working: `/attar/sandool` and `/attar/sandal-oud` send visitors and Google to `/attar/indian-sandalwood`, and the same happens whenever you change a product's web address

What to do once the site is online (no one can promise first place on Google; these steps are what move a new shop up):
1. Buy the domain and put it in **Settings → Website address**.
2. Add the site to **Google Search Console** (https://search.google.com/search-console), choose the **HTML tag** method, paste the tag in **Settings → Google and social**, save, press **Verify**, then submit `sitemap.xml` under **Sitemaps**.
3. Do the same in **Bing Webmaster Tools**.
4. Create a free **Google Business Profile** for RoyaleOuds, with the website link and WhatsApp number.
5. Put the website link in your Instagram, Facebook and TikTok bios, and those links in **Settings → Google and social**.
6. Ask happy customers for Google reviews, and share product links (each has its own page).

## Films on phones, and reviews

- **Computers** scroll through each film picture by picture. **Phones and tablets** play it by themselves as a video: `public/films/<product>-p.mp4` (upright) and `-w.mp4` (wide). `python tools/build_videos.py` makes them from the frames (needs ffmpeg and opencv-python). After replacing one, raise `FILMS_VERSION` in `app.py`. A product with a scroll film but no video still scrolls on phones.
- **Reviews:** every product page has a Reviews section. A visitor's name and review show on the page straight away. In the admin, **Reviews** lists them all: change the name or text and press Save, or Delete. Links are refused, and one connection can post 5 an hour.

## Day to day

- **New order:**
  - It shows under **Orders** with a count in the menu, and by e-mail if you set up e-mail alerts.
  - Open the order, call or WhatsApp the customer (there is a button for it), and set the status: New, Confirmed, Sent or Delivered.
  - **Cash on delivery:** book the parcel with Daewoo Fastex. The order turns Paid when you mark it Delivered.
  - **Bank transfer:** when the screenshot arrives on WhatsApp, check in your bank app that the money has really arrived (screenshots can be faked), then set Payment to **Paid**, save, and send the parcel.
- **Cancelling an order** puts its bottles back in stock.
- **Packing slip:** "Print packing slip" on any order.
- **Excel:** "Download all orders" gives a CSV file that Excel opens.
- **Stock:** leave a size's stock box empty for unlimited. Put a number in it to count it down; the size shows "Sold out" at 0.
- **More sizes:** "+ Add another size" on a product adds a row; tick **Remove** to delete one.
- **Taking a product off the site:** untick "Show this product on the site". Deleting is permanent.
- **A new product without a film** gets a photo page with the same order box.
- **Text:** **Site text** has every word on the site. Empty a box to bring back the original. Put `*stars*` around words for the gold italic.

## Putting it online on Vercel (free Hobby plan)

The site runs on Vercel as one Python function, with three free parts connected to it:
- **the code** from GitHub (every `git push` makes a new deployment)
- **a Neon Postgres database** for products, orders, settings and text (Vercel cannot keep files, so the SQLite file is only used on your computer)
- **a Vercel Blob store** for pictures you upload in the admin (product photos, the courier logo)

Pictures, scripts and film frames are in `public/static/`: Vercel serves them from its CDN at `/static/...` without waking the site's own code.

Once:
1. **Import the repo:** in Vercel, **Add New → Project**, pick the GitHub repo, keep the preset Vercel suggests (Flask / Python), and deploy.
2. **Connect the database:** open the project → **Storage** → **Create** → **Neon** (Serverless Postgres) → free plan → **Connect** to this project. This sets `DATABASE_URL`.
3. **Connect Blob:** **Storage** → **Create** → **Blob** → access **Public** → **Connect** to this project. This sets `BLOB_READ_WRITE_TOKEN`.
4. **Redeploy:** **Deployments** → the newest one → **⋯ → Redeploy**. The first start creates the tables and fills in the seven products.

Then open the `.vercel.app` address, and `/admin` for the admin.

Good to know:
- Nothing else needs setting: the login-signing key is made once and kept in the database, and the admin login is in `config.py`.
- **Photos:** one upload can be at most about 4 MB on Vercel. The admin makes big phone photos smaller in the browser before sending them.
- **Your own domain:** project → **Settings → Domains**; then put it in **Settings → Website address** in the admin.
- **Logs:** if a page shows an error, the reason is under the project's **Logs** tab.

## Running it elsewhere

- **PythonAnywhere:** point its web app at `wsgi.py`, and map the URL `/static/` to the folder `static` (or `public/static`).
- **A VPS with gunicorn:** run `gunicorn wsgi:application` behind https.
- **https:** the live site must run on https. Login cookies are only sent over https; `python app.py` on your own computer is the one exception.
- **Uploads** without Vercel Blob go to `public/static/uploads/`. Keep that folder when you update the site.

## Your data and backups

Online, everything lives in the Neon database (Neon keeps its own backups; you can also export it from the Neon console) and uploaded pictures in Vercel Blob.

On your computer, everything you change lives in the `data` folder:
- `royalouds.db`: products, orders, settings and text
- `secret.key`: signs logins and bags (keep it secret; never share the `data` folder)

Back up the `data` folder and `public/static/uploads/` regularly. To update the site's code, replace the other files and keep these two folders.

**Updating from an older version:** an old `data/zarin.db` keeps working; the site renames the shop to RoyaleOuds in it once (new order numbers start with RO). The first time it starts, the site also updates the database once: Sandool becomes Sandal Oud (old links redirect), the card payment settings and Safepay keys are deleted, cash on delivery and bank transfer are both switched on, the WhatsApp number is set to 0327 9619800, and the old admin login is removed (the fixed login in `config.py` is used instead). Orders and products are kept.

## Checking that everything works

    python -m pip install pytest
    python -m pytest -q tests

There are 25 end-to-end tests. They run on a temporary database, so your real data is never touched (set `DATABASE_URL` to an empty Postgres database to run them on Postgres). They cover the bag, checkout, cash on delivery, bank transfer and its WhatsApp screenshot button, cash-on-delivery limits, stock and two customers racing for the last bottle, that card payment is gone everywhere, SEO (titles, structured data, sitemap, robots, favicon), the security headers, the fixed login and its guessing limit, every admin page, the form-token protection, product editing with photos and new sizes, changing a product's web address, the courier logo upload (and refusing files that are not pictures), cancelling and restocking, and CSV export.

## Files

- `app.py`: the public site, bag, checkout, SEO (sitemap, robots, structured data) and security headers
- `admin.py`: the admin panel
- `config.py`: where the data is kept, and the fixed admin login (hash only)
- `set_admin_password.py`: changes the admin password
- `store.py`: the database: SQLite on your computer, Postgres (Neon) online, and the one-time update of an older database
- `media.py`: where uploaded pictures are kept (Vercel Blob online)
- `vercel.json`: Vercel settings (film frames are served by the CDN only, cache times)
- `notify.py`: e-mails
- `texts.py`: every default wording on the site, including the FAQ and the Google titles
- `catalog.py`: the starting products, copied into the database on first run
- `templates/admin/`, `public/static/css/admin.css` and `public/static/js/admin.js`: the admin's pages, look and buttons
- `public/static/js/shop.js` and `public/static/css/shop.css`: the bag, the order boxes and checkout
- `tools/build_media.py`: makes the film frames from your videos

## January 2027

- **Prices:** every oil is sold as 3 ml, with a price in rupees and one in US dollars (**Products and prices**). Orders are charged in rupees.
- **Reviews** wait in the admin under **Reviews → Waiting for approval**. Only approved ones show on the site, with the verified mark. Customers can add up to three photos and give stars.
- **Logo:** `public/static/img/logo/` holds the logo and one logo per bottle. `icon-*.png`, `favicon.*` and `share.jpg` (the picture shown when a link is shared) are made from it.
- **Guides** (`/guides`) and the `/oud` and `/attar` pages are there for people searching on Google. Edit them under **Pages and guides** and **Site text**. Their starting text is in `guides.py`.
- **Purity wording** ("0% chemicals") is under **Site text → Purity**.
