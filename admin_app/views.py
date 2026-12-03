import logging

from django.contrib import messages
from django.contrib.auth import login as auth_login
from django.contrib.auth.views import LoginView, LogoutView
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.utils.text import slugify
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    TemplateView,
    UpdateView,
)

from .services import get_dashboard_analytics

from .forms import (
    AchievementForm,
    AdminLoginForm,
    CertificationForm,
    EducationForm,
    ExperienceForm,
    ProfileForm,
    ProjectForm,
    SkillForm,
)
from .mixins import StaffRequiredMixin
from .models import (
    Achievement,
    Certification,
    Education,
    Experience,
    Profile,
    Project,
    ProjectAPIEndpoint,
    ProjectCodeSnippet,
    ProjectGalleryImage,
    ResumeVersion,
    Skill,
    SkillCategory,
    TechnicalKnowledge,
)
from .validators import (
    validate_image_file,
    validate_resume_file,
)


logger = logging.getLogger(__name__)


def _split_csv(value):
    return [item.strip() for item in (value or '').split(',') if item.strip()]


def _split_lines(value):
    return [line.strip() for line in (value or '').splitlines() if line.strip()]


def _parse_bool(value, default=False):
    if value is None:
        return default
    return str(value).lower() in ('1', 'true', 'yes', 'on')


def _get_skill_category_options():
    """Return combined built-in and custom skill categories for dropdowns/filters."""
    options = [
        {'pk': slug, 'slug': slug, 'name': label, 'icon': Skill.CATEGORY_ICONS.get(slug, 'layers')}
        for slug, label in Skill.CATEGORY_CHOICES
    ]
    existing_slugs = {opt['slug'] for opt in options}
    for cat in SkillCategory.objects.all():
        if cat.slug not in existing_slugs:
            options.append({'pk': cat.slug, 'slug': cat.slug, 'name': cat.name, 'icon': cat.icon})
    return options


def _get_project_category_options():
    return [{'pk': slug, 'slug': slug, 'name': label} for slug, label in Project.CATEGORY_CHOICES]


class AdminLoginView(LoginView):
    """Secure login view for staff administrators."""

    template_name = 'admin_app/login.html'
    authentication_form = AdminLoginForm
    redirect_authenticated_user = True

    def form_valid(self, form):
        user = form.get_user()
        if not user.is_staff:
            form.add_error(
                None,
                'This account does not have administrator privileges.',
            )
            return self.form_invalid(form)
        auth_login(self.request, user)
        if not self.request.POST.get('remember'):
            self.request.session.set_expiry(0)
        messages.success(self.request, f'Welcome back, {user.get_username()}.')
        return super(LoginView, self).form_valid(form)

    def get_success_url(self):
        return self.get_redirect_url() or str(reverse_lazy('admin_app:dashboard'))


class AdminLogoutView(LogoutView):
    """Logout view for administrators (POST only)."""

    next_page = reverse_lazy('admin_app:login')

    def dispatch(self, request, *args, **kwargs):
        if request.method == 'POST' and request.user.is_authenticated:
            messages.info(request, 'You have been logged out.')
        return super().dispatch(request, *args, **kwargs)


class AdminDashboardView(StaffRequiredMixin, TemplateView):
    """Admin dashboard with portfolio statistics, charts, and completeness."""

    template_name = 'admin_app/dashboard.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(get_dashboard_analytics())
        return context


class BaseAdminListView(StaffRequiredMixin, ListView):
    """Reusable list view with search, status filtering, and modal delete handling."""

    template_name = 'admin_app/generic_list.html'
    context_object_name = 'items'
    paginate_by = 15
    search_fields = ()
    allowed_sorts = ('display_order', '-display_order', 'created_at', '-created_at', 'updated_at', '-updated_at')
    section_title = ''
    create_url_name = ''
    detail_url_name = ''
    update_url_name = ''
    delete_url_name = ''

    def get_queryset(self):
        queryset = super().get_queryset()
        q = self.request.GET.get('q', '').strip()
        if q and self.search_fields:
            query = Q()
            for field in self.search_fields:
                query |= Q(**{f'{field}__icontains': q})
            queryset = queryset.filter(query).distinct()

        status = self.request.GET.get('status', '').strip()
        if status == 'active':
            queryset = queryset.filter(is_active=True)
        elif status == 'inactive':
            queryset = queryset.filter(is_active=False)

        category = self.request.GET.get('category', '').strip()
        if category and hasattr(self.model, 'category'):
            queryset = queryset.filter(category=category)

        sort = self.request.GET.get('sort', '').strip()
        if sort and sort in self.allowed_sorts:
            queryset = queryset.order_by(sort)

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            {
                'section_title': self.section_title,
                'create_url_name': self.create_url_name,
                'detail_url_name': self.detail_url_name,
                'update_url_name': self.update_url_name,
                'delete_url_name': self.delete_url_name,
                'search_query': self.request.GET.get('q', '').strip(),
                'status_filter': self.request.GET.get('status', '').strip(),
                'category_filter': self.request.GET.get('category', '').strip(),
                'category_choices': getattr(self.model, 'CATEGORY_CHOICES', []),
            }
        )
        return context

    def _handle_delete(self, request):
        delete_id = request.POST.get('delete_id')
        if delete_id:
            obj = get_object_or_404(self.model, pk=delete_id)
            label = str(obj)
            obj.delete()
            logger.info('Admin %s deleted %s (%s)', request.user.username, self.model.__name__, label)
            messages.success(request, f'Deleted "{label}" successfully.')
        return redirect(request.path)

    def _handle_bulk_action(self, request):
        action = request.POST.get('action')
        selected_ids = [pk for pk in request.POST.getlist('selected_ids') if str(pk).isdigit()]
        if not selected_ids:
            messages.warning(request, 'No items selected for bulk action.')
            return redirect(request.path)

        qs = self.model.objects.filter(pk__in=selected_ids)
        if action == 'bulk_activate' and hasattr(self.model, 'is_active'):
            count = qs.update(is_active=True)
            messages.success(request, f'Activated {count} item(s).')
        elif action == 'bulk_deactivate' and hasattr(self.model, 'is_active'):
            count = qs.update(is_active=False)
            messages.success(request, f'Deactivated {count} item(s).')
        elif action == 'bulk_delete':
            count = qs.count()
            for obj in qs:
                obj.delete()
            messages.success(request, f'Deleted {count} item(s).')
        return redirect(request.path)


class BaseAdminDetailView(StaffRequiredMixin, DetailView):
    """Reusable detail view for admin records."""

    template_name = 'admin_app/generic_detail.html'
    context_object_name = 'item'
    section_title = ''
    list_url_name = ''
    update_url_name = ''
    delete_url_name = ''

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            {
                'section_title': self.section_title,
                'list_url_name': self.list_url_name,
                'update_url_name': self.update_url_name,
                'delete_url_name': self.delete_url_name,
            }
        )
        return context


class BaseAdminCreateView(StaffRequiredMixin, CreateView):
    """Reusable create view with flash messaging."""

    template_name = 'admin_app/generic_form.html'
    section_title = ''
    list_url_name = ''

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(
            self.request,
            f'{self.model._meta.verbose_name.title()} created successfully.',
        )
        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            {
                'section_title': self.section_title,
                'list_url_name': self.list_url_name,
                'is_create': True,
            }
        )
        return context


class BaseAdminUpdateView(StaffRequiredMixin, UpdateView):
    """Reusable update view with flash messaging."""

    template_name = 'admin_app/generic_form.html'
    section_title = ''
    list_url_name = ''

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(
            self.request,
            f'{self.model._meta.verbose_name.title()} updated successfully.',
        )
        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            {
                'section_title': self.section_title,
                'list_url_name': self.list_url_name,
                'is_create': False,
            }
        )
        return context


class BaseAdminDeleteView(StaffRequiredMixin, DeleteView):
    """Reusable delete view with confirmation and flash messaging."""

    template_name = 'admin_app/generic_confirm_delete.html'
    context_object_name = 'item'
    section_title = ''
    list_url_name = ''

    def form_valid(self, form):
        label = str(self.object)
        response = super().form_valid(form)
        messages.success(self.request, f'Deleted "{label}" successfully.')
        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            {
                'section_title': self.section_title,
                'list_url_name': self.list_url_name,
            }
        )
        return context


# --- Profile CRUD ---

class ProfileListView(BaseAdminListView):
    model = Profile
    template_name = 'admin_app/profile_list.html'
    context_object_name = 'profiles'
    search_fields = ('name', 'professional_title', 'email', 'location')
    section_title = 'Profiles'
    create_url_name = 'admin_app:profile_create'
    detail_url_name = 'admin_app:profile_detail'
    update_url_name = 'admin_app:profile_update'
    delete_url_name = 'admin_app:profile_delete'

    def post(self, request, *args, **kwargs):
        action = request.POST.get('action')
        if action == 'delete':
            return self._handle_delete(request)

        if action == 'save':
            object_id = request.POST.get('object_id')
            profile = get_object_or_404(Profile, pk=object_id) if object_id else Profile()
            profile.name = request.POST.get('full_name', '').strip()
            profile.professional_title = request.POST.get('headline', '').strip()
            profile.location = request.POST.get('location', '').strip()
            profile.availability = request.POST.get('availability', '').strip()
            profile.short_introduction = request.POST.get('short_intro', '').strip()
            profile.about_description = request.POST.get('about_intro', '').strip()
            profile.career_objective = request.POST.get('career_objective', '').strip()
            profile.roles = _split_csv(request.POST.get('roles', ''))
            if not profile.email:
                profile.email = request.POST.get('email', '').strip() or 'contact@example.com'

            photo = request.FILES.get('photo')
            if photo:
                try:
                    validate_image_file(photo)
                    profile.profile_image = photo
                except ValidationError as exc:
                    messages.error(request, '; '.join(exc.messages))
                    return redirect(request.path)

            try:
                profile.full_clean()
                profile.save()
                messages.success(request, 'Profile saved successfully.')
            except ValidationError as exc:
                messages.error(request, '; '.join(sum(exc.message_dict.values(), [])))
        return redirect(request.path)


class ProfileDetailView(BaseAdminDetailView):
    model = Profile
    section_title = 'Profile Details'
    list_url_name = 'admin_app:profiles'
    update_url_name = 'admin_app:profile_update'
    delete_url_name = 'admin_app:profile_delete'


class ProfileCreateView(BaseAdminCreateView):
    model = Profile
    form_class = ProfileForm
    section_title = 'Create Profile'
    list_url_name = 'admin_app:profiles'
    success_url = reverse_lazy('admin_app:profiles')


class ProfileUpdateView(BaseAdminUpdateView):
    model = Profile
    form_class = ProfileForm
    section_title = 'Edit Profile'
    list_url_name = 'admin_app:profiles'
    success_url = reverse_lazy('admin_app:profiles')


class ProfileDeleteView(BaseAdminDeleteView):
    model = Profile
    section_title = 'Delete Profile'
    list_url_name = 'admin_app:profiles'
    success_url = reverse_lazy('admin_app:profiles')


# --- Skill CRUD ---

class SkillListView(BaseAdminListView):
    model = Skill
    template_name = 'admin_app/skills_list.html'
    context_object_name = 'skills'
    search_fields = ('name', 'category')
    section_title = 'Skills'
    create_url_name = 'admin_app:skill_create'
    detail_url_name = 'admin_app:skill_detail'
    update_url_name = 'admin_app:skill_update'
    delete_url_name = 'admin_app:skill_delete'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = _get_skill_category_options()
        return context

    def post(self, request, *args, **kwargs):
        action = request.POST.get('action')
        if action == 'delete':
            return self._handle_delete(request)

        if action == 'save_category':
            cat_name = request.POST.get('name', '').strip()
            cat_icon = request.POST.get('icon', '').strip() or 'layers'
            if cat_name:
                slug = slugify(cat_name) or 'other'
                cat, created = SkillCategory.objects.get_or_create(
                    slug=slug,
                    defaults={'name': cat_name, 'icon': cat_icon},
                )
                if not created:
                    cat.name = cat_name
                    cat.icon = cat_icon
                    cat.save()
                messages.success(request, f'Category "{cat.name}" saved.')
            return redirect(request.path)

        if action in ('bulk_activate', 'bulk_deactivate', 'bulk_delete'):
            return self._handle_bulk_action(request)

        if action == 'save_skill':
            object_id = request.POST.get('object_id')
            skill = get_object_or_404(Skill, pk=object_id) if object_id else Skill()
            skill_name = request.POST.get('name', '').strip()
            duplicate = Skill.objects.filter(name__iexact=skill_name)
            if skill.pk:
                duplicate = duplicate.exclude(pk=skill.pk)
            if skill_name and duplicate.exists():
                messages.error(request, f'A skill named "{skill_name}" already exists.')
                return redirect(request.path)
            skill.name = skill_name
            skill.category = request.POST.get('category', '').strip() or Skill.CATEGORY_BACKEND
            try:
                skill.level = max(0, min(100, int(request.POST.get('level') or 70)))
            except ValueError:
                skill.level = 70
            try:
                skill.display_order = max(0, int(request.POST.get('order') or 0))
            except ValueError:
                skill.display_order = 0
            skill.icon = request.POST.get('icon', '').strip()
            skill.is_active = _parse_bool(request.POST.get('is_visible'), default=False)
            try:
                skill.full_clean()
                skill.save()
                messages.success(request, f'Skill "{skill.name}" saved successfully.')
            except ValidationError as exc:
                messages.error(request, '; '.join(sum(exc.message_dict.values(), [])))
        return redirect(request.path)


class SkillDetailView(BaseAdminDetailView):
    model = Skill
    section_title = 'Skill Details'
    list_url_name = 'admin_app:skills'
    update_url_name = 'admin_app:skill_update'
    delete_url_name = 'admin_app:skill_delete'


class SkillCreateView(BaseAdminCreateView):
    model = Skill
    form_class = SkillForm
    section_title = 'Create Skill'
    list_url_name = 'admin_app:skills'
    success_url = reverse_lazy('admin_app:skills')


class SkillUpdateView(BaseAdminUpdateView):
    model = Skill
    form_class = SkillForm
    section_title = 'Edit Skill'
    list_url_name = 'admin_app:skills'
    success_url = reverse_lazy('admin_app:skills')


class SkillDeleteView(BaseAdminDeleteView):
    model = Skill
    section_title = 'Delete Skill'
    list_url_name = 'admin_app:skills'
    success_url = reverse_lazy('admin_app:skills')


# --- Project CRUD ---

class ProjectListView(BaseAdminListView):
    model = Project
    template_name = 'admin_app/project_list.html'
    context_object_name = 'projects'
    queryset = Project.objects.prefetch_related('technologies')
    search_fields = ('title', 'short_description', 'technologies__name')
    section_title = 'Projects'
    create_url_name = 'admin_app:project_create'
    detail_url_name = 'admin_app:project_detail'
    update_url_name = 'admin_app:project_update'
    delete_url_name = 'admin_app:project_delete'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = _get_project_category_options()
        return context

    def post(self, request, *args, **kwargs):
        action = request.POST.get('action')
        if action == 'delete':
            return self._handle_delete(request)
        if action in ('bulk_activate', 'bulk_deactivate', 'bulk_delete'):
            return self._handle_bulk_action(request)
        return redirect(request.path)


class ProjectDetailView(BaseAdminDetailView):
    model = Project
    queryset = Project.objects.prefetch_related('technologies')
    section_title = 'Project Details'
    list_url_name = 'admin_app:projects'
    update_url_name = 'admin_app:project_update'
    delete_url_name = 'admin_app:project_delete'


def _save_project_from_frontend_post(request, project=None):
    """Handle both frontend project_form.html POST data and standard ProjectForm data."""
    if 'short_description' in request.POST:
        # Standard Django ProjectForm submission (e.g. from automated tests)
        return None

    is_create = project is None
    if is_create:
        project = Project()

    project.title = request.POST.get('title', '').strip()
    slug_val = request.POST.get('slug', '').strip()
    if slug_val:
        project.slug = slugify(slug_val)
    project.category = request.POST.get('category', '').strip() or Project.CATEGORY_WEB
    project.role = request.POST.get('role', '').strip()
    project.status = request.POST.get('status', '').strip()
    year_raw = request.POST.get('year', '').strip()
    project.year = int(year_raw) if year_raw.isdigit() else None
    project.short_description = request.POST.get('summary', '').strip()
    project.detailed_description = request.POST.get('description', '').strip() or project.short_description
    project.objectives = request.POST.get('objectives', '').strip()
    project.problem_statement = request.POST.get('problem_statement', '').strip()
    project.proposed_solution = request.POST.get('proposed_solution', '').strip()
    project.architecture_summary = request.POST.get('architecture_summary', '').strip()
    project.database_design = request.POST.get('database_design', '').strip()
    project.implementation_responsibilities = request.POST.get('implementation_responsibilities', '').strip()
    project.implementation_details = request.POST.get('implementation_details', '').strip()
    project.solutions_implemented = request.POST.get('solutions_implemented', '').strip()
    project.results_outcomes = request.POST.get('results_outcomes', '').strip()
    project.api_overview = request.POST.get('api_overview', '').strip()
    project.meta_title = request.POST.get('meta_title', '').strip()
    project.meta_description = request.POST.get('meta_description', '').strip()
    project.features = _split_lines(request.POST.get('features', ''))
    project.challenges = request.POST.get('challenges', '').strip()
    project.learnings = request.POST.get('learnings', '').strip()
    project.github_url = request.POST.get('github_url', '').strip()
    project.live_demo_url = request.POST.get('live_url', '').strip()
    project.is_active = _parse_bool(request.POST.get('is_published'), default=False)
    project.is_featured = _parse_bool(request.POST.get('is_featured'), default=False)
    try:
        project.display_order = max(0, int(request.POST.get('order') or 0))
    except ValueError:
        project.display_order = 0

    tech_list = _split_csv(request.POST.get('tech', ''))
    project.tech_tags = tech_list

    cover = request.FILES.get('cover')
    if cover:
        validate_image_file(cover)
        project.project_image = cover

    diagram = request.FILES.get('architecture_diagram')
    if diagram:
        validate_image_file(diagram)
        project.architecture_diagram = diagram

    gallery_files = request.FILES.getlist('gallery')
    for gf in gallery_files:
        validate_image_file(gf)

    project.full_clean()
    project.save()

    matched_skills = []
    for name in tech_list:
        skill = Skill.objects.filter(name__iexact=name).first()
        if skill:
            matched_skills.append(skill)
    project.technologies.set(matched_skills)

    for idx, gf in enumerate(gallery_files):
        ProjectGalleryImage.objects.create(
            project=project,
            image=gf,
            display_order=idx,
        )

    return project


class ProjectCreateView(BaseAdminCreateView):
    model = Project
    form_class = ProjectForm
    template_name = 'admin_app/project_form.html'
    section_title = 'Create Project'
    list_url_name = 'admin_app:projects'
    success_url = reverse_lazy('admin_app:projects')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = _get_project_category_options()
        context['project'] = None
        return context

    def post(self, request, *args, **kwargs):
        if 'short_description' in request.POST:
            return super().post(request, *args, **kwargs)
        try:
            _save_project_from_frontend_post(request)
            messages.success(request, 'Project created successfully.')
            return redirect(self.success_url)
        except ValidationError as exc:
            messages.error(request, '; '.join(exc.messages if hasattr(exc, 'messages') else [str(exc)]))
            self.object = None
            return self.render_to_response(self.get_context_data())


class ProjectUpdateView(BaseAdminUpdateView):
    model = Project
    form_class = ProjectForm
    template_name = 'admin_app/project_form.html'
    section_title = 'Edit Project'
    list_url_name = 'admin_app:projects'
    success_url = reverse_lazy('admin_app:projects')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = _get_project_category_options()
        context['project'] = self.object
        return context

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        action = request.POST.get('action')
        if action == 'add_endpoint':
            endpoint_path = request.POST.get('endpoint', '').strip()
            description = request.POST.get('description', '').strip()
            if endpoint_path and description:
                ProjectAPIEndpoint.objects.create(
                    project=self.object,
                    endpoint=endpoint_path,
                    method=request.POST.get('method', 'GET').strip() or 'GET',
                    description=description,
                    request_params=request.POST.get('request_params', '').strip(),
                    example_request=request.POST.get('example_request', '').strip(),
                    example_response=request.POST.get('example_response', '').strip(),
                    auth_required=request.POST.get('auth_required', '').strip(),
                    status_codes=request.POST.get('status_codes', '').strip(),
                )
                messages.success(request, f'Added API endpoint "{endpoint_path}".')
            else:
                messages.error(request, 'Endpoint path and description are required.')
            return redirect('admin_app:project_edit', pk=self.object.pk)

        if action == 'delete_endpoint':
            ep = get_object_or_404(ProjectAPIEndpoint, pk=request.POST.get('endpoint_id'), project=self.object)
            ep.delete()
            messages.success(request, 'Removed API endpoint.')
            return redirect('admin_app:project_edit', pk=self.object.pk)

        if action == 'add_snippet':
            title = request.POST.get('snippet_title', '').strip()
            code = request.POST.get('snippet_code', '')
            if title and code.strip():
                ProjectCodeSnippet.objects.create(
                    project=self.object,
                    title=title,
                    language=request.POST.get('snippet_language', 'python').strip() or 'python',
                    code=code,
                    explanation=request.POST.get('snippet_explanation', '').strip(),
                )
                messages.success(request, f'Added code snippet "{title}".')
            else:
                messages.error(request, 'Snippet title and code are required.')
            return redirect('admin_app:project_edit', pk=self.object.pk)

        if action == 'delete_snippet':
            sn = get_object_or_404(ProjectCodeSnippet, pk=request.POST.get('snippet_id'), project=self.object)
            sn.delete()
            messages.success(request, 'Removed code snippet.')
            return redirect('admin_app:project_edit', pk=self.object.pk)

        if 'short_description' in request.POST:
            return super().post(request, *args, **kwargs)
        try:
            _save_project_from_frontend_post(request, project=self.object)
            messages.success(request, 'Project updated successfully.')
            return redirect(self.success_url)
        except ValidationError as exc:
            messages.error(request, '; '.join(exc.messages if hasattr(exc, 'messages') else [str(exc)]))
            return self.render_to_response(self.get_context_data())


class ProjectDeleteView(BaseAdminDeleteView):
    model = Project
    section_title = 'Delete Project'
    list_url_name = 'admin_app:projects'
    success_url = reverse_lazy('admin_app:projects')


# --- Experience CRUD ---

class ExperienceListView(BaseAdminListView):
    model = Experience
    template_name = 'admin_app/experience_list.html'
    context_object_name = 'experiences'
    queryset = Experience.objects.prefetch_related('technologies')
    search_fields = ('job_title', 'company', 'responsibilities')
    section_title = 'Experience'
    create_url_name = 'admin_app:experience_create'
    detail_url_name = 'admin_app:experience_detail'
    update_url_name = 'admin_app:experience_update'
    delete_url_name = 'admin_app:experience_delete'

    def post(self, request, *args, **kwargs):
        action = request.POST.get('action')
        if action == 'delete':
            return self._handle_delete(request)

        if action == 'save':
            object_id = request.POST.get('object_id')
            exp = get_object_or_404(Experience, pk=object_id) if object_id else Experience()
            exp.job_title = request.POST.get('role', '').strip()
            exp.company = request.POST.get('company', '').strip()
            exp.location = request.POST.get('location', '').strip()
            exp.start_date = request.POST.get('start_date') or None
            exp.currently_working = _parse_bool(request.POST.get('is_current'), default=False)
            exp.end_date = None if exp.currently_working else (request.POST.get('end_date') or None)
            exp.summary = request.POST.get('summary', '').strip()
            exp.responsibilities = request.POST.get('responsibilities', '').strip()
            exp.achievements = _split_lines(request.POST.get('achievements', ''))
            try:
                exp.full_clean()
                exp.save()
                tech_names = _split_csv(request.POST.get('technologies', ''))
                matched = []
                for tname in tech_names:
                    sk, _ = Skill.objects.get_or_create(
                        name=tname,
                        defaults={'category': Skill.CATEGORY_OTHER, 'is_active': True},
                    )
                    matched.append(sk)
                exp.technologies.set(matched)
                messages.success(request, 'Experience saved successfully.')
            except ValidationError as exc:
                messages.error(request, '; '.join(sum(exc.message_dict.values(), [])))
        return redirect(request.path)


class ExperienceDetailView(BaseAdminDetailView):
    model = Experience
    queryset = Experience.objects.prefetch_related('technologies')
    section_title = 'Experience Details'
    list_url_name = 'admin_app:experience'
    update_url_name = 'admin_app:experience_update'
    delete_url_name = 'admin_app:experience_delete'


class ExperienceCreateView(BaseAdminCreateView):
    model = Experience
    form_class = ExperienceForm
    section_title = 'Create Experience'
    list_url_name = 'admin_app:experience'
    success_url = reverse_lazy('admin_app:experience')


class ExperienceUpdateView(BaseAdminUpdateView):
    model = Experience
    form_class = ExperienceForm
    section_title = 'Edit Experience'
    list_url_name = 'admin_app:experience'
    success_url = reverse_lazy('admin_app:experience')


class ExperienceDeleteView(BaseAdminDeleteView):
    model = Experience
    section_title = 'Delete Experience'
    list_url_name = 'admin_app:experience'
    success_url = reverse_lazy('admin_app:experience')


# --- Education CRUD ---

class EducationListView(BaseAdminListView):
    model = Education
    template_name = 'admin_app/education_list.html'
    context_object_name = 'educations'
    search_fields = ('degree', 'institution', 'specialization')
    section_title = 'Education'
    create_url_name = 'admin_app:education_create'
    detail_url_name = 'admin_app:education_detail'
    update_url_name = 'admin_app:education_update'
    delete_url_name = 'admin_app:education_delete'

    def post(self, request, *args, **kwargs):
        action = request.POST.get('action')
        if action == 'delete':
            return self._handle_delete(request)

        if action == 'save':
            object_id = request.POST.get('object_id')
            edu = get_object_or_404(Education, pk=object_id) if object_id else Education()
            edu.degree = request.POST.get('degree', '').strip()
            edu.specialization = request.POST.get('field', '').strip()
            edu.institution = request.POST.get('institution', '').strip()
            edu.location = request.POST.get('location', '').strip()
            start_raw = request.POST.get('start_year', '').strip()
            end_raw = request.POST.get('end_year', '').strip()
            edu.start_year = int(start_raw) if start_raw.isdigit() else None
            edu.end_year = int(end_raw) if end_raw.isdigit() else None
            edu.grade = request.POST.get('grade', '').strip()
            edu.description = request.POST.get('summary', '').strip()
            edu.achievements = _split_lines(request.POST.get('achievements', ''))
            edu.coursework = _split_csv(request.POST.get('coursework', ''))
            try:
                edu.full_clean()
                edu.save()
                messages.success(request, 'Education saved successfully.')
            except ValidationError as exc:
                messages.error(request, '; '.join(sum(exc.message_dict.values(), [])))
        return redirect(request.path)


class EducationDetailView(BaseAdminDetailView):
    model = Education
    section_title = 'Education Details'
    list_url_name = 'admin_app:education'
    update_url_name = 'admin_app:education_update'
    delete_url_name = 'admin_app:education_delete'


class EducationCreateView(BaseAdminCreateView):
    model = Education
    form_class = EducationForm
    section_title = 'Create Education'
    list_url_name = 'admin_app:education'
    success_url = reverse_lazy('admin_app:education')


class EducationUpdateView(BaseAdminUpdateView):
    model = Education
    form_class = EducationForm
    section_title = 'Edit Education'
    list_url_name = 'admin_app:education'
    success_url = reverse_lazy('admin_app:education')


class EducationDeleteView(BaseAdminDeleteView):
    model = Education
    section_title = 'Delete Education'
    list_url_name = 'admin_app:education'
    success_url = reverse_lazy('admin_app:education')


# --- Certification CRUD ---

class CertificationListView(BaseAdminListView):
    model = Certification
    template_name = 'admin_app/certification_list.html'
    context_object_name = 'certifications'
    search_fields = ('name', 'issuing_organization', 'credential_id')
    section_title = 'Certifications'
    create_url_name = 'admin_app:certification_create'
    detail_url_name = 'admin_app:certification_detail'
    update_url_name = 'admin_app:certification_update'
    delete_url_name = 'admin_app:certification_delete'

    def post(self, request, *args, **kwargs):
        action = request.POST.get('action')
        if action == 'delete':
            return self._handle_delete(request)

        if action == 'save':
            object_id = request.POST.get('object_id')
            cert = get_object_or_404(Certification, pk=object_id) if object_id else Certification()
            cert.name = request.POST.get('title', '').strip()
            cert.issuing_organization = request.POST.get('issuer', '').strip()
            cert.issue_date = request.POST.get('issue_date') or None
            cert.credential_id = request.POST.get('credential_id', '').strip()
            cert.credential_url = request.POST.get('credential_url', '').strip()
            image = request.FILES.get('image')
            if image:
                try:
                    validate_image_file(image)
                    cert.certificate_image = image
                except ValidationError as exc:
                    messages.error(request, '; '.join(exc.messages))
                    return redirect(request.path)
            try:
                cert.full_clean()
                cert.save()
                messages.success(request, 'Certification saved successfully.')
            except ValidationError as exc:
                messages.error(request, '; '.join(sum(exc.message_dict.values(), [])))
        return redirect(request.path)


class CertificationDetailView(BaseAdminDetailView):
    model = Certification
    section_title = 'Certification Details'
    list_url_name = 'admin_app:certifications'
    update_url_name = 'admin_app:certification_update'
    delete_url_name = 'admin_app:certification_delete'


class CertificationCreateView(BaseAdminCreateView):
    model = Certification
    form_class = CertificationForm
    section_title = 'Create Certification'
    list_url_name = 'admin_app:certifications'
    success_url = reverse_lazy('admin_app:certifications')


class CertificationUpdateView(BaseAdminUpdateView):
    model = Certification
    form_class = CertificationForm
    section_title = 'Edit Certification'
    list_url_name = 'admin_app:certifications'
    success_url = reverse_lazy('admin_app:certifications')


class CertificationDeleteView(BaseAdminDeleteView):
    model = Certification
    section_title = 'Delete Certification'
    list_url_name = 'admin_app:certifications'
    success_url = reverse_lazy('admin_app:certifications')


# --- Achievement CRUD ---

class AchievementListView(BaseAdminListView):
    model = Achievement
    template_name = 'admin_app/achievement_list.html'
    context_object_name = 'achievements'
    search_fields = ('title', 'description')
    section_title = 'Achievements'
    create_url_name = 'admin_app:achievement_create'
    detail_url_name = 'admin_app:achievement_detail'
    update_url_name = 'admin_app:achievement_update'
    delete_url_name = 'admin_app:achievement_delete'

    def post(self, request, *args, **kwargs):
        action = request.POST.get('action')
        if action == 'delete':
            return self._handle_delete(request)

        if action == 'save':
            object_id = request.POST.get('object_id')
            ach = get_object_or_404(Achievement, pk=object_id) if object_id else Achievement()
            ach.title = request.POST.get('title', '').strip()
            ach.date = request.POST.get('date') or None
            ach.icon = request.POST.get('icon', '').strip() or 'trophy'
            ach.description = request.POST.get('description', '').strip()
            try:
                ach.full_clean()
                ach.save()
                messages.success(request, 'Achievement saved successfully.')
            except ValidationError as exc:
                messages.error(request, '; '.join(sum(exc.message_dict.values(), [])))
        return redirect(request.path)


class AchievementDetailView(BaseAdminDetailView):
    model = Achievement
    section_title = 'Achievement Details'
    list_url_name = 'admin_app:achievements'
    update_url_name = 'admin_app:achievement_update'
    delete_url_name = 'admin_app:achievement_delete'


class AchievementCreateView(BaseAdminCreateView):
    model = Achievement
    form_class = AchievementForm
    section_title = 'Create Achievement'
    list_url_name = 'admin_app:achievements'
    success_url = reverse_lazy('admin_app:achievements')


class AchievementUpdateView(BaseAdminUpdateView):
    model = Achievement
    form_class = AchievementForm
    section_title = 'Edit Achievement'
    list_url_name = 'admin_app:achievements'
    success_url = reverse_lazy('admin_app:achievements')


class AchievementDeleteView(BaseAdminDeleteView):
    model = Achievement
    section_title = 'Delete Achievement'
    list_url_name = 'admin_app:achievements'
    success_url = reverse_lazy('admin_app:achievements')


# --- Resume Management ---

class AdminResumeView(StaffRequiredMixin, TemplateView):
    """Manage versioned resume PDFs and active resume selection."""

    template_name = 'admin_app/resume.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        versions = ResumeVersion.objects.all()
        active_version = versions.filter(is_active=True).first()
        context['resume'] = active_version
        context['resume_versions'] = versions
        return context

    def post(self, request, *args, **kwargs):
        action = request.POST.get('action')

        if action == 'upload':
            uploaded = request.FILES.get('file')
            if not uploaded:
                messages.error(request, 'Please select a PDF file to upload.')
                return redirect(request.path)
            try:
                validate_resume_file(uploaded)
            except ValidationError as exc:
                messages.error(request, '; '.join(exc.messages))
                return redirect(request.path)

            make_active = _parse_bool(request.POST.get('make_active'), default=False)
            if make_active:
                ResumeVersion.objects.filter(is_active=True).update(is_active=False)

            version = ResumeVersion.objects.create(
                file=uploaded,
                label=request.POST.get('label', '').strip(),
                is_active=make_active,
            )
            if make_active:
                profile = Profile.objects.filter(is_active=True).order_by('-updated_at').first()
                if profile:
                    profile.resume_file = version.file
                    profile.save(update_fields=['resume_file', 'updated_at'])
            messages.success(request, 'Résumé uploaded successfully.')

        elif action == 'activate':
            version = get_object_or_404(ResumeVersion, pk=request.POST.get('version_id'))
            ResumeVersion.objects.filter(is_active=True).update(is_active=False)
            version.is_active = True
            version.save(update_fields=['is_active'])
            profile = Profile.objects.filter(is_active=True).order_by('-updated_at').first()
            if profile:
                profile.resume_file = version.file
                profile.save(update_fields=['resume_file', 'updated_at'])
            messages.success(request, f'Activated "{version.file_name}".')

        elif action == 'delete':
            version = get_object_or_404(ResumeVersion, pk=request.POST.get('delete_id'))
            if version.file:
                version.file.delete(save=False)
            version.delete()
            messages.success(request, 'Résumé version deleted.')

        return redirect(request.path)


# --- Contact Info ---

class AdminContactInfoView(StaffRequiredMixin, TemplateView):
    """Edit contact details and social links on the active profile."""

    template_name = 'admin_app/contact_info.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['profile'] = Profile.objects.filter(is_active=True).order_by('-updated_at').first()
        return context

    def post(self, request, *args, **kwargs):
        profile = Profile.objects.filter(is_active=True).order_by('-updated_at').first()
        if not profile:
            profile = Profile(
                name='Portfolio Owner',
                professional_title='Developer',
                short_introduction='Building dependable software.',
                about_description='Building dependable software.',
                location='Remote',
                is_active=True,
            )
        profile.email = request.POST.get('email', '').strip()
        profile.phone = request.POST.get('phone', '').strip()
        profile.location = request.POST.get('location', '').strip()
        profile.availability = request.POST.get('availability', '').strip()
        profile.linkedin_url = request.POST.get('linkedin_url', '').strip()
        profile.github_url = request.POST.get('github_url', '').strip()
        try:
            profile.full_clean()
            profile.save()
            messages.success(request, 'Contact information updated.')
        except ValidationError as exc:
            messages.error(request, '; '.join(sum(exc.message_dict.values(), [])))
        return redirect(request.path)


# --- Technical Knowledge CRUD ---

class KnowledgeListView(BaseAdminListView):
    """Manage technical knowledge showcase topics."""

    model = TechnicalKnowledge
    template_name = 'admin_app/knowledge_list.html'
    context_object_name = 'topics'
    search_fields = ('title', 'topic', 'summary', 'content')
    section_title = 'Technical Knowledge'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['topic_choices'] = TechnicalKnowledge.TOPIC_CHOICES
        return context

    def post(self, request, *args, **kwargs):
        action = request.POST.get('action')
        if action == 'delete':
            return self._handle_delete(request)
        if action in ('bulk_activate', 'bulk_deactivate', 'bulk_delete'):
            return self._handle_bulk_action(request)

        if action == 'save':
            object_id = request.POST.get('object_id')
            item = get_object_or_404(TechnicalKnowledge, pk=object_id) if object_id else TechnicalKnowledge()
            item.title = request.POST.get('title', '').strip()
            item.topic = request.POST.get('topic', 'django').strip() or 'django'
            item.summary = request.POST.get('summary', '').strip()
            item.content = request.POST.get('content', '').strip()
            item.icon = request.POST.get('icon', '').strip() or 'book-open'
            item.is_active = _parse_bool(request.POST.get('is_active'), default=True)
            try:
                item.full_clean()
                item.save()
                messages.success(request, f'Topic "{item.title}" saved.')
            except ValidationError as exc:
                messages.error(request, '; '.join(sum(exc.message_dict.values(), [])))
        return redirect(request.path)
