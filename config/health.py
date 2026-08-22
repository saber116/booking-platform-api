from django.db import connections
from django.db.utils import OperationalError
from django.http import JsonResponse


def health_check(request):
    try:
        connections['default'].cursor()
        db_ok = True
    except OperationalError:
        db_ok = False

    if db_ok:
        return JsonResponse({'status': 'ok'}, status=200)
    return JsonResponse({'status': 'error'}, status=503)
