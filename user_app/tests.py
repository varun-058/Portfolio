import datetime
import shutil
import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from admin_app.models import (
    Achievement,
    Certification,
    Education,
    Experience,
    Profile,
    Project,
    Skill,
)


class PublicPortfolioReadOnlyTests(TestCase):
    """Tests for public read-only pages, ordering, slug routing, and resume download."""

    def setUp(self):
        self.media_dir = tempfile.mkdtemp()
        self.override = override_settings(MEDIA_ROOT=self.media_dir)
        self.override.enable()

        self.skill_b = Skill.objects.create(
            name='PostgreSQL', category='database', display_order=2, is_featured=True, is_active=True
        )
        self.skill_a = Skill.objects.create(
            name='Django', category='backend', display_order=1, is_featured=True, is_active=True
        )
        self.skill_hidden = Skill.objects.create(
            name='HiddenSkill', category='other', display_order=0, is_active=False
        )

        self.project_featured = Project.objects.create(
            title='Featured App',
            short_description='Featured summary',
            detailed_description='Full featured details',
            category='web',
            is_featured=True,
            is_active=True,
            display_order=1,
        )
        self.project_featured.technologies.add(self.skill_a)

        self.project_inactive = Project.objects.create(
            title='Secret Draft',
            short_description='Draft',
            detailed_description='Draft details',
            is_active=False,
            display_order=0,
        )

        Experience.objects.create(
            job_title='Senior Backend Dev',
            company='CloudCo',
            start_date=datetime.date(2022, 1, 1),
            currently_working=True,
            responsibilities='API design',
            display_order=1,
            is_active=True,
        )
        Education.objects.create(
            degree='B.S. Computer Science',
            institution='Tech Institute',
            start_year=2016,
            end_year=2020,
            display_order=1,
            is_active=True,
        )
        Certification.objects.create(
            name='CKAD',
            issuing_organization='CNCF',
            issue_date=datetime.date(2024, 1, 15),
            display_order=1,
            is_active=True,
        )
        Achievement.objects.create(
            title='Open Source Award',
            description='Top contributor.',
            date=datetime.date(2025, 3, 10),
            display_order=1,
            is_active=True,
        )

    def tearDown(self):
        self.override.disable()
        shutil.rmtree(self.media_dir, ignore_errors=True)

    def test_public_pages_render_without_login_and_handle_missing_profile(self):
        for url_name in [
            'user_app:home',
            'user_app:about',
            'user_app:skills',
            'user_app:projects',
            'user_app:experience',
            'user_app:education',
            'user_app:certifications',
            'user_app:achievements',
            'user_app:contact',
        ]:
            resp = self.client.get(reverse(url_name))
            self.assertEqual(resp.status_code, 200, f'{url_name} should return 200')

    def test_public_pages_are_strictly_read_only(self):
        for url_name in [
            'user_app:home',
            'user_app:about',
            'user_app:skills',
            'user_app:projects',
            'user_app:experience',
            'user_app:education',
            'user_app:certifications',
            'user_app:achievements',
            'user_app:contact',
            'user_app:resume_download',
        ]:
            url = reverse(url_name)
            self.assertEqual(self.client.post(url, {}).status_code, 405)
            self.assertEqual(self.client.delete(url).status_code, 405)

    def test_skills_ordered_by_display_order_and_active_only(self):
        resp = self.client.get(reverse('user_app:skills'))
        skills = list(resp.context['skills'])
        self.assertEqual(skills, [self.skill_a, self.skill_b])
        self.assertNotContains(resp, 'HiddenSkill')

    def test_project_detail_slug_and_inactive_404(self):
        resp = self.client.get(
            reverse('user_app:project_detail', args=[self.project_featured.slug])
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Featured App')

        inactive_resp = self.client.get(
            reverse('user_app:project_detail', args=[self.project_inactive.slug])
        )
        self.assertEqual(inactive_resp.status_code, 404)

        missing_resp = self.client.get(
            reverse('user_app:project_detail', args=['does-not-exist'])
        )
        self.assertEqual(missing_resp.status_code, 404)

    def test_resume_download_and_missing_resume_404(self):
        self.assertEqual(self.client.get(reverse('user_app:resume_download')).status_code, 404)

        resume = SimpleUploadedFile('resume.pdf', b'%PDF-1.4 dummy pdf', content_type='application/pdf')
        Profile.objects.create(
            name='Jane Doe',
            professional_title='Backend Engineer',
            short_introduction='Intro',
            about_description='Bio',
            email='jane@example.com',
            location='Remote',
            resume_file=resume,
            is_active=True,
        )

        download_resp = self.client.get(reverse('user_app:resume_download'))
        self.assertEqual(download_resp.status_code, 200)
        self.assertIn('attachment;', download_resp['Content-Disposition'])
        download_resp.close()

        view_resp = self.client.get(reverse('user_app:resume_view'))
        self.assertEqual(view_resp.status_code, 200)
        self.assertIn('inline;', view_resp['Content-Disposition'])
        view_resp.close()

    def test_invalid_url_returns_404(self):
        resp = self.client.get('/nonexistent-endpoint/')
        self.assertEqual(resp.status_code, 404)
