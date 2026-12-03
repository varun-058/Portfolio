from django import forms
from django.contrib.auth.forms import AuthenticationForm

from .models import (
    Achievement,
    Certification,
    Education,
    Experience,
    Profile,
    Project,
    Skill,
)


class AdminLoginForm(AuthenticationForm):
    """Authentication form for admin panel login."""

    username = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={'autofocus': True, 'placeholder': 'Username'}),
    )
    password = forms.CharField(
        strip=False,
        widget=forms.PasswordInput(attrs={'placeholder': 'Password'}),
    )


class ProfileForm(forms.ModelForm):
    """Form for creating and updating developer profile."""

    class Meta:
        model = Profile
        fields = [
            'name',
            'professional_title',
            'profile_image',
            'short_introduction',
            'about_description',
            'email',
            'phone',
            'location',
            'linkedin_url',
            'github_url',
            'other_social_links',
            'resume_file',
            'is_active',
        ]


class SkillForm(forms.ModelForm):
    """Form for creating and updating skills."""

    class Meta:
        model = Skill
        fields = [
            'name',
            'category',
            'proficiency_level',
            'icon',
            'display_order',
            'is_featured',
            'is_active',
        ]


class ProjectForm(forms.ModelForm):
    """Form for creating and updating projects."""

    class Meta:
        model = Project
        fields = [
            'title',
            'slug',
            'short_description',
            'detailed_description',
            'project_image',
            'technologies',
            'github_url',
            'live_demo_url',
            'category',
            'role',
            'year',
            'status',
            'problem_statement',
            'proposed_solution',
            'implementation_responsibilities',
            'implementation_details',
            'challenges',
            'learnings',
            'is_featured',
            'is_active',
            'display_order',
        ]


class ExperienceForm(forms.ModelForm):
    """Form for creating and updating work experience."""

    class Meta:
        model = Experience
        fields = [
            'job_title',
            'company',
            'employment_type',
            'start_date',
            'end_date',
            'currently_working',
            'responsibilities',
            'technologies',
            'display_order',
            'is_active',
        ]
        widgets = {
            'start_date': forms.DateInput(attrs={'type': 'date'}),
            'end_date': forms.DateInput(attrs={'type': 'date'}),
        }


class EducationForm(forms.ModelForm):
    """Form for creating and updating education records."""

    class Meta:
        model = Education
        fields = [
            'degree',
            'institution',
            'specialization',
            'start_year',
            'end_year',
            'grade',
            'description',
            'display_order',
            'is_active',
        ]


class CertificationForm(forms.ModelForm):
    """Form for creating and updating certifications."""

    class Meta:
        model = Certification
        fields = [
            'name',
            'issuing_organization',
            'issue_date',
            'credential_id',
            'credential_url',
            'certificate_image',
            'display_order',
            'is_active',
        ]
        widgets = {
            'issue_date': forms.DateInput(attrs={'type': 'date'}),
        }


class AchievementForm(forms.ModelForm):
    """Form for creating and updating achievements."""

    class Meta:
        model = Achievement
        fields = [
            'title',
            'description',
            'date',
            'image',
            'display_order',
            'is_active',
        ]
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
        }
