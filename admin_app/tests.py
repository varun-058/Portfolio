import datetime
import io
import os
import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from .models import (
    Achievement,
    Certification,
    Education,
    Experience,
    Profile,
    Project,
    Skill,
)
from .validators import MAX_IMAGE_SIZE_BYTES

User = get_user_model()


def make_test_image(name='test.png', fmt='PNG'):
    buffer = io.BytesIO()
    img = Image.new('RGB', (10, 10), color='blue')
    img.save(buffer, format=fmt)
    buffer.seek(0)
    return SimpleUploadedFile(name, buffer.read(), content_type=f'image/{fmt.lower()}')


class ModelValidationTests(TestCase):
    """Tests for model constraints, clean() validation, and slug generation."""

    def test_profile_social_links_validation(self):
        profile = Profile(
            name='Jane Doe',
            professional_title='Backend Engineer',
            short_introduction='Building reliable systems.',
            about_description='Detailed bio.',
            email='jane@example.com',
            location='Remote',
            other_social_links={'x': 'not-a-valid-url'},
        )
        with self.assertRaises(ValidationError):
            profile.full_clean()

        profile.other_social_links = {'x': 'https://example.com/jane'}
        profile.full_clean()

    def test_experience_date_and_currently_working_validation(self):
        exp_both = Experience(
            job_title='Engineer',
            company='Acme',
            start_date=datetime.date(2023, 1, 1),
            end_date=datetime.date(2024, 1, 1),
            currently_working=True,
            responsibilities='Built APIs.',
        )
        with self.assertRaises(ValidationError):
            exp_both.full_clean()

        exp_missing_end = Experience(
            job_title='Engineer',
            company='Acme',
            start_date=datetime.date(2023, 1, 1),
            currently_working=False,
            responsibilities='Built APIs.',
        )
        with self.assertRaises(ValidationError):
            exp_missing_end.full_clean()

        exp_inverted = Experience(
            job_title='Engineer',
            company='Acme',
            start_date=datetime.date(2024, 1, 1),
            end_date=datetime.date(2023, 1, 1),
            currently_working=False,
            responsibilities='Built APIs.',
        )
        with self.assertRaises(ValidationError):
            exp_inverted.full_clean()

    def test_education_year_validation(self):
        edu = Education(
            degree='B.Tech',
            institution='State University',
            start_year=2022,
            end_year=2020,
        )
        with self.assertRaises(ValidationError):
            edu.full_clean()

    def test_project_unique_slug_autogeneration(self):
        p1 = Project.objects.create(
            title='Portfolio Backend',
            short_description='Short',
            detailed_description='Detailed',
        )
        p2 = Project.objects.create(
            title='Portfolio Backend',
            short_description='Short 2',
            detailed_description='Detailed 2',
        )
        self.assertEqual(p1.slug, 'portfolio-backend')
        self.assertEqual(p2.slug, 'portfolio-backend-1')


class AdminAuthAndPermissionTests(TestCase):
    """Tests for admin authentication and staff-only authorization."""

    def setUp(self):
        self.staff_user = User.objects.create_user(
            username='adminuser',
            password='StrongPassword123!',
            is_staff=True,
        )
        self.regular_user = User.objects.create_user(
            username='regularuser',
            password='StrongPassword123!',
            is_staff=False,
        )

    def test_anonymous_redirected_to_login(self):
        response = self.client.get(reverse('admin_app:dashboard'))
        self.assertRedirects(
            response,
            f"{reverse('admin_app:login')}?next={reverse('admin_app:dashboard')}",
        )

    def test_non_staff_user_forbidden_on_admin_views(self):
        self.client.force_login(self.regular_user)
        for url_name in [
            'admin_app:dashboard',
            'admin_app:profiles',
            'admin_app:skills',
            'admin_app:projects',
            'admin_app:experience',
            'admin_app:education',
            'admin_app:certifications',
            'admin_app:achievements',
        ]:
            response = self.client.get(reverse(url_name))
            self.assertEqual(response.status_code, 403, f'{url_name} should return 403')

    def test_non_staff_cannot_login_via_admin_login(self):
        response = self.client.post(
            reverse('admin_app:login'),
            {'username': 'regularuser', 'password': 'StrongPassword123!'},
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.wsgi_request.user.is_authenticated)

    def test_staff_login_and_logout(self):
        response = self.client.post(
            reverse('admin_app:login'),
            {'username': 'adminuser', 'password': 'StrongPassword123!'},
        )
        self.assertRedirects(response, reverse('admin_app:dashboard'))

        logout_response = self.client.post(reverse('admin_app:logout'))
        self.assertRedirects(logout_response, reverse('admin_app:login'))


class AdminCRUDAndDashboardTests(TestCase):
    """Tests for CRUD operations, search/filtering, and dashboard stats."""

    def setUp(self):
        self.staff_user = User.objects.create_user(
            username='staff',
            password='StrongPassword123!',
            is_staff=True,
        )
        self.client.force_login(self.staff_user)

    def test_skill_crud_and_search(self):
        create_resp = self.client.post(
            reverse('admin_app:skill_create'),
            {
                'name': 'Django',
                'category': 'backend',
                'proficiency_level': 'expert',
                'display_order': 1,
                'is_featured': True,
                'is_active': True,
            },
        )
        self.assertRedirects(create_resp, reverse('admin_app:skills'))
        skill = Skill.objects.get(name='Django')

        search_resp = self.client.get(reverse('admin_app:skills'), {'q': 'Djan'})
        self.assertContains(search_resp, 'Django')

        update_resp = self.client.post(
            reverse('admin_app:skill_update', args=[skill.pk]),
            {
                'name': 'Django REST',
                'category': 'backend',
                'proficiency_level': 'expert',
                'display_order': 1,
                'is_featured': True,
                'is_active': True,
            },
        )
        self.assertRedirects(update_resp, reverse('admin_app:skills'))
        skill.refresh_from_db()
        self.assertEqual(skill.name, 'Django REST')

        delete_confirm = self.client.get(
            reverse('admin_app:skill_delete', args=[skill.pk])
        )
        self.assertEqual(delete_confirm.status_code, 200)

        delete_resp = self.client.post(
            reverse('admin_app:skill_delete', args=[skill.pk])
        )
        self.assertRedirects(delete_resp, reverse('admin_app:skills'))
        self.assertFalse(Skill.objects.filter(pk=skill.pk).exists())

    def test_all_other_modules_crud_create_and_dashboard_stats(self):
        skill = Skill.objects.create(name='Python', category='backend')
        self.client.post(
            reverse('admin_app:profile_create'),
            {
                'name': 'Alex Dev',
                'professional_title': 'Senior Developer',
                'short_introduction': 'Intro',
                'about_description': 'About',
                'email': 'alex@example.com',
                'location': 'NYC',
                'other_social_links': '{}',
                'is_active': True,
            },
        )
        self.client.post(
            reverse('admin_app:project_create'),
            {
                'title': 'API Gateway',
                'short_description': 'Fast gateway',
                'detailed_description': 'Full details',
                'technologies': [skill.pk],
                'category': 'api',
                'is_featured': True,
                'is_active': True,
                'display_order': 1,
            },
        )
        self.client.post(
            reverse('admin_app:experience_create'),
            {
                'job_title': 'Lead Dev',
                'company': 'TechCorp',
                'employment_type': 'full_time',
                'start_date': '2022-01-01',
                'currently_working': True,
                'responsibilities': 'Architected services.',
                'technologies': [skill.pk],
                'display_order': 1,
                'is_active': True,
            },
        )
        self.client.post(
            reverse('admin_app:education_create'),
            {
                'degree': 'M.S. CS',
                'institution': 'MIT',
                'start_year': 2018,
                'end_year': 2020,
                'display_order': 1,
                'is_active': True,
            },
        )
        self.client.post(
            reverse('admin_app:certification_create'),
            {
                'name': 'AWS SAA',
                'issuing_organization': 'AWS',
                'issue_date': '2023-05-01',
                'display_order': 1,
                'is_active': True,
            },
        )
        self.client.post(
            reverse('admin_app:achievement_create'),
            {
                'title': 'Hackathon Winner',
                'description': 'First place.',
                'date': '2024-02-01',
                'display_order': 1,
                'is_active': True,
            },
        )

        dash_resp = self.client.get(reverse('admin_app:dashboard'))
        self.assertEqual(dash_resp.status_code, 200)
        self.assertEqual(dash_resp.context['total_projects'], 1)
        self.assertEqual(dash_resp.context['total_skills'], 1)
        self.assertEqual(dash_resp.context['total_experience'], 1)
        self.assertEqual(dash_resp.context['total_education'], 1)
        self.assertEqual(dash_resp.context['total_certifications'], 1)
        self.assertEqual(dash_resp.context['total_achievements'], 1)
        self.assertTrue(dash_resp.context['has_profile'])
        self.assertTrue(len(dash_resp.context['latest_updates']) > 0)


class FileUploadAndLifecycleTests(TestCase):
    """Tests for file validation, unique naming, replacement, and deletion cleanup."""

    def setUp(self):
        self.media_dir = tempfile.mkdtemp()
        self.override = override_settings(MEDIA_ROOT=self.media_dir)
        self.override.enable()
        self.staff_user = User.objects.create_user(
            username='staff',
            password='StrongPassword123!',
            is_staff=True,
        )
        self.client.force_login(self.staff_user)

    def tearDown(self):
        self.override.disable()
        shutil.rmtree(self.media_dir, ignore_errors=True)

    def test_invalid_image_extension_rejected(self):
        bad_file = SimpleUploadedFile('script.txt', b'not an image', content_type='text/plain')
        resp = self.client.post(
            reverse('admin_app:project_create'),
            {
                'title': 'Bad Image Project',
                'short_description': 'Short',
                'detailed_description': 'Detail',
                'project_image': bad_file,
                'category': 'web',
                'display_order': 0,
                'is_active': True,
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(Project.objects.filter(title='Bad Image Project').exists())

    def test_oversized_image_rejected(self):
        oversized = SimpleUploadedFile(
            'big.png',
            b'x' * (MAX_IMAGE_SIZE_BYTES + 10),
            content_type='image/png',
        )
        project = Project(
            title='Big Image',
            short_description='Short',
            detailed_description='Detail',
            project_image=oversized,
        )
        with self.assertRaises(ValidationError):
            project.full_clean()

    def test_invalid_resume_extension_rejected(self):
        bad_resume = SimpleUploadedFile('malware.exe', b'MZ', content_type='application/octet-stream')
        resp = self.client.post(
            reverse('admin_app:profile_create'),
            {
                'name': 'Jane',
                'professional_title': 'Dev',
                'short_introduction': 'Intro',
                'about_description': 'About',
                'email': 'jane@example.com',
                'location': 'NY',
                'other_social_links': '{}',
                'resume_file': bad_resume,
                'is_active': True,
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(Profile.objects.exists())

    def test_unique_naming_replacement_and_delete_cleanup(self):
        img1 = make_test_image('my photo.png')
        resp = self.client.post(
            reverse('admin_app:project_create'),
            {
                'title': 'Media Project',
                'short_description': 'Short',
                'detailed_description': 'Detail',
                'project_image': img1,
                'category': 'web',
                'display_order': 0,
                'is_active': True,
            },
        )
        self.assertRedirects(resp, reverse('admin_app:projects'))
        project = Project.objects.get(title='Media Project')
        first_path = project.project_image.path
        self.assertTrue(os.path.exists(first_path))
        self.assertNotIn('my photo', os.path.basename(first_path))

        # Replace image
        img2 = make_test_image('new_photo.png')
        self.client.post(
            reverse('admin_app:project_update', args=[project.pk]),
            {
                'title': 'Media Project',
                'slug': project.slug,
                'short_description': 'Short',
                'detailed_description': 'Detail',
                'project_image': img2,
                'category': 'web',
                'display_order': 0,
                'is_active': True,
            },
        )
        project.refresh_from_db()
        second_path = project.project_image.path
        self.assertFalse(os.path.exists(first_path))
        self.assertTrue(os.path.exists(second_path))

        # Delete record and verify file is removed
        self.client.post(reverse('admin_app:project_delete', args=[project.pk]))
        self.assertFalse(os.path.exists(second_path))


class FrontendIntegrationTests(TestCase):
    """End-to-end integration tests for Claude frontend templates, modals, and permissions."""

    def setUp(self):
        self.media_dir = tempfile.mkdtemp()
        self.override = override_settings(MEDIA_ROOT=self.media_dir)
        self.override.enable()
        self.staff_user = User.objects.create_user(
            username='admin_int',
            password='StrongPassword123!',
            is_staff=True,
        )
        self.regular_user = User.objects.create_user(
            username='user_int',
            password='StrongPassword123!',
            is_staff=False,
        )

    def tearDown(self):
        self.override.disable()
        shutil.rmtree(self.media_dir, ignore_errors=True)

    def test_static_assets_exist(self):
        from django.conf import settings

        static_root = settings.STATICFILES_DIRS[0]
        for rel_path in [
            'css/theme.css',
            'css/public.css',
            'css/admin.css',
            'js/theme.js',
            'js/main.js',
            'js/admin.js',
            'images/favicon.svg',
            'images/logo.svg',
            'images/profile-placeholder.svg',
            'images/project-placeholder.svg',
        ]:
            self.assertTrue(os.path.exists(os.path.join(static_root, rel_path)), f'Missing {rel_path}')

    def test_frontend_admin_routes_require_staff(self):
        admin_urls = [
            'admin_app:dashboard',
            'admin_app:profile_list',
            'admin_app:skills_list',
            'admin_app:project_list',
            'admin_app:project_create',
            'admin_app:experience_list',
            'admin_app:education_list',
            'admin_app:certification_list',
            'admin_app:achievement_list',
            'admin_app:resume',
            'admin_app:contact_info',
        ]
        # Anonymous -> 302 login
        for name in admin_urls:
            resp = self.client.get(reverse(name))
            self.assertEqual(resp.status_code, 302, f'{name} should redirect anonymous')

        # Non-staff -> 403
        self.client.force_login(self.regular_user)
        for name in admin_urls:
            resp = self.client.get(reverse(name))
            self.assertEqual(resp.status_code, 403, f'{name} should forbid non-staff')

        # Staff -> 200
        self.client.force_login(self.staff_user)
        for name in admin_urls:
            resp = self.client.get(reverse(name))
            self.assertEqual(resp.status_code, 200, f'{name} should render 200 for staff')

    def test_modal_crud_and_public_visibility(self):
        self.client.force_login(self.staff_user)

        # Profile modal save
        self.client.post(
            reverse('admin_app:profile_list'),
            {
                'action': 'save',
                'full_name': 'Ada Lovelace',
                'headline': 'Analytical Engineer',
                'location': 'London',
                'availability': 'Open to roles',
                'roles': 'Python Developer,Systems Architect',
                'short_intro': 'Building engines.',
                'about_intro': 'Detailed bio.',
                'career_objective': 'Ship reliable software.',
            },
        )
        self.assertTrue(Profile.objects.filter(name='Ada Lovelace').exists())

        # Contact info update
        self.client.post(
            reverse('admin_app:contact_info'),
            {
                'action': 'save',
                'email': 'ada@example.com',
                'phone': '+44 1234',
                'location': 'London, UK',
                'availability': 'Available now',
                'linkedin_url': 'https://linkedin.com/in/ada',
                'github_url': 'https://github.com/ada',
            },
        )

        # Skill category & skill save
        self.client.post(
            reverse('admin_app:skills_list'),
            {'action': 'save_category', 'name': 'Cloud Native', 'icon': 'cloud'},
        )
        self.client.post(
            reverse('admin_app:skills_list'),
            {
                'action': 'save_skill',
                'name': 'Kubernetes',
                'category': 'cloud-native',
                'level': '85',
                'order': '1',
                'icon': 'server',
                'is_visible': 'true',
            },
        )
        self.assertTrue(Skill.objects.filter(name='Kubernetes', level=85).exists())

        # Project create via frontend project_form.html fields
        self.client.post(
            reverse('admin_app:project_create'),
            {
                'title': 'Analytical Engine UI',
                'slug': 'analytical-engine-ui',
                'category': 'web',
                'role': 'Lead Developer',
                'year': '2026',
                'summary': 'Modern UI for analytical engine.',
                'description': 'Full case study.',
                'features': 'Fast compute\nClean UI',
                'challenges': 'Memory limits',
                'learnings': 'Optimization',
                'tech': 'Kubernetes,Django',
                'github_url': 'https://github.com/ada/engine',
                'live_url': 'https://engine.example.com',
                'is_published': 'true',
                'is_featured': 'true',
                'order': '1',
                'cover': make_test_image('cover.png'),
            },
        )
        proj = Project.objects.get(slug='analytical-engine-ui')
        self.assertEqual(proj.features, ['Fast compute', 'Clean UI'])
        self.assertIn('Kubernetes', proj.tech)

        # Resume upload & public download
        pdf = SimpleUploadedFile('ada_cv.pdf', b'%PDF-1.4 sample', content_type='application/pdf')
        self.client.post(
            reverse('admin_app:resume'),
            {'action': 'upload', 'file': pdf, 'label': 'v1', 'make_active': 'true'},
        )
        dl_resp = self.client.get(reverse('user_app:resume_download'))
        self.assertEqual(dl_resp.status_code, 200)
        dl_resp.close()

        # Verify public pages reflect database changes
        self.client.logout()
        home_resp = self.client.get(reverse('user_app:home'))
        self.assertContains(home_resp, 'Ada Lovelace')
        self.assertContains(home_resp, 'Analytical Engine UI')

        skills_resp = self.client.get(reverse('user_app:skills'))
        self.assertContains(skills_resp, 'Kubernetes')

        proj_detail = self.client.get(reverse('user_app:project_detail', args=[proj.slug]))
        self.assertContains(proj_detail, 'Fast compute')

        contact_resp = self.client.get(reverse('user_app:contact'))
        self.assertContains(contact_resp, 'ada@example.com')

        # 404 page
        not_found = self.client.get('/non-existent-page-xyz/')
        self.assertEqual(not_found.status_code, 404)

    def test_seo_sitemap_robots_and_project_case_study_fields(self):
        self.client.force_login(self.staff_user)
        self.client.post(
            reverse('admin_app:project_create'),
            {
                'title': 'NavPredict AI',
                'slug': 'navpredict-ai',
                'category': 'ml',
                'summary': 'Route prediction system.',
                'description': 'Detailed overview.',
                'problem_statement': 'Traffic delays are unpredictable.',
                'proposed_solution': 'Spatiotemporal graph model.',
                'implementation_details': 'Built with PyTorch and Django.',
                'is_published': 'true',
                'order': '1',
            },
        )
        self.client.post(
            reverse('admin_app:project_create'),
            {
                'title': 'Prompt Guard',
                'slug': 'prompt-guard',
                'category': 'ml',
                'summary': 'LLM safety filter.',
                'description': 'Safety pipeline.',
                'is_published': 'true',
                'order': '2',
            },
        )

        # Invalid PDF header rejected
        bad_pdf = SimpleUploadedFile('fake.pdf', b'NOTAPDF', content_type='application/pdf')
        self.client.post(
            reverse('admin_app:resume'),
            {'action': 'upload', 'file': bad_pdf, 'label': 'bad', 'make_active': 'true'},
        )
        from .models import ResumeVersion

        self.assertFalse(ResumeVersion.objects.filter(label='bad').exists())

        self.client.logout()

        # Project detail includes case study fields, related projects, canonical & JSON-LD
        detail_resp = self.client.get(reverse('user_app:project_detail', args=['navpredict-ai']))
        self.assertEqual(detail_resp.status_code, 200)
        self.assertContains(detail_resp, 'Traffic delays are unpredictable.')
        self.assertContains(detail_resp, 'Spatiotemporal graph model.')
        self.assertContains(detail_resp, 'Built with PyTorch and Django.')
        self.assertContains(detail_resp, 'Prompt Guard')
        self.assertContains(detail_resp, '<link rel="canonical"')
        self.assertContains(detail_resp, 'application/ld+json')

        # Sitemap & robots.txt
        sitemap_resp = self.client.get(reverse('user_app:sitemap'))
        self.assertEqual(sitemap_resp.status_code, 200)
        self.assertEqual(sitemap_resp['Content-Type'], 'application/xml')
        self.assertContains(sitemap_resp, '/projects/navpredict-ai/')

        robots_resp = self.client.get(reverse('user_app:robots'))
        self.assertEqual(robots_resp.status_code, 200)
        self.assertContains(robots_resp, 'Disallow: /admin-panel/')
        self.assertContains(robots_resp, 'sitemap.xml')


class Phase2BackendAuditTests(TestCase):
    """Tests for Phase 2 services, caching, draft preview, bulk actions, and error handlers."""

    def setUp(self):
        self.staff_user = User.objects.create_user(
            username='staff_p2',
            password='StrongPassword123!',
            is_staff=True,
        )
        self.regular_user = User.objects.create_user(
            username='user_p2',
            password='StrongPassword123!',
            is_staff=False,
        )

    def test_draft_project_preview_staff_only_and_published_at(self):
        draft = Project.objects.create(
            title='Draft Engine',
            short_description='Draft summary',
            detailed_description='Draft details',
            is_active=False,
        )
        self.assertIsNone(draft.published_at)

        # Anonymous cannot view draft even with ?preview=1
        anon_resp = self.client.get(
            reverse('user_app:project_detail', args=[draft.slug]), {'preview': '1'}
        )
        self.assertEqual(anon_resp.status_code, 404)

        # Non-staff cannot view draft even with ?preview=1
        self.client.force_login(self.regular_user)
        reg_resp = self.client.get(
            reverse('user_app:project_detail', args=[draft.slug]), {'preview': '1'}
        )
        self.assertEqual(reg_resp.status_code, 404)

        # Staff can preview draft with ?preview=1
        self.client.force_login(self.staff_user)
        staff_resp = self.client.get(
            reverse('user_app:project_detail', args=[draft.slug]), {'preview': '1'}
        )
        self.assertEqual(staff_resp.status_code, 200)
        self.assertContains(staff_resp, 'Draft Engine')

        # Publishing sets published_at and keeps slug stable on title rename
        original_slug = draft.slug
        draft.is_active = True
        draft.title = 'Published Engine'
        draft.save()
        draft.refresh_from_db()
        self.assertIsNotNone(draft.published_at)
        self.assertEqual(draft.slug, original_slug)

    def test_duplicate_skill_prevented_and_bulk_actions(self):
        self.client.force_login(self.staff_user)
        s1 = Skill.objects.create(name='FastAPI', category='backend', is_active=True)
        s2 = Skill.objects.create(name='Redis', category='database', is_active=True)

        # Case-insensitive duplicate blocked cleanly
        self.client.post(
            reverse('admin_app:skills_list'),
            {'action': 'save_skill', 'name': 'fastapi', 'category': 'backend', 'level': '80'},
        )
        self.assertEqual(Skill.objects.filter(name__iexact='fastapi').count(), 1)

        # Bulk deactivate
        self.client.post(
            reverse('admin_app:skills_list'),
            {'action': 'bulk_deactivate', 'selected_ids': [s1.pk, s2.pk]},
        )
        self.assertEqual(Skill.objects.filter(is_active=True).count(), 0)

        # Bulk activate
        self.client.post(
            reverse('admin_app:skills_list'),
            {'action': 'bulk_activate', 'selected_ids': [s1.pk]},
        )
        self.assertTrue(Skill.objects.get(pk=s1.pk).is_active)

        # Bulk delete
        self.client.post(
            reverse('admin_app:skills_list'),
            {'action': 'bulk_delete', 'selected_ids': [s2.pk]},
        )
        self.assertFalse(Skill.objects.filter(pk=s2.pk).exists())

    def test_profile_cache_invalidated_on_update(self):
        profile = Profile.objects.create(
            name='Initial Name',
            professional_title='Engineer',
            short_introduction='Intro',
            about_description='Bio',
            email='init@example.com',
            location='Remote',
            is_active=True,
        )
        resp1 = self.client.get(reverse('user_app:home'))
        self.assertContains(resp1, 'Initial Name')

        profile.name = 'Updated Name'
        profile.save()
        resp2 = self.client.get(reverse('user_app:home'))
        self.assertContains(resp2, 'Updated Name')

    def test_custom_error_handlers(self):
        from django.test import RequestFactory
        from user_app.views import custom_400_view, custom_403_view, custom_500_view

        rf = RequestFactory()
        req = rf.get('/')
        self.assertEqual(custom_400_view(req).status_code, 400)
        self.assertEqual(custom_403_view(req).status_code, 403)
        self.assertEqual(custom_500_view(req).status_code, 500)


class WorkflowAAndBEndToEndTests(TestCase):
    """Execute complete Workflow A (Admin) and Workflow B (Public Visitor)."""

    def setUp(self):
        self.media_dir = tempfile.mkdtemp()
        self.override = override_settings(MEDIA_ROOT=self.media_dir)
        self.override.enable()
        self.staff_user = User.objects.create_user(
            username='e2e_admin',
            password='StrongPassword123!',
            is_staff=True,
        )
        Profile.objects.create(
            name='Grace Hopper',
            professional_title='Compiler Architect',
            short_introduction='Building reliable compilers.',
            about_description='Pioneer in computer science.',
            email='grace@example.com',
            location='New York, USA',
            github_url='https://github.com/grace',
            linkedin_url='https://linkedin.com/in/grace',
            resume_file=SimpleUploadedFile('cv.pdf', b'%PDF-1.4 cv', content_type='application/pdf'),
            is_active=True,
        )
        Skill.objects.create(name='Python', category='backend', level=95, is_featured=True, is_active=True)
        Experience.objects.create(
            job_title='Lead Architect',
            company='Navy Labs',
            start_date=datetime.date(2020, 1, 1),
            currently_working=True,
            responsibilities='Designed COBOL compiler.',
            is_active=True,
        )
        Education.objects.create(
            degree='Ph.D. Mathematics',
            institution='Yale University',
            start_year=1930,
            end_year=1934,
            is_active=True,
        )
        Certification.objects.create(
            name='Systems Security',
            issuing_organization='IEEE',
            issue_date=datetime.date(2023, 6, 1),
            is_active=True,
        )
        Achievement.objects.create(
            title='National Medal',
            description='Awarded for computing.',
            date=datetime.date(2024, 1, 1),
            is_active=True,
        )

    def tearDown(self):
        self.override.disable()
        shutil.rmtree(self.media_dir, ignore_errors=True)

    def test_workflow_a_admin_full_project_lifecycle(self):
        # 1-3. Open login, authenticate, open dashboard
        self.assertEqual(self.client.get(reverse('admin_app:login')).status_code, 200)
        login_resp = self.client.post(
            reverse('admin_app:login'),
            {'username': 'e2e_admin', 'password': 'StrongPassword123!'},
        )
        self.assertRedirects(login_resp, reverse('admin_app:dashboard'))

        # 4-7. Add project, upload image, add technologies, publish
        self.client.post(
            reverse('admin_app:project_create'),
            {
                'title': 'Compiler Studio',
                'slug': 'compiler-studio',
                'category': 'cli',
                'summary': 'Interactive compiler visualizer.',
                'description': 'Full case study.',
                'tech': 'Python,Django',
                'is_published': 'true',
                'is_featured': 'true',
                'order': '1',
                'cover': make_test_image('studio.png'),
            },
        )
        proj = Project.objects.get(slug='compiler-studio')

        # 8-10. Open public site, verify project appears, open detail page
        self.client.logout()
        self.assertContains(self.client.get(reverse('user_app:projects')), 'Compiler Studio')
        self.assertContains(
            self.client.get(reverse('user_app:project_detail', args=[proj.slug])),
            'Interactive compiler visualizer.',
        )

        # 11-12. Edit project and verify updated info publicly
        self.client.force_login(self.staff_user)
        self.client.post(
            reverse('admin_app:project_edit', args=[proj.pk]),
            {
                'title': 'Compiler Studio Pro',
                'slug': 'compiler-studio',
                'category': 'cli',
                'summary': 'Upgraded compiler visualizer.',
                'description': 'Updated case study.',
                'tech': 'Python',
                'is_published': 'true',
                'order': '1',
            },
        )
        self.client.logout()
        self.assertContains(
            self.client.get(reverse('user_app:project_detail', args=[proj.slug])),
            'Compiler Studio Pro',
        )

        # 13-14. Delete project and verify no longer public
        self.client.force_login(self.staff_user)
        self.client.post(
            reverse('admin_app:project_list'),
            {'action': 'delete', 'delete_id': proj.pk},
        )
        self.client.logout()
        self.assertEqual(
            self.client.get(reverse('user_app:project_detail', args=[proj.slug])).status_code,
            404,
        )

    def test_workflow_b_public_visitor_journey_and_read_only_enforcement(self):
        for name in [
            'user_app:home',
            'user_app:about',
            'user_app:skills',
            'user_app:projects',
            'user_app:experience',
            'user_app:education',
            'user_app:certifications',
            'user_app:contact',
        ]:
            resp = self.client.get(reverse(name))
            self.assertEqual(resp.status_code, 200)
            self.assertContains(resp, 'Grace Hopper')
            self.assertEqual(self.client.post(reverse(name), {}).status_code, 405)

        dl = self.client.get(reverse('user_app:resume_download'))
        self.assertEqual(dl.status_code, 200)
        dl.close()


class Phase5SecurityAndPerformanceTests(TestCase):
    """Phase 5 QA: file reference safety, modal CRUD, permissions, and query bounds."""

    def setUp(self):
        self.media_dir = tempfile.mkdtemp()
        self.override = override_settings(MEDIA_ROOT=self.media_dir)
        self.override.enable()
        self.staff_user = User.objects.create_user(
            username='staff_p5',
            password='StrongPassword123!',
            is_staff=True,
        )
        self.regular_user = User.objects.create_user(
            username='user_p5',
            password='StrongPassword123!',
            is_staff=False,
        )

    def tearDown(self):
        self.override.disable()
        shutil.rmtree(self.media_dir, ignore_errors=True)

    def test_resume_version_switch_preserves_archived_file(self):
        from .models import ResumeVersion

        self.client.force_login(self.staff_user)
        Profile.objects.create(
            name='Alan Turing',
            professional_title='Mathematician',
            short_introduction='Intro',
            about_description='Bio',
            email='alan@example.com',
            location='UK',
            is_active=True,
        )
        pdf1 = SimpleUploadedFile('v1.pdf', b'%PDF-1.4 v1', content_type='application/pdf')
        pdf2 = SimpleUploadedFile('v2.pdf', b'%PDF-1.4 v2', content_type='application/pdf')

        self.client.post(
            reverse('admin_app:resume'),
            {'action': 'upload', 'file': pdf1, 'label': 'v1', 'make_active': 'true'},
        )
        v1 = ResumeVersion.objects.get(label='v1')
        v1_path = v1.file.path

        self.client.post(
            reverse('admin_app:resume'),
            {'action': 'upload', 'file': pdf2, 'label': 'v2', 'make_active': 'true'},
        )
        # v1 file must still exist in storage so it can be restored
        self.assertTrue(os.path.exists(v1_path))

        # Activate v1 again
        self.client.post(
            reverse('admin_app:resume'),
            {'action': 'activate', 'version_id': v1.pk},
        )
        v1.refresh_from_db()
        self.assertTrue(v1.is_active)

    def test_modal_crud_experience_education_certification_achievement(self):
        self.client.force_login(self.staff_user)

        # Experience create & delete
        self.client.post(
            reverse('admin_app:experience_list'),
            {
                'action': 'save',
                'role': 'Backend Engineer',
                'company': 'Acme',
                'start_date': '2023-01-01',
                'is_current': 'true',
                'responsibilities': 'Built APIs\nWrote tests',
                'technologies': 'Python,Django',
            },
        )
        exp = Experience.objects.get(job_title='Backend Engineer')
        self.assertEqual(exp.responsibilities_list, ['Built APIs', 'Wrote tests'])
        self.client.post(reverse('admin_app:experience_list'), {'action': 'delete', 'delete_id': exp.pk})
        self.assertFalse(Experience.objects.filter(pk=exp.pk).exists())

        # Education create & delete
        self.client.post(
            reverse('admin_app:education_list'),
            {
                'action': 'save',
                'degree': 'B.S.',
                'field': 'Computer Science',
                'institution': 'State Univ',
                'start_year': '2018',
                'end_year': '2022',
                'coursework': 'Algorithms,Databases',
            },
        )
        edu = Education.objects.get(degree='B.S.')
        self.assertEqual(edu.coursework, ['Algorithms', 'Databases'])
        self.client.post(reverse('admin_app:education_list'), {'action': 'delete', 'delete_id': edu.pk})
        self.assertFalse(Education.objects.filter(pk=edu.pk).exists())

        # Certification & Achievement create
        self.client.post(
            reverse('admin_app:certification_list'),
            {
                'action': 'save',
                'title': 'AWS Dev',
                'issuer': 'Amazon',
                'issue_date': '2024-05-01',
            },
        )
        self.assertTrue(Certification.objects.filter(name='AWS Dev').exists())

        self.client.post(
            reverse('admin_app:achievement_list'),
            {
                'action': 'save',
                'title': 'Best Paper',
                'date': '2025-01-15',
                'icon': 'award',
                'description': 'Published research.',
            },
        )
        self.assertTrue(Achievement.objects.filter(title='Best Paper').exists())

    def test_public_and_non_staff_cannot_post_to_admin_endpoints(self):
        endpoints = [
            'admin_app:profile_list',
            'admin_app:skills_list',
            'admin_app:project_list',
            'admin_app:experience_list',
            'admin_app:education_list',
            'admin_app:certification_list',
            'admin_app:achievement_list',
            'admin_app:resume',
            'admin_app:contact_info',
        ]
        for name in endpoints:
            resp = self.client.post(reverse(name), {'action': 'delete', 'delete_id': 1})
            self.assertEqual(resp.status_code, 302)

        self.client.force_login(self.regular_user)
        for name in endpoints:
            resp = self.client.post(reverse(name), {'action': 'delete', 'delete_id': 1})
            self.assertEqual(resp.status_code, 403)

    def test_projects_page_avoids_n_plus_one_queries(self):
        s1 = Skill.objects.create(name='Python', category='backend', is_active=True)
        s2 = Skill.objects.create(name='Django', category='backend', is_active=True)
        for i in range(5):
            p = Project.objects.create(
                title=f'Project {i}',
                short_description='Summary',
                detailed_description='Details',
                is_active=True,
                is_featured=(i == 0),
            )
            p.technologies.add(s1, s2)

        from django.core.cache import cache

        cache.clear()
        with self.assertNumQueries(4):
            resp = self.client.get(reverse('user_app:projects'))
            self.assertEqual(resp.status_code, 200)


class Phase6ProfessionalShowcaseTests(TestCase):
    """Phase 6 tests: case studies, architecture diagrams, API docs, code snippets, knowledge."""

    def setUp(self):
        self.media_dir = tempfile.mkdtemp()
        self.override = override_settings(MEDIA_ROOT=self.media_dir)
        self.override.enable()
        self.staff_user = User.objects.create_user(
            username='staff_p6',
            password='StrongPassword123!',
            is_staff=True,
        )
        self.regular_user = User.objects.create_user(
            username='user_p6',
            password='StrongPassword123!',
            is_staff=False,
        )

    def tearDown(self):
        self.override.disable()
        shutil.rmtree(self.media_dir, ignore_errors=True)

    def test_case_study_diagram_api_docs_and_snippets_end_to_end(self):
        from .models import ProjectAPIEndpoint, ProjectCodeSnippet

        self.client.force_login(self.staff_user)
        self.client.post(
            reverse('admin_app:project_create'),
            {
                'title': 'OrderFlow Engine',
                'slug': 'orderflow-engine',
                'category': 'api',
                'summary': 'Transactional order API.',
                'description': 'Core backend system.',
                'objectives': 'Zero-downtime order processing.',
                'architecture_summary': 'Modular Django monolith with service layer.',
                'database_design': 'Normalized PostgreSQL schema with composite indexes.',
                'solutions_implemented': 'Idempotency keys and row-level locking.',
                'results_outcomes': 'Consistent state transitions under load.',
                'api_overview': 'RESTful JSON API.',
                'architecture_diagram': make_test_image('arch.png'),
                'is_published': 'true',
                'order': '1',
            },
        )
        proj = Project.objects.get(slug='orderflow-engine')
        diagram_path = proj.architecture_diagram.path
        self.assertTrue(os.path.exists(diagram_path))

        # Add API endpoint & code snippet
        self.client.post(
            reverse('admin_app:project_edit', args=[proj.pk]),
            {
                'action': 'add_endpoint',
                'method': 'POST',
                'endpoint': '/api/v1/orders/',
                'description': 'Create a new order.',
                'auth_required': 'Bearer JWT',
                'status_codes': '201, 400',
                'example_request': '{"item_id": 1}',
                'example_response': '{"id": 42}',
            },
        )
        self.client.post(
            reverse('admin_app:project_edit', args=[proj.pk]),
            {
                'action': 'add_snippet',
                'snippet_title': 'Atomic Order Creation',
                'snippet_language': 'python',
                'snippet_explanation': 'Wraps order write in transaction.atomic.',
                'snippet_code': 'with transaction.atomic():\n    order.save()',
            },
        )

        self.client.logout()
        detail = self.client.get(reverse('user_app:project_detail', args=[proj.slug]))
        self.assertEqual(detail.status_code, 200)
        self.assertContains(detail, 'Zero-downtime order processing.')
        self.assertContains(detail, 'Modular Django monolith')
        self.assertContains(detail, 'Normalized PostgreSQL schema')
        self.assertContains(detail, 'Idempotency keys')
        self.assertContains(detail, '/api/v1/orders/')
        self.assertContains(detail, 'Atomic Order Creation')
        self.assertContains(detail, 'data-copy=')

        # Delete endpoint, snippet, and project -> diagram file cleaned up
        self.client.force_login(self.staff_user)
        ep = ProjectAPIEndpoint.objects.get(project=proj)
        sn = ProjectCodeSnippet.objects.get(project=proj)
        self.client.post(
            reverse('admin_app:project_edit', args=[proj.pk]),
            {'action': 'delete_endpoint', 'endpoint_id': ep.pk},
        )
        self.client.post(
            reverse('admin_app:project_edit', args=[proj.pk]),
            {'action': 'delete_snippet', 'snippet_id': sn.pk},
        )
        self.assertEqual(ProjectAPIEndpoint.objects.filter(project=proj).count(), 0)
        self.assertEqual(ProjectCodeSnippet.objects.filter(project=proj).count(), 0)

        proj.delete()
        self.assertFalse(os.path.exists(diagram_path))

    def test_technical_knowledge_crud_permissions_and_about_display(self):
        from .models import TechnicalKnowledge

        # Anonymous & non-staff blocked
        self.assertEqual(self.client.get(reverse('admin_app:knowledge_list')).status_code, 302)
        self.client.force_login(self.regular_user)
        self.assertEqual(self.client.get(reverse('admin_app:knowledge_list')).status_code, 403)

        # Staff creates topic
        self.client.force_login(self.staff_user)
        self.client.post(
            reverse('admin_app:knowledge_list'),
            {
                'action': 'save',
                'title': 'Django ORM Optimization',
                'topic': 'orm',
                'summary': 'Preventing N+1 queries with prefetch_related.',
                'content': 'Use select_related for FK and prefetch_related for M2M.',
                'icon': 'database',
                'is_active': 'true',
            },
        )
        topic = TechnicalKnowledge.objects.get(title='Django ORM Optimization')

        self.client.logout()
        about_resp = self.client.get(reverse('user_app:about'))
        self.assertContains(about_resp, 'Django ORM Optimization')
        self.assertContains(about_resp, 'Preventing N+1 queries')

        # Staff deletes topic
        self.client.force_login(self.staff_user)
        self.client.post(
            reverse('admin_app:knowledge_list'),
            {'action': 'delete', 'delete_id': topic.pk},
        )
        self.assertFalse(TechnicalKnowledge.objects.filter(pk=topic.pk).exists())






