# Plan: School CMS and Landing Page

**Goal.** School staff log in, edit and publish content, and the public landing page shows the change.
A reviewer can run the project from the README with Python only.

**Deadline.** Wednesday 2026-12-16, about 16:15. Target: submit on Tuesday evening.

**School.** UP Davao, a made-up city campus on Quezon Boulevard, Davao City. The site states that it is a demo and not an official UP website.

## Stack

| Part | Choice | Reason |
|---|---|---|
| Backend | Django 5.2 LTS | Login, forms, CSRF protection and migrations are built in |
| Database | SQLite | No database server to install |
| Pages | Django templates, one plain CSS file | No build step |
| Images | Pillow | Required by Django's `ImageField` |

Only two packages go in `requirements.txt`: Django and Pillow.

## Structure

```
Staff ---> /staff/ (CMS) ---> SQLite + media/ ---> / (landing page) ---> Public
                                   ^                       |
                                   +---- contact form -----+
```

| Model | Fields |
|---|---|
| SiteSettings (one row) | school name, tagline, hero heading, text and image, about heading, text and image, address, zip code, phone, email |
| Program | title, level, summary, image, order, status |
| News | title, body, image, publish date, status |
| Event | title, place, start, status |
| Testimonial | first name, last name, course, quote, photo, status |
| ContactMessage | first name, last name, email, body, received at, is read |

Status is `draft` or `published`. The landing page shows only published items.

Roles: an **Editor** creates and edits drafts. An **Admin** also publishes, deletes, and changes site settings.

## Steps

Program, News, Event and Testimonial share one set of list, form and delete views. This is the main time saver.

- [x] **1. Setup (30 min).** Project, one app, `.gitignore`, `requirements.txt`.
  Check: `manage.py check` passes and the start page opens.
- [x] **2. Models and demo data (1 h).** Models, migrations, `seed` command with both roles and sample content.
  Check: `seed` runs twice without duplicates.
- [x] **3. Staff CMS (2.5 h).** Login, dashboard, shared content screens, settings, message inbox.
  Check: each content type can be added, edited, published and deleted in the browser.
- [ ] **3b. Vercel.** Log in, link the project, add a hosted database and image storage, deploy.
  Vercel does not keep SQLite data or uploaded files between requests.
  Check: content edited on the live site is still there after a new deployment.
- [ ] **4. Landing page (2 h).** Hero, about, programs, news, events, testimonials, contact form. News detail page.
  Check: correct at 375 px and 1280 px; a message sent from the form appears in the inbox.
- [ ] **5. Tests (45 min).** Drafts stay hidden; visitors cannot open the CMS; an Editor cannot publish or delete;
  the contact form saves; a non-image upload is rejected.
  Check: `manage.py test` passes.
- [ ] **6. README and review (45 min).** Run steps, demo accounts, screenshots, credits, code and security review.
  Check: a fresh clone runs from the README steps alone.
- [ ] **7. Walkthrough (1 h).** Trace one request from URL to database to page. Make one small change unaided.
- [ ] **8. Submit.** Push, give BeyondAI access to the repository, send the link.
  Check: the link opens for someone other than the owner.

Build time is about 7.5 hours, plus Vercel and the walkthrough.

**If time runs short, cut in this order:** testimonials, news detail page, the Editor role.

**Not included:** student accounts, enrolment, payments, page builder, rich text editor.

## Design

- Motif: the UP Mindanao website (https://upmin.edu.ph). Style only: no UP seal, photos or text.
- Colors: maroon `#8a1538`, forest green `#00573f`, gold arrows for links, white background.
- Type: humanist serif headings (Optima, Palatino), sans-serif body text.
- Layout: maroon top bar, centered introduction, alternating half-photo and half-text panels with a diamond emblem, then a dated news list.
- Avoid: gradients, emoji icons, rows of identical rounded cards, and slogans that could fit any school.
- Text: specific and local. No invented rankings or awards.
- CMS: plain and dense, with the same labels that staff see on the landing page.
- Photos: Wikimedia Commons, credited in `content/seedImages/CREDITS.md`.

## Code style

- No comments or docstrings in any code file.
- Descriptive camelCase names for variables, fields and functions: `schoolName`, `addressComplete`, `zipCode`.
- Classes stay in PascalCase. Names that Django requires stay as they are: `urlpatterns`, `get_queryset`.
- Short functions.
- No code that cannot be explained in an interview.
- Commit after each step, at the time the work is done.
- Any borrowed code or asset is credited in the README.
