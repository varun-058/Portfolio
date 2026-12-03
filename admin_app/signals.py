from django.core.cache import cache
from django.core.files.storage import default_storage
from django.db.models.signals import post_delete, post_save, pre_save
from django.dispatch import receiver

from .models import (
    Achievement,
    Certification,
    Profile,
    Project,
    ProjectGalleryImage,
    ResumeVersion,
)


def _delete_file_from_storage(file_field):
    """Safely remove a file from storage if it exists."""
    if file_field and file_field.name:
        if default_storage.exists(file_field.name):
            default_storage.delete(file_field.name)


def _cleanup_replaced_file(sender, instance, field_names):
    """Delete old files when an existing instance replaces them, unless still referenced."""
    if not instance.pk:
        return
    try:
        previous = sender.objects.get(pk=instance.pk)
    except sender.DoesNotExist:
        return

    for field_name in field_names:
        old_file = getattr(previous, field_name)
        new_file = getattr(instance, field_name)
        if old_file and old_file.name and (not new_file or old_file.name != new_file.name):
            if field_name == 'resume_file' and ResumeVersion.objects.filter(file=old_file.name).exists():
                continue
            _delete_file_from_storage(old_file)


@receiver(pre_save, sender=Profile)
def profile_pre_save(sender, instance, **kwargs):
    _cleanup_replaced_file(sender, instance, ('profile_image', 'resume_file'))


@receiver(post_delete, sender=Profile)
def profile_post_delete(sender, instance, **kwargs):
    _delete_file_from_storage(instance.profile_image)
    if instance.resume_file and not ResumeVersion.objects.filter(file=instance.resume_file.name).exists():
        _delete_file_from_storage(instance.resume_file)


@receiver(pre_save, sender=Project)
def project_pre_save(sender, instance, **kwargs):
    _cleanup_replaced_file(sender, instance, ('project_image', 'architecture_diagram'))


@receiver(post_delete, sender=Project)
def project_post_delete(sender, instance, **kwargs):
    _delete_file_from_storage(instance.project_image)
    _delete_file_from_storage(instance.architecture_diagram)


@receiver(pre_save, sender=Certification)
def certification_pre_save(sender, instance, **kwargs):
    _cleanup_replaced_file(sender, instance, ('certificate_image',))


@receiver(post_delete, sender=Certification)
def certification_post_delete(sender, instance, **kwargs):
    _delete_file_from_storage(instance.certificate_image)


@receiver(pre_save, sender=Achievement)
def achievement_pre_save(sender, instance, **kwargs):
    _cleanup_replaced_file(sender, instance, ('image',))


@receiver(post_delete, sender=Achievement)
def achievement_post_delete(sender, instance, **kwargs):
    _delete_file_from_storage(instance.image)


@receiver(pre_save, sender=ProjectGalleryImage)
def project_gallery_pre_save(sender, instance, **kwargs):
    _cleanup_replaced_file(sender, instance, ('image',))


@receiver(post_delete, sender=ProjectGalleryImage)
def project_gallery_post_delete(sender, instance, **kwargs):
    _delete_file_from_storage(instance.image)


@receiver(pre_save, sender=ResumeVersion)
def resume_version_pre_save(sender, instance, **kwargs):
    _cleanup_replaced_file(sender, instance, ('file',))


@receiver(post_delete, sender=ResumeVersion)
def resume_version_post_delete(sender, instance, **kwargs):
    if instance.file and not Profile.objects.filter(resume_file=instance.file.name).exists():
        _delete_file_from_storage(instance.file)
    cache.delete('pf:active_profile')


@receiver(post_save, sender=Profile)
@receiver(post_delete, sender=Profile)
@receiver(post_save, sender=ResumeVersion)
def invalidate_profile_cache_signal(sender, instance, **kwargs):
    cache.delete('pf:active_profile')
