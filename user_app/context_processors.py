from admin_app.models import ResumeVersion
from admin_app.services import get_active_profile


def portfolio_context(request):
    """Provide the active developer profile and resume availability to every template."""
    profile = get_active_profile()
    has_resume = bool(
        (profile and profile.resume_file)
        or ResumeVersion.objects.filter(is_active=True).exists()
    )
    return {'profile': profile, 'has_resume': has_resume}
