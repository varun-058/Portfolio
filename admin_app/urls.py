from django.urls import path

from . import views

app_name = 'admin_app'

urlpatterns = [
    path('login/', views.AdminLoginView.as_view(), name='login'),
    path('logout/', views.AdminLogoutView.as_view(), name='logout'),
    path('', views.AdminDashboardView.as_view(), name='dashboard'),

    # Profile CRUD
    path('profiles/', views.ProfileListView.as_view(), name='profiles'),
    path('profile/', views.ProfileListView.as_view(), name='profile_list'),
    path('profiles/create/', views.ProfileCreateView.as_view(), name='profile_create'),
    path('profiles/<int:pk>/', views.ProfileDetailView.as_view(), name='profile_detail'),
    path('profiles/<int:pk>/edit/', views.ProfileUpdateView.as_view(), name='profile_update'),
    path('profiles/<int:pk>/delete/', views.ProfileDeleteView.as_view(), name='profile_delete'),

    # Skill CRUD
    path('skills/', views.SkillListView.as_view(), name='skills'),
    path('skills/manage/', views.SkillListView.as_view(), name='skills_list'),
    path('skills/create/', views.SkillCreateView.as_view(), name='skill_create'),
    path('skills/<int:pk>/', views.SkillDetailView.as_view(), name='skill_detail'),
    path('skills/<int:pk>/edit/', views.SkillUpdateView.as_view(), name='skill_update'),
    path('skills/<int:pk>/delete/', views.SkillDeleteView.as_view(), name='skill_delete'),

    # Project CRUD
    path('projects/', views.ProjectListView.as_view(), name='projects'),
    path('projects/manage/', views.ProjectListView.as_view(), name='project_list'),
    path('projects/create/', views.ProjectCreateView.as_view(), name='project_create'),
    path('projects/<int:pk>/', views.ProjectDetailView.as_view(), name='project_detail'),
    path('projects/<int:pk>/edit/', views.ProjectUpdateView.as_view(), name='project_update'),
    path('projects/<int:pk>/update/', views.ProjectUpdateView.as_view(), name='project_edit'),
    path('projects/<int:pk>/delete/', views.ProjectDeleteView.as_view(), name='project_delete'),

    # Experience CRUD
    path('experience/', views.ExperienceListView.as_view(), name='experience'),
    path('experience/manage/', views.ExperienceListView.as_view(), name='experience_list'),
    path('experience/create/', views.ExperienceCreateView.as_view(), name='experience_create'),
    path('experience/<int:pk>/', views.ExperienceDetailView.as_view(), name='experience_detail'),
    path('experience/<int:pk>/edit/', views.ExperienceUpdateView.as_view(), name='experience_update'),
    path('experience/<int:pk>/delete/', views.ExperienceDeleteView.as_view(), name='experience_delete'),

    # Education CRUD
    path('education/', views.EducationListView.as_view(), name='education'),
    path('education/manage/', views.EducationListView.as_view(), name='education_list'),
    path('education/create/', views.EducationCreateView.as_view(), name='education_create'),
    path('education/<int:pk>/', views.EducationDetailView.as_view(), name='education_detail'),
    path('education/<int:pk>/edit/', views.EducationUpdateView.as_view(), name='education_update'),
    path('education/<int:pk>/delete/', views.EducationDeleteView.as_view(), name='education_delete'),

    # Certification CRUD
    path('certifications/', views.CertificationListView.as_view(), name='certifications'),
    path('certifications/manage/', views.CertificationListView.as_view(), name='certification_list'),
    path('certifications/create/', views.CertificationCreateView.as_view(), name='certification_create'),
    path('certifications/<int:pk>/', views.CertificationDetailView.as_view(), name='certification_detail'),
    path('certifications/<int:pk>/edit/', views.CertificationUpdateView.as_view(), name='certification_update'),
    path('certifications/<int:pk>/delete/', views.CertificationDeleteView.as_view(), name='certification_delete'),

    # Achievement CRUD
    path('achievements/', views.AchievementListView.as_view(), name='achievements'),
    path('achievements/manage/', views.AchievementListView.as_view(), name='achievement_list'),
    path('achievements/create/', views.AchievementCreateView.as_view(), name='achievement_create'),
    path('achievements/<int:pk>/', views.AchievementDetailView.as_view(), name='achievement_detail'),
    path('achievements/<int:pk>/edit/', views.AchievementUpdateView.as_view(), name='achievement_update'),
    path('achievements/<int:pk>/delete/', views.AchievementDeleteView.as_view(), name='achievement_delete'),

    # Knowledge Showcase
    path('knowledge/', views.KnowledgeListView.as_view(), name='knowledge_list'),

    # Resume & Contact info
    path('resume/', views.AdminResumeView.as_view(), name='resume'),
    path('contact-info/', views.AdminContactInfoView.as_view(), name='contact_info'),
]
