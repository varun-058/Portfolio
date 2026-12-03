import os
import uuid
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.utils.deconstruct import deconstructible


ALLOWED_IMAGE_EXTENSIONS = ['jpg', 'jpeg', 'png', 'webp']
ALLOWED_RESUME_EXTENSIONS = ['pdf', 'doc', 'docx']
MAX_IMAGE_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB
MAX_RESUME_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB


@deconstructible
class FileSizeValidator:
    """Validate that an uploaded file does not exceed max_bytes."""

    def __init__(self, max_bytes):
        self.max_bytes = max_bytes

    def __call__(self, value):
        if value and getattr(value, 'size', None) is not None:
            if value.size > self.max_bytes:
                max_mb = self.max_bytes / (1024 * 1024)
                raise ValidationError(
                    f'File size must not exceed {max_mb:.1f} MB.'
                )

    def __eq__(self, other):
        return isinstance(other, FileSizeValidator) and self.max_bytes == other.max_bytes


@deconstructible
class UniqueFilePath:
    """Generate a unique UUID-based upload path inside a subdirectory."""

    def __init__(self, subdir):
        self.subdir = subdir

    def __call__(self, instance, filename):
        _, ext = os.path.splitext(filename)
        ext = ext.lower()
        unique_name = f'{uuid.uuid4().hex}{ext}'
        return os.path.join(self.subdir, unique_name)

    def __eq__(self, other):
        return isinstance(other, UniqueFilePath) and self.subdir == other.subdir


image_extension_validator = FileExtensionValidator(
    allowed_extensions=ALLOWED_IMAGE_EXTENSIONS,
    message='Unsupported image format. Allowed formats: JPG, JPEG, PNG, WEBP.',
)
image_size_validator = FileSizeValidator(MAX_IMAGE_SIZE_BYTES)

resume_extension_validator = FileExtensionValidator(
    allowed_extensions=ALLOWED_RESUME_EXTENSIONS,
    message='Unsupported document format. Allowed formats: PDF, DOC, DOCX.',
)
resume_size_validator = FileSizeValidator(MAX_RESUME_SIZE_BYTES)


MAX_IMAGE_WIDTH = 6000
MAX_IMAGE_HEIGHT = 6000


def validate_image_file(uploaded_file):
    """Validate extension, size, dimensions, and actual image header via Pillow."""
    image_extension_validator(uploaded_file)
    image_size_validator(uploaded_file)
    try:
        from PIL import Image

        pos = uploaded_file.tell() if hasattr(uploaded_file, 'tell') else 0
        with Image.open(uploaded_file) as img:
            width, height = img.size
            if width > MAX_IMAGE_WIDTH or height > MAX_IMAGE_HEIGHT:
                raise ValidationError(
                    f'Image dimensions must not exceed {MAX_IMAGE_WIDTH}x{MAX_IMAGE_HEIGHT}px.'
                )
            img.verify()
        if hasattr(uploaded_file, 'seek'):
            uploaded_file.seek(pos)
    except ValidationError:
        raise
    except Exception as exc:
        raise ValidationError('Uploaded file is not a valid image.') from exc


def validate_resume_file(uploaded_file):
    """Validate extension, size, and PDF magic header when PDF is uploaded."""
    resume_extension_validator(uploaded_file)
    resume_size_validator(uploaded_file)
    name = getattr(uploaded_file, 'name', '') or ''
    if name.lower().endswith('.pdf'):
        pos = uploaded_file.tell() if hasattr(uploaded_file, 'tell') else 0
        header = uploaded_file.read(5)
        if hasattr(uploaded_file, 'seek'):
            uploaded_file.seek(pos)
        if header != b'%PDF-':
            raise ValidationError('Uploaded PDF file is invalid or corrupted.')
