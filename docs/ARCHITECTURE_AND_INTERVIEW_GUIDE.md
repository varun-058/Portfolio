# Architecture & Technical Interview Readiness Guide

This document explains the exact implementation of the Django portfolio application (`admin_app` and `user_app`) and provides a project-grounded technical interview question bank.

## Part 1: Architecture & Implementation Walkthrough

1. **Why Django Was Selected**
   - Django provides built-in ORM migrations, form/model validation, PBKDF2 password hashing, session management, CSRF middleware, class-based generic views, and `FileResponse` streaming out of the box—matching the project's requirement for minimal dependencies (`Django==6.1.2` and `pillow==12.3.0`).
2. **Why the Project Uses Two Applications (`admin_app` and `user_app`)**
   - `admin_app` owns the database schema (`models.py`), validators, file-lifecycle signals, service layer (`services.py`), forms, staff authentication, and CRUD management views under `/admin-panel/`.
   - `user_app` is strictly read-only (`ReadOnlyMixin` with `http_method_names = ['get', 'head', 'options']`) and serves public pages, SEO endpoints (`/sitemap.xml`, `/robots.txt`), custom error views, and resume downloads under `/`.
3. **How Admin Authentication Works**
   - `AdminLoginView` subclasses Django's `LoginView` with `AdminLoginForm`, checks `user.is_staff` in `form_valid()` (rejecting non-staff users before calling `auth_login`), and configures session expiry (`SESSION_COOKIE_AGE = 8 hours`, or browser-close when "remember" is unchecked). `AdminLogoutView` subclasses `LogoutView` (POST-only).
4. **How Public Read-Only Permissions Work**
   - Every public view in `user_app/views.py` inherits `ReadOnlyMixin` (`http_method_names = ['get', 'head', 'options']`), returning `405 Method Not Allowed` for `POST`/`PUT`/`PATCH`/`DELETE`. Every `admin_app` view inherits `StaffRequiredMixin` (`LoginRequiredMixin` + `UserPassesTestMixin`), redirecting anonymous users to `admin_app:login` (`302`) and raising `PermissionDenied` (`403`) for non-staff users.
5. **How Django ORM Is Used**
   - Custom querysets (`ActiveQuerySet`, `ProjectQuerySet`, `SkillQuerySet`, `ExperienceQuerySet`) encapsulate `.active()`, `.published()`, `.featured()`, and `.with_relations()` (`prefetch_related('technologies', 'gallery_images', 'api_endpoints', 'code_snippets')`).
   - `get_dashboard_analytics()` in `admin_app/services.py` uses `aggregate(latest=Max('updated_at'))` and `.count()` queries without fabricated data.
6. **How Database Relationships Are Designed**
   - `Project` -> `Skill` (`ManyToManyField`, `related_name='projects'`), `Experience` -> `Skill` (`ManyToManyField`), `Experience` -> `Project` (`projects_contributed`), `Certification` -> `Skill` (`ManyToManyField`).
   - `ProjectGalleryImage`, `ProjectAPIEndpoint`, and `ProjectCodeSnippet` use `ForeignKey(Project, on_delete=models.CASCADE)` so child records are cleaned up with their parent project.
   - `Skill` enforces a database `CheckConstraint` (`level` between `0` and `100`) and unique `name`.
7. **How CRUD Operations Work**
   - `BaseAdminListView` handles pagination (`paginate_by = 15`), search (`Q` lookups across `search_fields`), status/category filtering, allowlisted sorting, and bulk actions (`bulk_activate`, `bulk_deactivate`, `bulk_delete`).
   - List views handle modal `POST` saves and deletes (`action=save` / `action=delete`) with server-side `full_clean()` validation and Django `messages`.
8. **How File Uploads Are Handled**
   - `UniqueFilePath` generates UUID-based paths (`profile/images/<uuid>.ext`, `projects/images/<uuid>.ext`, `projects/diagrams/<uuid>.ext`, `profile/resumes/<uuid>.pdf`).
   - `validate_image_file` checks extension (`jpg`, `jpeg`, `png`, `webp`), max size (5 MB), max dimensions (`6000x6000`), and Pillow `Image.verify()`.
   - `validate_resume_file` checks extension (`pdf`, `doc`, `docx`), max size (10 MB), and `%PDF-` magic bytes for PDFs.
   - `admin_app/signals.py` deletes replaced/orphaned files on `pre_save` and `post_delete`, guarding shared resume files referenced by `ResumeVersion` or `Profile`.
9. **How Project Slugs Work**
   - `Project.save()` auto-generates a unique slug from `slugify(self.title)` via `_generate_unique_slug()` (appending `-1`, `-2`, etc. on collision) when `slug` is blank, and preserves existing slugs when `title` is edited so public URLs (`/projects/<slug>/`) remain stable.
10. **How SEO Metadata Is Generated**
    - `templates/base.html` defines blocks for `title`, `meta_description`, `canonical_url`, `og_title`, `og_description`, `og_image`, `twitter_title`, `twitter_description`, and `structured_data`.
    - `HomeView` emits `Person` JSON-LD; `ProjectDetailView` emits `SoftwareSourceCode` JSON-LD and uses `meta_title`/`meta_description` with fallbacks to `title`/`short_description`.
    - `SitemapView` (`/sitemap.xml`) and `RobotsTxtView` (`/robots.txt`) generate XML and crawl rules dynamically.
11. **How Query Optimization Works**
    - `ProjectQuerySet.with_relations()` and `ExperienceQuerySet.with_relations()` eliminate N+1 queries (verified by `assertNumQueries(3)` on `user_app:projects`).
    - `get_active_profile()` caches the active `Profile` (including `None` via `_CACHE_SENTINEL`) in `LocMemCache` and invalidates it via `post_save`/`post_delete` signals.
12. **How Security Is Implemented**
    - `CSRF_COOKIE_HTTPONLY = True`, `SESSION_COOKIE_HTTPONLY = True`, `X_FRAME_OPTIONS = 'DENY'`, `SECURE_CONTENT_TYPE_NOSNIFF = True`, `StaffRequiredMixin` on all admin endpoints, `ReadOnlyMixin` on all public endpoints, and `DJANGO_SECRET_KEY` / `DJANGO_DEBUG` / `DJANGO_ALLOWED_HOSTS` environment variable support.
13. **How Automated Tests Are Structured**
    - `user_app/tests.py` tests public read-only enforcement (`405`), ordering, active-only filtering, slug routing, draft `404`s, and resume download/view.
    - `admin_app/tests.py` tests model validations, staff-only auth (`302`/`403`), modal & form CRUD, file validation/cleanup, SEO/sitemap/robots, Workflow A & B end-to-end, Phase 5 query bounds/resume-version safety, and Phase 6 case studies/API docs/snippets/knowledge.

---

## Part 2: Technical Interview Question Bank

### Python
- **How is OOP used in this project?** Inheritance (`ReadOnlyMixin`, `StaffRequiredMixin`, `BaseAdminListView` -> `SkillListView`), `@property` descriptors on models (`Project.summary`, `Profile.initials`), and callable class validators (`@deconstructible` `FileSizeValidator` and `UniqueFilePath`).
- **Why is `@deconstructible` used on `UniqueFilePath` and `FileSizeValidator`?** Django migrations serialize field `upload_to` and `validators` arguments into migration files; `@deconstructible` lets Django reconstruct the class instance cleanly during `makemigrations`.
- **How are exceptions handled in views?** Validation errors (`ValidationError`) from `full_clean()` or file validators are caught in admin views, surfaced via `messages.error(...)`, and logged cleanly without exposing stack traces.

### Django
- **Explain MVT in this project.** Models (`admin_app/models.py`) define schema & validation; Views (`admin_app/views.py`, `user_app/views.py`) orchestrate querysets/services; Templates (`templates/`) render HTML via inheritance (`base.html`, `base_admin.html`).
- **How do Django Signals help here?** `pre_save` and `post_delete` receivers in `admin_app/signals.py` remove stale media files from storage and invalidate `pf:active_profile` cache automatically whenever models change.
- **Why use a Context Processor (`portfolio_context`)?** `profile` is needed in the navbar, footer, and `<head>` meta tags on every public page (including `404`), so `user_app.context_processors.portfolio_context` injects it globally from cache.

### Database
- **How do you prevent N+1 queries?** Using `prefetch_related('technologies', 'gallery_images', 'api_endpoints', 'code_snippets')` in `ProjectQuerySet.with_relations()` and `ExperienceQuerySet.with_relations()`, verified with `self.assertNumQueries(3)`.
- **What database constraints and indexes are defined?** `Unique` on `Skill.name`, `Project.slug`, `TechnicalKnowledge.title`/`slug`; `CheckConstraint` `skill_level_range_0_100`; composite indexes on `Project(is_active, is_featured, display_order)` and `Project(category, is_active)`.

### Project-Specific
- **Why two apps (`admin_app` and `user_app`)?** Clean separation between privileged content management (`/admin-panel/`) and strictly read-only public presentation (`/`).
- **How does resume download work safely?** `ResumeFileView` locates the active `Profile.resume_file` (or active `ResumeVersion.file`), verifies existence in storage, and streams it via `FileResponse(..., as_attachment=True)` with `Http404` fallback if missing.
- **How are drafts protected?** `Project.objects.published()` filters `is_active=True` for public visitors; `ProjectDetailView` only includes drafts when `request.user.is_authenticated and request.user.is_staff and request.GET.get('preview') == '1'`.
