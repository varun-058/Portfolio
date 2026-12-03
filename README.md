# Developer Portfolio — Django Full-Stack Application

A database-driven, two-app Django developer portfolio (`user_app` for the strictly read-only public showcase and `admin_app` for staff-protected content management) with dark/light theming, GSAP/AOS animations, Chart.js analytics, technical case studies, API documentation, code snippets, and SEO support.

## Key Features

- **Public Portfolio (`user_app`)**: Strictly read-only (`GET`/`HEAD`/`OPTIONS`) pages for Home, About (with Technical Knowledge notes), Skills (Chart.js radar + category filtering), Projects (case studies, architecture diagrams, API endpoint docs, code snippets with copy-to-clipboard, related projects, prev/next navigation), Experience timeline, Education, Certifications & Achievements, Contact, and safe Resume PDF viewing/downloading.
- **Admin Console (`admin_app`)**: Staff-only (`StaffRequiredMixin`) dashboard with real ORM analytics, completeness checklist, Chart.js overview, full CRUD for all portfolio modules, draft project preview (`?preview=1`), versioned resume management, image/PDF content validation, and automatic orphaned file cleanup.
- **SEO & Reliability**: Dynamic `<title>`, meta descriptions, canonical URLs, Open Graph & Twitter metadata, `Person` & `SoftwareSourceCode` JSON-LD, dynamic `/sitemap.xml` and `/robots.txt`, custom `400`/`403`/`404`/`500` error pages, and `LocMemCache` with signal-based invalidation.

## Technology Stack

- **Backend**: Python 3.14, Django 6.1.2, Pillow 12.3.0, SQLite (PostgreSQL/MySQL ORM-compatible)
- **Frontend**: HTML5, CSS3, Bootstrap 5.3.3, Vanilla JavaScript, GSAP 3.12.5 + ScrollTrigger, AOS 2.3.4, Chart.js 4.4.4, Lucide Icons

## Project Structure

```text
Portfolio/
├── manage.py
├── requirements.txt
├── portfolio_project/      # Settings, root URLs, error handlers, WSGI/ASGI
├── admin_app/              # Models, validators, signals, services, forms, staff CRUD views
├── user_app/               # Context processor, read-only public views, sitemap & robots
├── static/                 # CSS (theme, public, admin), JS (theme, main, admin), SVG assets
├── templates/              # Shared base, components, user_app, and admin_app templates
└── docs/                   # Architecture & technical interview guide
```

## Local Setup (Windows PowerShell)

1. Create and activate the virtual environment:

   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```

2. Install dependencies:

   ```powershell
   pip install -r requirements.txt
   ```

3. Optional environment variables (defaults are provided for local development):

   ```powershell
   $env:DJANGO_SECRET_KEY = "your-local-secret-key"
   $env:DJANGO_DEBUG = "True"
   $env:DJANGO_ALLOWED_HOSTS = "localhost,127.0.0.1"
   ```

4. Apply database migrations:

   ```powershell
   python manage.py migrate
   ```

5. Create a staff superuser for the admin panel:

   ```powershell
   python manage.py createsuperuser
   ```

6. Run checks and automated tests:

   ```powershell
   python manage.py check
   python manage.py test
   ```

7. Start the development server:

   ```powershell
   python manage.py runserver
   ```

## Key URLs

- Public Portfolio: `http://127.0.0.1:8000/`
- Admin Login: `http://127.0.0.1:8000/admin-panel/login/`
- Admin Dashboard: `http://127.0.0.1:8000/admin-panel/`
- Sitemap & Robots: `/sitemap.xml` and `/robots.txt`

## Documentation

See [docs/ARCHITECTURE_AND_INTERVIEW_GUIDE.md](docs/ARCHITECTURE_AND_INTERVIEW_GUIDE.md) for the complete architecture walkthrough and project-specific Python/Django interview question bank.
