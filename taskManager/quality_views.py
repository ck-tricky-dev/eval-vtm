from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods

from taskManager.code_quality import check_task_content, get_supported_languages


@login_required
@require_http_methods(["POST"])
def analyze_snippet(request):
    content = request.POST.get("content", "")
    language = request.POST.get("language", "python")

    if not content.strip():
        return JsonResponse({"error": "No content provided"}, status=400)

    if language not in get_supported_languages():
        return JsonResponse(
            {"error": f"Unsupported language: {language}"}, status=400
        )

    results = check_task_content(content, language=language)
    return JsonResponse(results)


@login_required
@require_http_methods(["GET"])
def supported_languages(request):
    return JsonResponse({"languages": get_supported_languages()})
