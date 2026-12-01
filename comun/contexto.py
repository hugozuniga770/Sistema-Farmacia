from django.conf import settings

VERSION = "v2.0"


def farmacia(request):
    return {"FARMACIA": settings.FARMACIA, "VERSION": VERSION}
