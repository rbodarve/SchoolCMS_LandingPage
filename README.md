# UP Davao School CMS

A landing page for UP Davao, a made-up city campus, and the CMS that its staff use to manage what the page shows. This is a demo project, not an official University of the Philippines website.

Live demo: https://school-cms-landing-page.vercel.app

## Tools

- Python 3.12+
- Django 5.2
- SQLite (the live demo uses Postgres)
- Plain HTML and CSS

## How to run

Install Python 3.12 or newer. No database server is needed.

```
git clone https://github.com/rbodarve/SchoolCMS_LandingPage.git
cd SchoolCMS_LandingPage
python -m venv .venv
```

Activate the environment:

```
# Windows (PowerShell)
.venv\Scripts\Activate.ps1

# macOS or Linux
source .venv/bin/activate
```

If PowerShell blocks the script, run `Set-ExecutionPolicy -Scope Process RemoteSigned` and activate again.

Install the packages:

```
pip install -r requirements.txt
```

Create the database and add the demo content:

```
python manage.py migrate
python manage.py seed
```

Start the site:

```
python manage.py runserver
```

- Open http://localhost:8000 for the landing page
- Open http://localhost:8000/staff/login/ for the login
  - Admin: `admin` / `upDavaoAdmin1`
  - Editor: `editor` / `upDavaoEditor1`
- Open http://localhost:8000/staff/ for the CMS dashboard

These passwords work only on a local copy. The live demo uses different ones.

Run the tests:

```
python manage.py test
```

## Env (optional)

A local copy needs none of these.

```
DJANGO_DEBUG=false
DJANGO_SECRET_KEY=string            # required when debug is off
DJANGO_ALLOWED_HOSTS=example.com    # separate several with commas
DATABASE_URL=postgresql://...       # Postgres with SSL, instead of SQLite
BLOB_READ_WRITE_TOKEN=string        # Vercel Blob, instead of the media folder
ADMIN_PASSWORD=string               # used by seed for a new admin account
EDITOR_PASSWORD=string              # used by seed for a new editor account
```

## Figma

https://www.figma.com/proto/AzVXM0PmtY4qMdKaXpNkOi/SchoolCMS_Prototype?page-id=24%3A2&node-id=24-4&starting-point-node-id=24%3A4&scaling=scale-down-width&hide-ui=1

## What staff can do

- **Editor:** add programs, news, events and testimonials as drafts, then edit and preview them.
- **Admin:** also publish, delete and restore content, read contact messages, change the site settings, manage staff accounts and see the audit log.

On the live demo, the password and staff accounts pages are read-only.

## Screenshots

![The landing page](screenshots/landingPage.jpg)

![The CMS dashboard](screenshots/dashboard.jpg)

![Editing a news item](screenshots/editNews.jpg)

![The audit log](screenshots/auditLog.jpg)

## Credits

- Visual style inspired by the [UP Mindanao website](https://upmin.edu.ph). Its seal, text and code are not used.
- Photos from Wikimedia Commons. Authors and licenses are in [content/seedImages/CREDITS.md](content/seedImages/CREDITS.md).
- Fonts: Marcellus and Mulish, under the SIL Open Font License. The license files are in `content/static/content/fonts`.
