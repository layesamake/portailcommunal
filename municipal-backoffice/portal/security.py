import hashlib
import ipaddress
import logging
import time
from datetime import timedelta
from django.conf import settings
from django.db import transaction
from django.http import HttpResponse
from django.utils import timezone
from .models import RateBucket, Municipality, MunicipalityDomain

logger = logging.getLogger("municipal.security")

def client_address(request):
    peer = request.META.get("REMOTE_ADDR", "")
    try:
        address = ipaddress.ip_address(peer)
        networks = [ipaddress.ip_network(n) for n in settings.TRUSTED_PROXY_CIDRS]
        if any(address in n for n in networks):
            # The trusted edge must append the actual client address.
            forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[-1].strip()
            if forwarded:
                return str(ipaddress.ip_address(forwarded))
        return str(address)
    except ValueError:
        return "unknown"

def limited(key, maximum, seconds):
    window = int(time.time()) // seconds
    digest = hashlib.sha256(f"{key}:{window}".encode()).hexdigest()
    with transaction.atomic():
        bucket, _ = RateBucket.objects.get_or_create(
            key=digest, defaults={"expires_at": timezone.now() + timedelta(seconds=seconds * 2)})
        bucket = RateBucket.objects.select_for_update().get(pk=bucket.pk)
        if bucket.count >= maximum:
            return True
        bucket.count += 1
        bucket.save(update_fields=["count"])
    return False

class RequestLimitsMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
    def __call__(self, request):
        if request.method not in {"GET", "HEAD", "POST", "OPTIONS"}:
            return HttpResponse(status=405)
        try:
            length = int(request.META.get("CONTENT_LENGTH") or 0)
        except ValueError:
            return HttpResponse(status=400)
        upload = request.path == "/admin/medias/ajouter/" and request.method == "POST"
        maximum = 6 * 1024 * 1024 if upload else 65536
        if length < 0 or length > maximum:
            return HttpResponse(status=413)
        if request.method == "POST":
            address = client_address(request)
            auth = "login" in request.path or "connexion" in request.path or "inscription" in request.path
            account = ""
            if auth:
                account = str(request.POST.get("username", ""))[:150].strip().casefold()
            if (limited(f"post:{address}", 60, 60)
                or (auth and limited(f"auth:{address}", 10, 300))
                or (auth and account and limited(f"account:{account}", 30, 900))):
                logger.warning("request_limit path=%s", request.path[:100])
                response = HttpResponse("Trop de requêtes. Réessayez plus tard.", status=429)
                response["Retry-After"] = "300" if auth else "60"
                return response
        response = self.get_response(request)
        response["X-Content-Type-Options"] = "nosniff"
        response["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        response["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: https:; frame-src https://www.youtube-nocookie.com https://player.vimeo.com; object-src 'none'; base-uri 'self'; "
            "form-action 'self'; frame-ancestors 'none'"
        )
        if not request.path.startswith(("/static/", "/api/publications/")):
            response["Cache-Control"] = "no-store"
        return response

class PublicHostMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
    def __call__(self, request):
        host = request.get_host().split(":")[0].lower()
        admin_host = host == settings.MUNICIPAL_ADMIN_HOST
        local = not settings.PRODUCTION and host in {"localhost", "127.0.0.1", "testserver"}
        if admin_host or local:
            request.municipality = Municipality.objects.filter(slug=settings.MUNICIPAL_SLUG, active=True).first()
            return self.get_response(request)
        domain = MunicipalityDomain.objects.select_related("municipality").filter(
            hostname=host, verified=True, active=True, municipality__active=True).first()
        if not domain:
            return HttpResponse(status=404)
        request.municipality = domain.municipality
        public_path = request.path.startswith(("/publications/", "/citoyen/", "/static/", "/api/publications/"))
        if not public_path and not (request.path == "/" and host != "communekafountine.sn"):
            return HttpResponse(status=404)
        return self.get_response(request)
