# School CMS and Landing Page

A landing page for UP Davao, a made-up city campus on Quezon Boulevard in Davao City, and the CMS that its staff use to manage what the page shows. This is a demo project, not an official University of the Philippines website.

**Live demo:** https://school-cms-landing-page.vercel.app

![The landing page](screenshots/landingPage.jpg)

## Run the project

You need Python 3.12 or newer. No database server is needed.

1. Clone the repository and open its folder.

   ```
   git clone https://github.com/rbodarve/SchoolCMS_LandingPage.git
   cd SchoolCMS_LandingPage
   ```

2. Create and activate a virtual environment.

   Windows (PowerShell):

   ```
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   ```

   If PowerShell blocks the script, run `Set-ExecutionPolicy -Scope Process RemoteSigned` and activate again.

   macOS or Linux:

   ```
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. Install the packages, create the database and add the demo content.

   ```
   pip install -r requirements.txt
   python manage.py migrate
   python manage.py seed
   ```

4. Start the server.

   ```
   python manage.py runserver
   ```

5. Open http://127.0.0.1:8000 for the landing page and http://127.0.0.1:8000/staff/ for the CMS.

| Local account | Password | Role |
|---|---|---|
| `admin` | `upDavaoAdmin1` | Admin |
| `editor` | `upDavaoEditor1` | Editor |

These passwords work only on a local copy. The live demo uses different ones.

## Try it

1. Log in as `editor` and add a news item. It is saved as a draft and does not appear on the landing page.
2. Log out, then log in as `admin`. The draft is listed on the dashboard under "Drafts to review".
3. Open it, set the status to Published and save. It now appears on the landing page.
4. Send a message with the contact form. It appears in the CMS under Messages.

## Features

| | Editor | Admin |
|---|---|---|
| Add programs, news, events and testimonials | Yes, as drafts | Yes |
| Edit content | Drafts only | Yes |
| Publish, delete and restore content | No | Yes |
| Read contact messages | No | Yes |
| Change the school name, hero, about text and contact details | No | Yes |
| Add and deactivate staff accounts, change roles and reset passwords | No | Yes |
| See the audit log of who changed, published or deleted what | No | Yes |

- The landing page shows only published content. News appears from its publish date, and events stay until the end of their day.
- Staff can preview a saved draft on the public page before it is published. Visitors cannot open the preview.
- Staff can change their own password. This logs them out of other browsers. On the live demo, this page and the staff accounts page are read-only.
- Uploaded images must be JPG or PNG files of up to 2 MB.
- Deleted content can be restored as a draft, or deleted permanently. Deleted contact messages cannot be restored.
- Replacing an image or permanently deleting an item also deletes the old image file.
- The CMS menu shows Admins how many contact messages are unread.
- The contact form has a hidden field that catches simple bots, and accepts 5 messages per address every 15 minutes.
- The log in page blocks an address for up to 15 minutes after 10 failed attempts.

![The CMS dashboard](screenshots/dashboard.jpg)

![Editing a news item](screenshots/editNews.jpg)

![The audit log](screenshots/auditLog.jpg)

## How it works

```
Staff ---> /staff/ (CMS) ---> database + images ---> / (landing page) ---> Public
                                   ^                       |
                                   +---- contact form -----+
```

| Path | What it is |
|---|---|
| `content/models.py` | The database tables |
| `content/views.py` | The public pages |
| `content/staffViews.py` | The CMS. The four content types share one set of list, add, edit and delete views |
| `content/forms.py` | The CMS forms and the contact form |
| `content/management/commands/seed.py` | The demo content, roles and accounts |
| `content/attempts.py` | The limits on log in attempts and contact messages |
| `content/blobStorage.py` | Image storage for the live demo |
| `content/templates/` and `content/static/` | The pages, styles and fonts |
| `content/tests.py` | The tests |
| `schoolSite/` | Project settings and URLs |

Built with Django 5.2, Django templates and plain CSS. A local copy uses SQLite and a `media` folder. The live demo runs on Vercel with a Neon Postgres database and Vercel Blob, because Vercel does not keep local files.

## Run the tests

```
python manage.py test
```

## Known limits

- Staff who forget their password must ask an Admin to reset it. There is no reset by email.
- The limits on messages and log in attempts count per network address. They slow down an attack from many addresses, but do not stop it.

## Credits

- Visual style inspired by the [UP Mindanao website](https://upmin.edu.ph). Its seal, text and code are not used.
- Photos from Wikimedia Commons. They show the real UP Mindanao campus and Quezon Boulevard. Authors and licenses are in [content/seedImages/CREDITS.md](content/seedImages/CREDITS.md).
- Fonts: Marcellus and Mulish, under the SIL Open Font License. The license files are in `content/static/content/fonts`.
