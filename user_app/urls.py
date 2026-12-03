from django.urls import path

from . import views

app_name = 'user_app'

urlpatterns = [
    path('', views.HomeView.as_view(), name='home'),
    path('about/', views.AboutView.as_view(), name='about'),
    path('skills/', views.SkillListView.as_view(), name='skills'),
    path('projects/', views.ProjectListView.as_view(), name='projects'),
    path('projects/<slug:slug>/', views.ProjectDetailView.as_view(), name='project_detail'),
    path('experience/', views.ExperienceListView.as_view(), name='experience'),
    path('education/', views.EducationListView.as_view(), name='education'),
    path('certifications/', views.CertificationListView.as_view(), name='certifications'),
    path('achievements/', views.AchievementListView.as_view(), name='achievements'),
    path('contact/', views.ContactView.as_view(), name='contact'),
    path(
        'resume/view/',
        views.ResumeFileView.as_view(as_attachment=False),
        name='resume_view',
    ),
    path(
        'resume/download/',
        views.ResumeFileView.as_view(as_attachment=True),
        name='resume_download',
    ),
    path('sitemap.xml', views.SitemapView.as_view(), name='sitemap'),
    path('robots.txt', views.RobotsTxtView.as_view(), name='robots'),
]
