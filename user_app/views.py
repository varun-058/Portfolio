import json
import os
from xml.sax.saxutils import escape

from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import render
from django.urls import reverse
from django.views import View
from django.views.generic import DetailView, ListView, TemplateView

from admin_app.models import (
    Achievement,
    Certification,
    Education,
    Experience,
    Profile,
    Project,
    ResumeVersion,
    Skill,
    TechnicalKnowledge,
)
from admin_app.services import build_skill_categories, get_active_profile


def custom_400_view(request, exception=None):
    """Render the custom 400 Bad Request page."""
    return render(
        request,
        'user_app/error.html',
        {
            'error_code': '400',
            'error_title': 'Bad request',
            'error_heading': 'That request could not be processed.',
            'error_message': 'Please check the URL or form parameters and try again.',
        },
        status=400,
    )


def custom_403_view(request, exception=None):
    """Render the custom 403 Forbidden page."""
    return render(
        request,
        'user_app/error.html',
        {
            'error_code': '403',
            'error_title': 'Access denied',
            'error_heading': 'You do not have permission to view this page.',
            'error_message': 'Administrator privileges are required to access this area.',
        },
        status=403,
    )


def custom_404_view(request, exception=None):
    """Render the custom 404 error page."""
    return render(request, 'user_app/404.html', status=404)


def custom_500_view(request):
    """Render the custom 500 Server Error page."""
    return render(
        request,
        'user_app/error.html',
        {
            'error_code': '500',
            'error_title': 'Server error',
            'error_heading': 'Something went wrong on our end.',
            'error_message': 'Please try again in a moment or return to the home page.',
        },
        status=500,
    )


class ReadOnlyMixin:
    """Enforce strictly read-only HTTP methods on public views."""

    http_method_names = ['get', 'head', 'options']

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.setdefault('profile', get_active_profile())
        return context


class HomeView(ReadOnlyMixin, TemplateView):
    """Public portfolio home page with featured content."""

    template_name = 'user_app/home.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        profile = context.get('profile')

        featured_projects = (
            Project.objects.filter(is_active=True, is_featured=True)
            .prefetch_related('technologies')
            .order_by('display_order', '-created_at')
        )
        featured_skills = Skill.objects.filter(
            is_active=True, is_featured=True
        ).order_by('display_order', 'name')
        if not featured_skills.exists():
            featured_skills = Skill.objects.filter(is_active=True).order_by('display_order', 'name')

        all_skills = Skill.objects.filter(is_active=True).order_by('display_order', 'name')
        skill_categories = build_skill_categories(all_skills)

        latest_experience = (
            Experience.objects.filter(is_active=True)
            .prefetch_related('technologies')
            .order_by('display_order', '-start_date')[:3]
        )

        roles = []
        if profile and profile.roles:
            roles = [r for r in profile.roles if isinstance(r, str) and r.strip()]
        if not roles and profile and profile.professional_title:
            roles = [profile.professional_title]
        if not roles:
            roles = ['Python & Django Developer', 'Backend Engineer']

        hero_chips = [
            {'icon': s.icon or 'code', 'label': s.name}
            for s in featured_skills[:3]
        ]

        projects_count = Project.objects.filter(is_active=True).count()
        skills_count = all_skills.count()
        experience_count = Experience.objects.filter(is_active=True).count()
        certifications_count = Certification.objects.filter(is_active=True).count()
        achievements_count = Achievement.objects.filter(is_active=True).count()

        stats = [
            {'value': projects_count, 'suffix': '+', 'label': 'Projects built'},
            {'value': skills_count, 'suffix': '+', 'label': 'Technologies'},
            {'value': experience_count, 'suffix': '', 'label': 'Experience roles'},
            {
                'value': certifications_count + achievements_count,
                'suffix': '',
                'label': 'Credentials & awards',
            },
        ]

        context.update(
            {
                'roles': roles,
                'hero_chips': hero_chips,
                'stats': stats,
                'featured_projects': featured_projects,
                'featured_skills': featured_skills,
                'skill_categories': skill_categories,
                'experiences': latest_experience,
                'latest_experience': latest_experience,
                'stack_highlights': [s.name for s in featured_skills[:8]],
                'certifications_count': certifications_count,
                'achievements_count': achievements_count,
                'person_json_ld': json.dumps(
                    {
                        '@context': 'https://schema.org',
                        '@type': 'Person',
                        'name': profile.name if profile else 'Developer Portfolio',
                        'jobTitle': profile.professional_title if profile else 'Software Developer',
                        'url': self.request.build_absolute_uri(),
                        'sameAs': [
                            u
                            for u in [
                                profile.github_url if profile else '',
                                profile.linkedin_url if profile else '',
                            ]
                            if u
                        ],
                    }
                ),
            }
        )
        return context


class AboutView(ReadOnlyMixin, TemplateView):
    """Public about page."""

    template_name = 'user_app/about.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        profile = context.get('profile')
        educations = Education.objects.filter(is_active=True).order_by(
            'display_order', '-start_year'
        )
        context.update(
            {
                'educations': educations,
                'interests': (profile.interests if profile and profile.interests else []),
                'journey': (profile.journey if profile and profile.journey else []),
                'strengths': (profile.strengths if profile and profile.strengths else []),
                'highlights': (profile.highlights if profile and profile.highlights else []),
                'knowledge_topics': TechnicalKnowledge.objects.active().order_by(
                    'display_order', 'title'
                ),
            }
        )
        return context


class SkillListView(ReadOnlyMixin, ListView):
    """Public skills listing ordered by display_order."""

    template_name = 'user_app/skills.html'
    context_object_name = 'skills'

    def get_queryset(self):
        queryset = Skill.objects.filter(is_active=True).order_by('display_order', 'name')
        category = self.request.GET.get('category', '').strip()
        if category:
            queryset = queryset.filter(category=category)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        skill_categories = build_skill_categories(context['skills'])
        context['category_choices'] = Skill.CATEGORY_CHOICES
        context['selected_category'] = self.request.GET.get('category', '').strip()
        context['skill_categories'] = skill_categories
        context['skill_chart'] = {
            'labels': [c['name'] for c in skill_categories],
            'values': [c['average'] for c in skill_categories],
        }
        return context


class ProjectListView(ReadOnlyMixin, ListView):
    """Public projects listing ordered by display_order."""

    template_name = 'user_app/projects.html'
    context_object_name = 'projects'

    def get_queryset(self):
        queryset = (
            Project.objects.filter(is_active=True)
            .prefetch_related('technologies')
            .order_by('display_order', '-created_at')
        )
        category = self.request.GET.get('category', '').strip()
        if category:
            queryset = queryset.filter(category=category)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        all_active = list(context['projects'])
        used_slugs = {p.category for p in all_active}
        categories = [
            {'slug': slug, 'name': label}
            for slug, label in Project.CATEGORY_CHOICES
            if slug in used_slugs
        ]
        context['featured_projects'] = [p for p in all_active if p.is_featured]
        context['categories'] = categories
        context['category_choices'] = Project.CATEGORY_CHOICES
        context['selected_category'] = self.request.GET.get('category', '').strip()
        return context


class ProjectDetailView(ReadOnlyMixin, DetailView):
    """Public project detail page resolved by slug."""

    template_name = 'user_app/project_detail.html'
    context_object_name = 'project'
    slug_field = 'slug'
    slug_url_kwarg = 'slug'

    def get_queryset(self):
        if self.request.user.is_authenticated and self.request.user.is_staff and self.request.GET.get('preview') == '1':
            return Project.objects.with_relations()
        return Project.objects.published().with_relations()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        ordered = list(
            Project.objects.filter(is_active=True).order_by('display_order', '-created_at')
        )
        prev_project = None
        next_project = None
        for idx, proj in enumerate(ordered):
            if proj.pk == self.object.pk:
                if idx > 0:
                    prev_project = ordered[idx - 1]
                if idx + 1 < len(ordered):
                    next_project = ordered[idx + 1]
                break
        context['prev_project'] = prev_project
        context['next_project'] = next_project
        context['related_projects'] = list(
            Project.objects.filter(is_active=True, category=self.object.category)
            .exclude(pk=self.object.pk)
            .prefetch_related('technologies')
            .order_by('display_order', '-created_at')[:3]
        )
        context['project_json_ld'] = json.dumps(
            {
                '@context': 'https://schema.org',
                '@type': 'SoftwareSourceCode',
                'name': self.object.title,
                'description': self.object.short_description,
                'codeRepository': self.object.github_url or None,
                'url': self.request.build_absolute_uri(),
                'programmingLanguage': self.object.tech,
            }
        )
        return context


class ExperienceListView(ReadOnlyMixin, ListView):
    """Public work experience listing ordered by display_order."""

    template_name = 'user_app/experience.html'
    context_object_name = 'experiences'

    def get_queryset(self):
        return (
            Experience.objects.filter(is_active=True)
            .prefetch_related('technologies', 'projects_contributed')
            .order_by('display_order', '-start_date')
        )


class EducationListView(ReadOnlyMixin, ListView):
    """Public education listing ordered by display_order."""

    template_name = 'user_app/education.html'
    context_object_name = 'educations'

    def get_queryset(self):
        return Education.objects.filter(is_active=True).order_by(
            'display_order', '-start_year'
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['education_list'] = context['educations']
        return context


class CertificationListView(ReadOnlyMixin, ListView):
    """Public certifications and achievements listing ordered by display_order."""

    template_name = 'user_app/certifications.html'
    context_object_name = 'certifications'

    def get_queryset(self):
        return (
            Certification.objects.filter(is_active=True)
            .prefetch_related('skills')
            .order_by('display_order', '-issue_date')
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['achievements'] = Achievement.objects.filter(is_active=True).order_by(
            'display_order', '-date'
        )
        return context


class AchievementListView(ReadOnlyMixin, ListView):
    """Public achievements listing ordered by display_order."""

    template_name = 'user_app/certifications.html'
    context_object_name = 'achievements'

    def get_queryset(self):
        return Achievement.objects.filter(is_active=True).order_by(
            'display_order', '-date'
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['certifications'] = Certification.objects.filter(is_active=True).order_by(
            'display_order', '-issue_date'
        )
        return context


class ContactView(ReadOnlyMixin, TemplateView):
    """Public contact information page (read-only)."""

    template_name = 'user_app/contact.html'


class ResumeFileView(View):
    """Serve the active profile's resume file for viewing or downloading."""

    http_method_names = ['get', 'head', 'options']
    as_attachment = True

    def get(self, request, *args, **kwargs):
        profile = get_active_profile()
        file_field = profile.resume_file if profile and profile.resume_file else None
        if not file_field:
            active_version = ResumeVersion.objects.filter(is_active=True).first()
            file_field = active_version.file if active_version else None

        if not file_field:
            raise Http404('Resume is not available.')

        storage = file_field.storage
        if not storage.exists(file_field.name):
            raise Http404('Resume file was not found.')

        file_handle = file_field.open('rb')
        filename = os.path.basename(file_field.name)
        return FileResponse(
            file_handle,
            as_attachment=self.as_attachment,
            filename=filename,
        )


class SitemapView(View):
    """Serve dynamic XML sitemap for all public pages and active projects."""

    http_method_names = ['get', 'head', 'options']

    def get(self, request, *args, **kwargs):
        static_names = [
            'user_app:home',
            'user_app:about',
            'user_app:skills',
            'user_app:projects',
            'user_app:experience',
            'user_app:education',
            'user_app:certifications',
            'user_app:achievements',
            'user_app:contact',
        ]
        urls = [
            {'loc': request.build_absolute_uri(reverse(name)), 'lastmod': None}
            for name in static_names
        ]
        for proj in Project.objects.filter(is_active=True).order_by('display_order', '-created_at'):
            urls.append(
                {
                    'loc': request.build_absolute_uri(
                        reverse('user_app:project_detail', args=[proj.slug])
                    ),
                    'lastmod': proj.updated_at.strftime('%Y-%m-%d'),
                }
            )

        lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
        for item in urls:
            lines.append('  <url>')
            lines.append(f'    <loc>{escape(item["loc"])}</loc>')
            if item['lastmod']:
                lines.append(f'    <lastmod>{item["lastmod"]}</lastmod>')
            lines.append('  </url>')
        lines.append('</urlset>')
        return HttpResponse('\n'.join(lines), content_type='application/xml')


class RobotsTxtView(View):
    """Serve robots.txt disallowing admin-panel and linking to sitemap.xml."""

    http_method_names = ['get', 'head', 'options']

    def get(self, request, *args, **kwargs):
        sitemap_url = request.build_absolute_uri(reverse('user_app:sitemap'))
        content = '\n'.join(
            [
                'User-agent: *',
                'Allow: /',
                'Disallow: /admin-panel/',
                f'Sitemap: {sitemap_url}',
                '',
            ]
        )
        return HttpResponse(content, content_type='text/plain')
