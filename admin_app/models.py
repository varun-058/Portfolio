import os

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator, URLValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone
from django.utils.text import slugify


class ActiveQuerySet(models.QuerySet):
    """Reusable queryset for models with is_active and display_order."""

    def active(self):
        return self.filter(is_active=True)


class ProjectQuerySet(ActiveQuerySet):
    """Optimized queryset for Project records."""

    def published(self):
        return self.filter(is_active=True)

    def featured(self):
        return self.filter(is_active=True, is_featured=True)

    def with_relations(self):
        return self.prefetch_related(
            'technologies',
            'gallery_images',
            'api_endpoints',
            'code_snippets',
        )


class SkillQuerySet(ActiveQuerySet):
    """Optimized queryset for Skill records."""

    def featured(self):
        return self.filter(is_active=True, is_featured=True)


class ExperienceQuerySet(ActiveQuerySet):
    """Optimized queryset for Experience records."""

    def with_relations(self):
        return self.prefetch_related('technologies')

from .validators import (
    UniqueFilePath,
    image_extension_validator,
    image_size_validator,
    resume_extension_validator,
    resume_size_validator,
)


class Profile(models.Model):
    """Developer profile and contact information."""

    name = models.CharField(max_length=150)
    professional_title = models.CharField(max_length=200)
    profile_image = models.ImageField(
        upload_to=UniqueFilePath('profile/images'),
        validators=[image_extension_validator, image_size_validator],
        blank=True,
        null=True,
    )
    short_introduction = models.CharField(max_length=500)
    about_description = models.TextField()
    email = models.EmailField()
    phone = models.CharField(max_length=30, blank=True)
    location = models.CharField(max_length=150)
    linkedin_url = models.URLField(blank=True)
    github_url = models.URLField(blank=True)
    other_social_links = models.JSONField(
        default=dict,
        blank=True,
        help_text='JSON object mapping platform names to profile URLs.',
    )
    resume_file = models.FileField(
        upload_to=UniqueFilePath('profile/resumes'),
        validators=[resume_extension_validator, resume_size_validator],
        blank=True,
        null=True,
    )
    availability = models.CharField(
        max_length=150,
        blank=True,
        default='Open to new opportunities',
    )
    career_objective = models.TextField(blank=True)
    roles = models.JSONField(default=list, blank=True)
    interests = models.JSONField(default=list, blank=True)
    journey = models.JSONField(default=list, blank=True)
    strengths = models.JSONField(default=list, blank=True)
    highlights = models.JSONField(default=list, blank=True)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = ActiveQuerySet.as_manager()

    class Meta:
        ordering = ['-updated_at']
        verbose_name = 'Profile'
        verbose_name_plural = 'Profiles'

    def __str__(self):
        return f'{self.name} — {self.professional_title}'

    @property
    def full_name(self):
        return self.name

    @property
    def initials(self):
        parts = [p[0].upper() for p in self.name.split() if p]
        return ''.join(parts[:2]) or '</>'

    @property
    def headline(self):
        return self.professional_title

    @property
    def photo(self):
        return self.profile_image

    @property
    def short_intro(self):
        return self.short_introduction

    @property
    def about_intro(self):
        return self.about_description

    def clean(self):
        super().clean()
        if self.other_social_links is not None:
            if not isinstance(self.other_social_links, dict):
                raise ValidationError(
                    {'other_social_links': 'Other social links must be a JSON object.'}
                )
            url_validator = URLValidator()
            for platform, url in self.other_social_links.items():
                if not isinstance(platform, str) or not platform.strip():
                    raise ValidationError(
                        {'other_social_links': 'Social platform names must be non-empty strings.'}
                    )
                if not isinstance(url, str):
                    raise ValidationError(
                        {'other_social_links': f'URL for "{platform}" must be a string.'}
                    )
                try:
                    url_validator(url)
                except ValidationError as exc:
                    raise ValidationError(
                        {'other_social_links': f'Invalid URL for "{platform}": {url}'}
                    ) from exc


class SkillCategory(models.Model):
    """Skill category metadata for grouping and icons."""

    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True, blank=True)
    icon = models.CharField(max_length=100, blank=True, default='layers')
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['display_order', 'name']
        verbose_name_plural = 'Skill Categories'

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name) or 'category'
        super().save(*args, **kwargs)


class Skill(models.Model):
    """Technical skill or technology."""

    CATEGORY_BACKEND = 'backend'
    CATEGORY_FRONTEND = 'frontend'
    CATEGORY_DATABASE = 'database'
    CATEGORY_DEVOPS = 'devops'
    CATEGORY_TOOLS = 'tools'
    CATEGORY_OTHER = 'other'

    CATEGORY_CHOICES = [
        (CATEGORY_BACKEND, 'Backend'),
        (CATEGORY_FRONTEND, 'Frontend'),
        (CATEGORY_DATABASE, 'Database'),
        (CATEGORY_DEVOPS, 'DevOps & Cloud'),
        (CATEGORY_TOOLS, 'Tools & Testing'),
        (CATEGORY_OTHER, 'Other'),
    ]

    CATEGORY_ICONS = {
        CATEGORY_BACKEND: 'server',
        CATEGORY_FRONTEND: 'layout',
        CATEGORY_DATABASE: 'database',
        CATEGORY_DEVOPS: 'cloud',
        CATEGORY_TOOLS: 'wrench',
        CATEGORY_OTHER: 'layers',
    }

    PROFICIENCY_BEGINNER = 'beginner'
    PROFICIENCY_INTERMEDIATE = 'intermediate'
    PROFICIENCY_ADVANCED = 'advanced'
    PROFICIENCY_EXPERT = 'expert'

    PROFICIENCY_CHOICES = [
        (PROFICIENCY_BEGINNER, 'Beginner'),
        (PROFICIENCY_INTERMEDIATE, 'Intermediate'),
        (PROFICIENCY_ADVANCED, 'Advanced'),
        (PROFICIENCY_EXPERT, 'Expert'),
    ]

    PROFICIENCY_LEVEL_MAP = {
        PROFICIENCY_BEGINNER: 40,
        PROFICIENCY_INTERMEDIATE: 65,
        PROFICIENCY_ADVANCED: 85,
        PROFICIENCY_EXPERT: 95,
    }

    name = models.CharField(max_length=100, unique=True)
    category = models.CharField(
        max_length=50,
        default=CATEGORY_BACKEND,
        db_index=True,
    )
    proficiency_level = models.CharField(
        max_length=20,
        choices=PROFICIENCY_CHOICES,
        blank=True,
    )
    level = models.PositiveIntegerField(
        default=75,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    icon = models.CharField(
        max_length=100,
        blank=True,
        help_text='Icon class name or identifier.',
    )
    display_order = models.PositiveIntegerField(default=0, db_index=True)
    is_featured = models.BooleanField(default=False, db_index=True)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = SkillQuerySet.as_manager()

    class Meta:
        ordering = ['display_order', 'name']
        indexes = [
            models.Index(fields=['is_active', 'is_featured', 'display_order']),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(level__gte=0, level__lte=100),
                name='skill_level_range_0_100',
            ),
        ]

    def __str__(self):
        return self.name

    @property
    def order(self):
        return self.display_order

    @property
    def is_visible(self):
        return self.is_active

    @property
    def category_display(self):
        choices_dict = dict(self.CATEGORY_CHOICES)
        if self.category in choices_dict:
            return choices_dict[self.category]
        cat = SkillCategory.objects.filter(slug=self.category).first()
        return cat.name if cat else self.category.replace('_', ' ').title()


class Project(models.Model):
    """Portfolio project with slug routing and technology relationships."""

    CATEGORY_WEB = 'web'
    CATEGORY_API = 'api'
    CATEGORY_MOBILE = 'mobile'
    CATEGORY_CLI = 'cli'
    CATEGORY_ML = 'ml'
    CATEGORY_OTHER = 'other'

    CATEGORY_CHOICES = [
        (CATEGORY_WEB, 'Web Application'),
        (CATEGORY_API, 'API / Backend'),
        (CATEGORY_MOBILE, 'Mobile App'),
        (CATEGORY_CLI, 'CLI / Tooling'),
        (CATEGORY_ML, 'Data / ML'),
        (CATEGORY_OTHER, 'Other'),
    ]

    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    short_description = models.CharField(max_length=400)
    detailed_description = models.TextField()
    project_image = models.ImageField(
        upload_to=UniqueFilePath('projects/images'),
        validators=[image_extension_validator, image_size_validator],
        blank=True,
        null=True,
    )
    technologies = models.ManyToManyField(
        Skill,
        related_name='projects',
        blank=True,
    )
    github_url = models.URLField(blank=True)
    live_demo_url = models.URLField(blank=True)
    category = models.CharField(
        max_length=30,
        choices=CATEGORY_CHOICES,
        default=CATEGORY_WEB,
        db_index=True,
    )
    role = models.CharField(max_length=120, blank=True)
    year = models.PositiveIntegerField(blank=True, null=True)
    status = models.CharField(max_length=60, blank=True)
    features = models.JSONField(default=list, blank=True)
    objectives = models.TextField(blank=True)
    problem_statement = models.TextField(blank=True)
    proposed_solution = models.TextField(blank=True)
    architecture_summary = models.TextField(blank=True)
    database_design = models.TextField(blank=True)
    implementation_responsibilities = models.TextField(blank=True)
    implementation_details = models.TextField(blank=True)
    challenges = models.TextField(blank=True)
    solutions_implemented = models.TextField(blank=True)
    results_outcomes = models.TextField(blank=True)
    learnings = models.TextField(blank=True)
    architecture_diagram = models.ImageField(
        upload_to=UniqueFilePath('projects/diagrams'),
        validators=[image_extension_validator, image_size_validator],
        blank=True,
        null=True,
    )
    api_overview = models.TextField(blank=True)
    tech_tags = models.JSONField(default=list, blank=True)
    is_featured = models.BooleanField(default=False, db_index=True)
    is_active = models.BooleanField(default=True, db_index=True)
    published_at = models.DateTimeField(blank=True, null=True, db_index=True)
    meta_title = models.CharField(max_length=160, blank=True)
    meta_description = models.CharField(max_length=320, blank=True)
    display_order = models.PositiveIntegerField(default=0, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = ProjectQuerySet.as_manager()

    class Meta:
        ordering = ['display_order', '-created_at']
        indexes = [
            models.Index(fields=['is_active', 'is_featured', 'display_order']),
            models.Index(fields=['category', 'is_active']),
        ]

    def __str__(self):
        return self.title

    @property
    def summary(self):
        return self.short_description

    @property
    def description(self):
        return self.detailed_description

    @property
    def cover(self):
        return self.project_image

    @property
    def live_url(self):
        return self.live_demo_url

    @property
    def is_published(self):
        return self.is_active

    @property
    def order(self):
        return self.display_order

    @property
    def category_obj(self):
        return {
            'slug': self.category,
            'name': self.get_category_display(),
        }

    @property
    def tech(self):
        skill_names = [s.name for s in self.technologies.all()]
        for tag in self.tech_tags or []:
            if tag not in skill_names:
                skill_names.append(tag)
        return skill_names

    @property
    def gallery(self):
        return self.gallery_images.all()

    def _generate_unique_slug(self):
        base_slug = slugify(self.title) or 'project'
        slug = base_slug
        counter = 1
        while Project.objects.filter(slug=slug).exclude(pk=self.pk).exists():
            slug = f'{base_slug}-{counter}'
            counter += 1
        return slug

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = self._generate_unique_slug()
        if self.is_active and not self.published_at:
            self.published_at = timezone.now()
        super().save(*args, **kwargs)


class ProjectGalleryImage(models.Model):
    """Additional gallery screenshot for a project."""

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='gallery_images',
    )
    image = models.ImageField(
        upload_to=UniqueFilePath('projects/gallery'),
        validators=[image_extension_validator, image_size_validator],
    )
    caption = models.CharField(max_length=200, blank=True)
    display_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['display_order', 'created_at']

    def __str__(self):
        return f'{self.project.title} — Gallery #{self.pk}'


class ProjectAPIEndpoint(models.Model):
    """Documented REST API endpoint for a portfolio project."""

    METHOD_CHOICES = [
        ('GET', 'GET'),
        ('POST', 'POST'),
        ('PUT', 'PUT'),
        ('PATCH', 'PATCH'),
        ('DELETE', 'DELETE'),
    ]

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='api_endpoints',
    )
    endpoint = models.CharField(max_length=250)
    method = models.CharField(max_length=10, choices=METHOD_CHOICES, default='GET')
    description = models.TextField()
    request_params = models.TextField(blank=True)
    example_request = models.TextField(blank=True)
    example_response = models.TextField(blank=True)
    auth_required = models.CharField(max_length=120, blank=True)
    status_codes = models.CharField(max_length=120, blank=True)
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['display_order', 'pk']

    def __str__(self):
        return f'{self.method} {self.endpoint}'


class ProjectCodeSnippet(models.Model):
    """Curated code snippet showcase for a portfolio project."""

    LANGUAGE_CHOICES = [
        ('python', 'Python'),
        ('django', 'Django'),
        ('sql', 'SQL'),
        ('javascript', 'JavaScript'),
        ('html', 'HTML'),
        ('css', 'CSS'),
    ]

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='code_snippets',
    )
    title = models.CharField(max_length=160)
    language = models.CharField(max_length=20, choices=LANGUAGE_CHOICES, default='python')
    code = models.TextField()
    explanation = models.TextField(blank=True)
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['display_order', 'pk']

    def __str__(self):
        return f'{self.title} ({self.get_language_display()})'


class Experience(models.Model):
    """Work experience record."""

    TYPE_FULL_TIME = 'full_time'
    TYPE_PART_TIME = 'part_time'
    TYPE_CONTRACT = 'contract'
    TYPE_INTERNSHIP = 'internship'
    TYPE_FREELANCE = 'freelance'

    EMPLOYMENT_TYPE_CHOICES = [
        (TYPE_FULL_TIME, 'Full-Time'),
        (TYPE_PART_TIME, 'Part-Time'),
        (TYPE_CONTRACT, 'Contract'),
        (TYPE_INTERNSHIP, 'Internship'),
        (TYPE_FREELANCE, 'Freelance'),
    ]

    job_title = models.CharField(max_length=150)
    company = models.CharField(max_length=150)
    location = models.CharField(max_length=150, blank=True)
    employment_type = models.CharField(
        max_length=20,
        choices=EMPLOYMENT_TYPE_CHOICES,
        default=TYPE_FULL_TIME,
    )
    start_date = models.DateField()
    end_date = models.DateField(blank=True, null=True)
    currently_working = models.BooleanField(default=False)
    summary = models.TextField(blank=True)
    responsibilities = models.TextField()
    achievements = models.JSONField(default=list, blank=True)
    technologies = models.ManyToManyField(
        Skill,
        related_name='experiences',
        blank=True,
    )
    projects_contributed = models.ManyToManyField(
        Project,
        related_name='contributing_experiences',
        blank=True,
    )
    display_order = models.PositiveIntegerField(default=0, db_index=True)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = ExperienceQuerySet.as_manager()

    class Meta:
        ordering = ['display_order', '-start_date']
        indexes = [
            models.Index(fields=['is_active', 'display_order']),
        ]

    def __str__(self):
        return f'{self.job_title} at {self.company}'

    @property
    def role(self):
        return self.job_title

    @property
    def is_current(self):
        return self.currently_working

    @property
    def responsibilities_list(self):
        return [line.strip() for line in (self.responsibilities or '').splitlines() if line.strip()]

    @property
    def technologies_list(self):
        return [t.name for t in self.technologies.all()]

    def clean(self):
        super().clean()
        if self.currently_working and self.end_date is not None:
            raise ValidationError(
                {'end_date': 'End date must be empty when currently working is checked.'}
            )
        if not self.currently_working and self.end_date is None:
            raise ValidationError(
                {'end_date': 'End date is required unless currently working is checked.'}
            )
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValidationError(
                {'end_date': 'End date cannot be earlier than start date.'}
            )


class Education(models.Model):
    """Academic education record."""

    degree = models.CharField(max_length=150)
    institution = models.CharField(max_length=200)
    specialization = models.CharField(max_length=150, blank=True)
    location = models.CharField(max_length=150, blank=True)
    start_year = models.PositiveIntegerField(
        validators=[MinValueValidator(1950), MaxValueValidator(2100)]
    )
    end_year = models.PositiveIntegerField(
        blank=True,
        null=True,
        validators=[MinValueValidator(1950), MaxValueValidator(2100)],
    )
    grade = models.CharField(max_length=50, blank=True)
    description = models.TextField(blank=True)
    achievements = models.JSONField(default=list, blank=True)
    coursework = models.JSONField(default=list, blank=True)
    display_order = models.PositiveIntegerField(default=0, db_index=True)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['display_order', '-start_year']
        verbose_name_plural = 'Education'

    def __str__(self):
        return f'{self.degree} — {self.institution}'

    @property
    def field(self):
        return self.specialization

    @property
    def summary(self):
        return self.description

    def clean(self):
        super().clean()
        if self.start_year and self.end_year and self.end_year < self.start_year:
            raise ValidationError(
                {'end_year': 'End year cannot be earlier than start year.'}
            )


class Certification(models.Model):
    """Professional certification record."""

    name = models.CharField(max_length=200)
    issuing_organization = models.CharField(max_length=200)
    issue_date = models.DateField()
    credential_id = models.CharField(max_length=120, blank=True)
    credential_url = models.URLField(blank=True)
    certificate_image = models.ImageField(
        upload_to=UniqueFilePath('certifications/images'),
        validators=[image_extension_validator, image_size_validator],
        blank=True,
        null=True,
    )
    description = models.TextField(blank=True)
    skills = models.ManyToManyField(
        Skill,
        related_name='certifications',
        blank=True,
    )
    display_order = models.PositiveIntegerField(default=0, db_index=True)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['display_order', '-issue_date']

    def __str__(self):
        return f'{self.name} ({self.issuing_organization})'

    @property
    def title(self):
        return self.name

    @property
    def issuer(self):
        return self.issuing_organization

    @property
    def image(self):
        return self.certificate_image


class Achievement(models.Model):
    """Award or notable achievement record."""

    title = models.CharField(max_length=200)
    description = models.TextField()
    date = models.DateField()
    icon = models.CharField(max_length=60, blank=True, default='trophy')
    image = models.ImageField(
        upload_to=UniqueFilePath('achievements/images'),
        validators=[image_extension_validator, image_size_validator],
        blank=True,
        null=True,
    )
    display_order = models.PositiveIntegerField(default=0, db_index=True)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['display_order', '-date']

    def __str__(self):
        return self.title


class ResumeVersion(models.Model):
    """Versioned resume PDF uploads managed in admin."""

    file = models.FileField(
        upload_to=UniqueFilePath('profile/resumes'),
        validators=[resume_extension_validator, resume_size_validator],
    )
    label = models.CharField(max_length=150, blank=True)
    is_active = models.BooleanField(default=True, db_index=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-uploaded_at']

    def __str__(self):
        return self.label or self.file_name

    @property
    def file_name(self):
        return os.path.basename(self.file.name) if self.file else ''

    @property
    def url(self):
        return self.file.url if self.file else ''

    @property
    def size_label(self):
        try:
            size = self.file.size
        except Exception:
            return ''
        if size < 1024:
            return f'{size} B'
        if size < 1024 * 1024:
            return f'{size / 1024:.0f} KB'
        return f'{size / (1024 * 1024):.1f} MB'


class TechnicalKnowledge(models.Model):
    """Curated technical knowledge topic for interview-ready showcase."""

    TOPIC_CHOICES = [
        ('python', 'Python Programming'),
        ('django', 'Django Development'),
        ('drf', 'Django REST Framework'),
        ('databases', 'Database Management'),
        ('rest_apis', 'REST APIs'),
        ('auth', 'Authentication & Security'),
        ('orm', 'Django ORM'),
        ('sql', 'SQL'),
        ('architecture', 'Backend Architecture'),
        ('testing', 'Testing'),
        ('git', 'Git & GitHub'),
    ]

    title = models.CharField(max_length=150, unique=True)
    slug = models.SlugField(max_length=170, unique=True, blank=True)
    topic = models.CharField(max_length=40, choices=TOPIC_CHOICES, default='django', db_index=True)
    summary = models.CharField(max_length=320)
    content = models.TextField()
    icon = models.CharField(max_length=60, blank=True, default='book-open')
    display_order = models.PositiveIntegerField(default=0, db_index=True)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = ActiveQuerySet.as_manager()

    class Meta:
        ordering = ['display_order', 'title']
        verbose_name_plural = 'Technical Knowledge'

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title) or 'topic'
        super().save(*args, **kwargs)
