import datetime
import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from admin_app.models import Education, Experience, Profile, Project, Skill


class Command(BaseCommand):
    """Idempotently ensure an initial admin user and resume portfolio data exist."""

    help = 'Seed initial admin user and portfolio records from resume if missing.'

    def handle(self, *args, **options):
        User = get_user_model()
        username = os.environ.get('DJANGO_SUPERUSER_USERNAME', 'admin').strip() or 'admin'
        email = os.environ.get('DJANGO_SUPERUSER_EMAIL', 'varunmuthukumar29@gmail.com').strip()
        password = os.environ.get('DJANGO_SUPERUSER_PASSWORD') or 'admin'

        user, created = User.objects.get_or_create(
            username=username,
            defaults={'email': email, 'is_staff': True, 'is_superuser': True, 'is_active': True},
        )
        if created:
            user.set_password(password)
            user.save()
            self.stdout.write(self.style.SUCCESS(f'Created superuser "{username}".'))
        elif not user.is_staff or not user.is_superuser:
            user.is_staff = True
            user.is_superuser = True
            user.save(update_fields=['is_staff', 'is_superuser'])

        if not Profile.objects.exists():
            Profile.objects.create(
                name='Varun M',
                professional_title='Python Developer',
                location='India',
                availability='Open to Python & Django Developer opportunities',
                roles=['Python Developer', 'Django Backend Developer', 'REST API Developer'],
                short_introduction=(
                    'Computer Science graduate and aspiring Python Developer with hands-on '
                    'internship experience developing web applications using Python, Django, '
                    'Django REST Framework, and Flask.'
                ),
                about_description=(
                    'Computer Science graduate and aspiring Python Developer with hands-on '
                    'internship experience developing web applications using Python, Django, '
                    'Django REST Framework, and Flask.\n\nStrong foundation in backend '
                    'development, Django ORM, and relational database management.'
                ),
                career_objective=(
                    'Eager to apply technical skills, contribute to real-world projects, '
                    'and grow as a Python Developer.'
                ),
                email='varunmuthukumar29@gmail.com',
                phone='+91 8248991082',
                linkedin_url='https://www.linkedin.com/in/varunmuthukumarcse058',
                github_url='https://github.com/varun-058',
                is_active=True,
            )
            self.stdout.write(self.style.SUCCESS('Created Profile for Varun M.'))

        skills_by_cat = {
            Skill.CATEGORY_BACKEND: [
                'Python', 'Django', 'Django REST Framework', 'Flask', 'Django ORM',
                'RESTful APIs', 'API Design', 'JSON', 'JWT', 'MVC/MVT',
            ],
            Skill.CATEGORY_DATABASE: [
                'SQL', 'MySQL', 'PostgreSQL', 'SQLite', 'Schema Design',
                'Indexing', 'Query Optimization',
            ],
            Skill.CATEGORY_FRONTEND: ['HTML', 'CSS', 'JavaScript', 'Bootstrap', 'React.js'],
            Skill.CATEGORY_TOOLS: ['Git', 'GitHub', 'Postman', 'Pytest'],
        }
        featured_names = {
            'Python', 'Django', 'Django REST Framework', 'Flask',
            'MySQL', 'PostgreSQL', 'SQLite', 'Git',
        }
        skill_map = {}
        order = 1
        for cat, names in skills_by_cat.items():
            for name in names:
                sk, _ = Skill.objects.get_or_create(
                    name=name,
                    defaults={
                        'category': cat,
                        'level': 80,
                        'display_order': order,
                        'is_featured': name in featured_names,
                        'is_active': True,
                    },
                )
                skill_map[name] = sk
                order += 1

        if not Experience.objects.filter(company='iROHUB Infotech Pvt. Ltd.').exists():
            exp = Experience.objects.create(
                job_title='Python Developer Intern',
                company='iROHUB Infotech Pvt. Ltd.',
                employment_type=Experience.TYPE_INTERNSHIP,
                start_date=datetime.date(2026, 7, 1),
                currently_working=True,
                responsibilities=(
                    'Develop Django REST Framework endpoints using serializers and viewsets, with role-based access control.\n'
                    'Design normalized MySQL/SQLite schemas and optimize Django ORM queries using select_related and prefetch_related.\n'
                    'Integrate APIs with React.js and Bootstrap; define JSON contracts, validate endpoints in Postman, and collaborate using Git/GitHub, code reviews, and Agile sprints.'
                ),
                display_order=1,
                is_active=True,
            )
            exp_techs = [
                skill_map[n]
                for n in ['Python', 'Django', 'Django REST Framework', 'MySQL', 'SQLite', 'React.js', 'Bootstrap', 'Postman', 'Git', 'GitHub']
                if n in skill_map
            ]
            exp.technologies.set(exp_techs)

        projects_data = [
            {
                'title': 'PhishGuard – Automated Phishing Detection System',
                'slug': 'phishguard',
                'category': Project.CATEGORY_API,
                'year': 2026,
                'status': 'Completed',
                'github_url': 'https://github.com/varun-058/phising-detection-system',
                'short_description': 'Automated URL risk-assessment pipeline and Flask REST API for real-time phishing detection.',
                'detailed_description': (
                    'Engineered a Python URL risk-assessment pipeline extracting lexical, domain, '
                    'and host-based features with configurable scoring to classify suspicious URLs.\n\n'
                    'Exposed real-time phishing detection and risk-score reporting through a Flask '
                    'REST API with structured JSON request and response handling.'
                ),
                'features': [
                    'Lexical, domain, and host-based URL feature extraction',
                    'Configurable risk scoring pipeline',
                    'Real-time Flask REST API with structured JSON responses',
                ],
                'tech': ['Python', 'Flask', 'RESTful APIs', 'JSON'],
                'display_order': 1,
            },
            {
                'title': 'Prompt Guard – Differential Privacy Layer for LLMs',
                'slug': 'prompt-guard',
                'category': Project.CATEGORY_API,
                'year': 2026,
                'status': 'Completed',
                'github_url': 'https://github.com/varun-058/PromptGuard',
                'short_description': 'Flask REST proxy middleware with PII sanitization and differential privacy budgets for LLMs.',
                'detailed_description': (
                    'Developed a Flask REST proxy middleware to detect and sanitize sensitive '
                    'prompt data and PII before forwarding requests to external LLMs.\n\n'
                    'Implemented configurable epsilon/delta differential privacy budgets and '
                    'SQLite-backed audit logging to track privacy usage and sanitized requests.'
                ),
                'features': [
                    'Sensitive prompt data and PII detection and sanitization',
                    'Configurable epsilon/delta differential privacy budgets',
                    'SQLite-backed audit logging for privacy usage tracking',
                ],
                'tech': ['Python', 'Flask', 'SQLite', 'RESTful APIs'],
                'display_order': 2,
            },
            {
                'title': 'SmartStudy – Django Learning Platform',
                'slug': 'smartstudy',
                'category': Project.CATEGORY_WEB,
                'year': 2026,
                'status': 'Completed',
                'github_url': 'https://github.com/varun-058/SmartStudy',
                'short_description': 'Multi-app Django MVT learning platform with dedicated admin, instructor, and learner modules.',
                'detailed_description': (
                    'Architected a multi-app Django web application following the MVT pattern '
                    'with 3 dedicated modules for admins, instructors, and learners.\n\n'
                    'Implemented user authentication, role-based access workflows, relational '
                    'Django ORM models, and server-rendered templates for course management.'
                ),
                'features': [
                    'Multi-app Django MVT architecture for admins, instructors, and learners',
                    'User authentication and role-based access workflows',
                    'Relational Django ORM models and server-rendered templates',
                ],
                'tech': ['Python', 'Django', 'Django ORM', 'HTML', 'CSS', 'Bootstrap'],
                'display_order': 3,
            },
            {
                'title': 'NavPredict – Traffic Prediction & Spatial Analytics',
                'slug': 'navpredict',
                'category': Project.CATEGORY_ML,
                'year': 2024,
                'status': 'Completed',
                'github_url': 'https://github.com/varun-058/NavPredict',
                'short_description': 'Python traffic forecasting system combining ST-GNN, LSTMs, and OpenStreetMap graphs.',
                'detailed_description': (
                    'Built a Python traffic forecasting system combining Spatio-Temporal Graph '
                    'Neural Networks (ST-GNN) and LSTMs to capture spatial and temporal dependencies.\n\n'
                    'Constructed road-network graph representations from OpenStreetMap data '
                    'using OSMnx to support traffic prediction and spatial analytics.'
                ),
                'features': [
                    'ST-GNN and LSTM spatiotemporal traffic forecasting',
                    'Road-network graph construction from OpenStreetMap via OSMnx',
                ],
                'tech': ['Python'],
                'display_order': 4,
            },
        ]

        for pdata in projects_data:
            tech_names = pdata.pop('tech')
            proj, proj_created = Project.objects.get_or_create(
                slug=pdata['slug'],
                defaults={**pdata, 'is_featured': True, 'is_active': True},
            )
            if proj_created:
                proj.technologies.set([skill_map[n] for n in tech_names if n in skill_map])

        if not Education.objects.filter(institution='Amrita Vishwa Vidyapeetham').exists():
            Education.objects.create(
                degree='B.Tech.',
                specialization='Computer Science and Engineering',
                institution='Amrita Vishwa Vidyapeetham',
                start_year=2022,
                end_year=2026,
                display_order=1,
                is_active=True,
            )

        self.stdout.write(self.style.SUCCESS('Portfolio seed completed.'))
