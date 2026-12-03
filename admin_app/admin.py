from django.contrib import admin

from .models import (
    Achievement,
    Certification,
    Education,
    Experience,
    Profile,
    Project,
    Skill,
)

admin.site.register(Profile)
admin.site.register(Skill)
admin.site.register(Project)
admin.site.register(Experience)
admin.site.register(Education)
admin.site.register(Certification)
admin.site.register(Achievement)
