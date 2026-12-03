from django.core.cache import cache
from django.db.models import Max

from .models import (
    Achievement,
    Certification,
    Education,
    Experience,
    Profile,
    Project,
    ResumeVersion,
    Skill,
    SkillCategory,
)

ACTIVE_PROFILE_CACHE_KEY = 'pf:active_profile'
CACHE_TTL_SECONDS = 300
_CACHE_SENTINEL = object()


def invalidate_portfolio_cache():
    """Clear cached portfolio data immediately when content changes."""
    cache.delete(ACTIVE_PROFILE_CACHE_KEY)


def get_active_profile():
    """Return the active developer profile, cached in memory."""
    profile = cache.get(ACTIVE_PROFILE_CACHE_KEY, _CACHE_SENTINEL)
    if profile is _CACHE_SENTINEL:
        profile = Profile.objects.active().order_by('-updated_at').first()
        cache.set(ACTIVE_PROFILE_CACHE_KEY, profile, CACHE_TTL_SECONDS)
    return profile


def build_skill_categories(skills_qs=None):
    """Group skills by category with averages and icons in minimal queries."""
    if skills_qs is None:
        skills_qs = Skill.objects.active().order_by('display_order', 'name')

    choices_map = dict(Skill.CATEGORY_CHOICES)
    custom_cats = {c.slug: c for c in SkillCategory.objects.all()}

    grouped = {}
    for skill in skills_qs:
        slug = skill.category or Skill.CATEGORY_OTHER
        if slug not in grouped:
            custom = custom_cats.get(slug)
            name = custom.name if custom else choices_map.get(slug, slug.replace('_', ' ').title())
            icon = (
                custom.icon
                if custom and custom.icon
                else Skill.CATEGORY_ICONS.get(slug, 'layers')
            )
            grouped[slug] = {
                'slug': slug,
                'name': name,
                'icon': icon,
                'skills': [],
                'average': 0,
            }
        grouped[slug]['skills'].append(skill)

    categories = list(grouped.values())
    for cat in categories:
        levels = [s.level for s in cat['skills']]
        cat['average'] = round(sum(levels) / len(levels)) if levels else 0
    return categories


def get_dashboard_analytics():
    """Compute real database-driven analytics for the admin dashboard."""
    sections = [
        ('Profile', Profile, 'admin_app:profile_list'),
        ('Skills', Skill, 'admin_app:skills_list'),
        ('Projects', Project, 'admin_app:project_list'),
        ('Experience', Experience, 'admin_app:experience_list'),
        ('Education', Education, 'admin_app:education_list'),
        ('Certifications', Certification, 'admin_app:certification_list'),
        ('Achievements', Achievement, 'admin_app:achievement_list'),
    ]

    latest_updates = []
    for label, model, url_name in sections:
        agg = model.objects.aggregate(latest=Max('updated_at'))
        if agg['latest']:
            latest_updates.append(
                {
                    'section': label,
                    'updated_at': agg['latest'],
                    'url_name': url_name,
                }
            )
    latest_updates.sort(key=lambda item: item['updated_at'], reverse=True)

    total_projects = Project.objects.count()
    active_projects = Project.objects.filter(is_active=True).count()
    featured_projects_count = Project.objects.filter(is_featured=True).count()
    total_skills = Skill.objects.count()
    visible_skills = Skill.objects.filter(is_active=True).count()
    total_experience = Experience.objects.count()
    total_education = Education.objects.count()
    total_certifications = Certification.objects.count()
    total_achievements = Achievement.objects.count()

    active_profile = Profile.objects.active().order_by('-updated_at').first()
    has_profile = active_profile is not None
    has_resume = bool(
        (active_profile and active_profile.resume_file)
        or ResumeVersion.objects.filter(is_active=True).exists()
    )

    dashboard_stats = [
        {
            'label': 'Projects',
            'value': total_projects,
            'icon': 'folder-kanban',
            'hint': f'{active_projects} published',
        },
        {
            'label': 'Skills',
            'value': total_skills,
            'icon': 'code',
            'hint': f'{visible_skills} visible',
        },
        {
            'label': 'Experience',
            'value': total_experience,
            'icon': 'briefcase',
            'hint': f'{total_education} education',
        },
        {
            'label': 'Credentials',
            'value': total_certifications + total_achievements,
            'icon': 'award',
            'hint': f'{total_certifications} certs · {total_achievements} awards',
        },
    ]

    skill_cats = build_skill_categories(Skill.objects.all().order_by('display_order', 'name'))
    dashboard_chart = {
        'content': {
            'labels': ['Projects', 'Skills', 'Experience', 'Education', 'Certifications', 'Achievements'],
            'values': [
                total_projects,
                total_skills,
                total_experience,
                total_education,
                total_certifications,
                total_achievements,
            ],
        },
        'skills': {
            'labels': [c['name'] for c in skill_cats],
            'values': [c['average'] for c in skill_cats],
        },
    }

    completeness_items = [
        {'label': 'Developer profile configured', 'done': has_profile},
        {'label': 'Resume PDF uploaded', 'done': has_resume},
        {'label': 'At least one published project', 'done': active_projects > 0},
        {'label': 'Technical skills added', 'done': total_skills > 0},
        {'label': 'Experience or education added', 'done': (total_experience + total_education) > 0},
    ]
    done_count = sum(1 for item in completeness_items if item['done'])
    completeness = {
        'percent': round((done_count / len(completeness_items)) * 100),
        'items': completeness_items,
    }

    return {
        'total_projects': total_projects,
        'active_projects': active_projects,
        'featured_projects_count': featured_projects_count,
        'total_skills': total_skills,
        'total_experience': total_experience,
        'total_education': total_education,
        'total_certifications': total_certifications,
        'total_achievements': total_achievements,
        'has_profile': has_profile,
        'latest_updates': latest_updates,
        'dashboard_stats': dashboard_stats,
        'dashboard_chart': dashboard_chart,
        'completeness': completeness,
        'recent_projects': Project.objects.with_relations().order_by('-created_at')[:5],
        'recently_updated_projects': Project.objects.with_relations().order_by('-updated_at')[:5],
    }
