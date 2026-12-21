"""Images municipales: validation, stockage privé et publication contrôlée."""
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError
from django.conf import settings
from django.db import transaction
from django.db.models import Q, TextField
from django.http import FileResponse, Http404, HttpResponseForbidden, JsonResponse
from django.urls import reverse
from django.views.decorators.http import require_GET, require_POST

from .models import AuditEvent, Content, MediaAsset, Municipality, StaffProfile
from .record_models import DETAIL_MODELS
from .security import limited
from .auth import requires_otp

MAX_FILE_SIZE = 5 * 1024 * 1024
MAX_PIXELS = 12_000_000
Image.MAX_IMAGE_PIXELS = MAX_PIXELS


def _staff_scope(request):
    if not request.user.is_authenticated or not request.user.is_active or not request.user.is_staff:
        return None
    if requires_otp(request.user) and (not callable(getattr(request.user, "is_verified", None)) or not request.user.is_verified()):
        return None
    if not (request.user.has_perm("portal.add_content") or request.user.has_perm("portal.change_content")):
        return None
    if request.user.is_superuser:
        raw = request.POST.get("municipality") if request.method == "POST" else request.GET.get("municipality")
        if not raw or not str(raw).isdigit():
            return None
        return Municipality.objects.filter(pk=raw, active=True).first()
    profile = StaffProfile.objects.select_related("municipality").filter(user=request.user, municipality__active=True).first()
    return profile.municipality if profile else None


def _allowed_host(request):
    return not settings.PRODUCTION or request.get_host().split(":")[0].lower() == settings.MUNICIPAL_ADMIN_HOST


def _asset_url(asset):
    return reverse("media-file", args=[asset.pk])


@require_GET
def media_library(request):
    if not _allowed_host(request):
        return HttpResponseForbidden()
    municipality = _staff_scope(request)
    if not municipality:
        return HttpResponseForbidden()
    assets = MediaAsset.objects.filter(municipality=municipality).order_by("-created_at")[:60]
    return JsonResponse({"images": [
        {"id": str(asset.pk), "url": _asset_url(asset), "name": asset.original_name,
         "size": asset.size, "created_at": asset.created_at.isoformat()}
        for asset in assets]})


@require_POST
def media_upload(request):
    if not _allowed_host(request):
        return HttpResponseForbidden()
    municipality = _staff_scope(request)
    if not municipality:
        return HttpResponseForbidden()
    if limited(f"media:{request.user.pk}", 30, 3600):
        return JsonResponse({"error": "Limite d’ajouts atteinte. Réessayez plus tard."}, status=429)
    uploaded = request.FILES.get("image")
    if not uploaded or uploaded.size > MAX_FILE_SIZE or uploaded.size == 0:
        return JsonResponse({"error": "Choisissez une image de 5 Mo maximum."}, status=400)
    if uploaded.content_type not in {"image/jpeg", "image/png", "image/webp"}:
        return JsonResponse({"error": "Formats acceptés : JPEG, PNG et WebP."}, status=400)
    try:
        with Image.open(uploaded) as source:
            if source.format not in {"JPEG", "PNG", "WEBP"} or source.width * source.height > MAX_PIXELS:
                raise ValueError("Image invalide ou trop grande.")
            source.verify()
        uploaded.seek(0)
        with Image.open(uploaded) as source:
            image = ImageOps.exif_transpose(source)
            image.load()
            image = image.convert("RGBA" if "A" in image.getbands() else "RGB")
            output = BytesIO()
            image.save(output, format="WEBP", quality=82, method=4)
            binary = output.getvalue()
            if len(binary) > MAX_FILE_SIZE:
                raise ValueError("L’image convertie dépasse 5 Mo.")
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
        return JsonResponse({"error": "Image invalide ou trop grande."}, status=400)
    name = Path(uploaded.name.replace("\\", "/")).name[:200]
    with transaction.atomic():
        Municipality.objects.select_for_update().get(pk=municipality.pk)
        if MediaAsset.objects.filter(municipality=municipality).count() >= 500:
            return JsonResponse({"error": "La médiathèque de cette commune est pleine."}, status=400)
        asset = MediaAsset.objects.create(municipality=municipality, uploaded_by=request.user,
                                          original_name=name, size=len(binary))
        target = Path(settings.MEDIA_ROOT) / str(municipality.pk) / f"{asset.pk}.webp"
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            target.write_bytes(binary)
        except Exception:
            asset.delete()
            raise
        AuditEvent.objects.create(municipality=municipality, actor=request.user,
                                  action="media.upload", object_ref=str(asset.pk))
    return JsonResponse({"id": str(asset.pk), "url": _asset_url(asset), "name": name}, status=201)


def _published_reference(asset):
    marker = _asset_url(asset)
    base = Content.objects.filter(municipality=asset.municipality, state=Content.State.PUBLISHED)
    if base.filter(body__contains=marker).exists():
        return True
    for model in set(DETAIL_MODELS.values()):
        text_fields = [field.name for field in model._meta.fields if isinstance(field, TextField)]
        if not text_fields:
            continue
        predicate = Q()
        for field in text_fields:
            predicate |= Q(**{field + "__contains": marker})
        if model.objects.filter(predicate, content__municipality=asset.municipality,
                                content__state=Content.State.PUBLISHED).exists():
            return True
    return False


@require_GET
def media_file(request, asset_id):
    asset = MediaAsset.objects.filter(pk=asset_id).select_related("municipality").first()
    if not asset:
        raise Http404
    admin_view = (_allowed_host(request) and request.user.is_authenticated and request.user.is_staff and request.user.is_active
                  and (not requires_otp(request.user) or (callable(getattr(request.user, "is_verified", None)) and request.user.is_verified()))
                  and (request.user.is_superuser or
                       (StaffProfile.objects.filter(user=request.user, municipality=asset.municipality).exists()
                        and request.user.has_perm("portal.view_content"))))
    public_scope = request.municipality and asset.municipality_id == request.municipality.pk
    if not admin_view and (not public_scope or not _published_reference(asset)):
        raise Http404
    target = Path(settings.MEDIA_ROOT) / str(asset.municipality_id) / f"{asset.pk}.webp"
    try:
        response = FileResponse(target.open("rb"), content_type="image/webp")
    except FileNotFoundError:
        raise Http404 from None
    response["Content-Disposition"] = "inline"
    return response
