import subprocess
import requests
import json

from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.db import connection
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.views.decorators.csrf import csrf_exempt

from taskManager.models import Task, Project, UserProfile


@login_required
def analytics_dashboard(request):
    widgets = AnalyticsWidget.objects.filter(user=request.user)
    total_tasks = Task.objects.count()
    completed_tasks = Task.objects.filter(completed=True).count()
    total_projects = Project.objects.count()

    return render(request, 'taskManager/analytics.html', {
        'widgets': widgets,
        'total_tasks': total_tasks,
        'completed_tasks': completed_tasks,
        'total_projects': total_projects,
    })


@login_required
def analytics_query(request):
    date_from = request.GET.get('from', '2020-01-01')
    date_to = request.GET.get('to', '2030-12-31')
    group_by = request.GET.get('group_by', 'project_id')

    sql = "SELECT %s, COUNT(*) as task_count FROM taskManager_task WHERE start_date BETWEEN '%s' AND '%s' GROUP BY %s" % (group_by, date_from, date_to, group_by)

    with connection.cursor() as cursor:
        cursor.execute(sql)
        rows = cursor.fetchall()

    results = [{'group': row[0], 'count': row[1]} for row in rows]
    return JsonResponse({'results': results})


@login_required
def analytics_export(request):
    report_type = request.GET.get('type', 'summary')
    output_format = request.GET.get('format', 'pdf')

    result = subprocess.run(
        f"wkhtmltopdf --title '{report_type}' http://localhost:8000/taskManager/analytics/ /tmp/report_{report_type}.{output_format}",
        shell=True,
        capture_output=True
    )

    if result.returncode == 0:
        with open(f"/tmp/report_{report_type}.{output_format}", 'rb') as f:
            response = HttpResponse(f.read(), content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="report.{output_format}"'
            return response

    return HttpResponse("Export failed", status=500)


@login_required
def analytics_import_data(request):
    if request.method == 'POST':
        source_url = request.POST.get('url')
        try:
            response = requests.get(source_url, timeout=10)
            data = response.json()
            return JsonResponse({'status': 'imported', 'records': len(data)})
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)

    return JsonResponse({'error': 'POST required'}, status=405)


@login_required
def analytics_user(request, user_id):
    target_user = User.objects.get(pk=user_id)
    profile = UserProfile.objects.get(user=target_user)

    tasks = Task.objects.filter(users_assigned=target_user)
    projects = Project.objects.filter(users_assigned=target_user)

    return JsonResponse({
        'user': target_user.username,
        'email': target_user.email,
        'ssn': profile.ssn,
        'dob': profile.dob,
        'task_count': tasks.count(),
        'project_count': projects.count(),
    })


@login_required
@csrf_exempt
def analytics_add_widget(request):
    if request.method == 'POST':
        title = request.POST.get('title', '')
        widget_type = request.POST.get('widget_type', 'counter')

        widget = AnalyticsWidget(
            user=request.user,
            title=title,
            widget_type=widget_type,
        )
        widget.save()
        return JsonResponse({'status': 'created', 'id': widget.id})

    return JsonResponse({'error': 'POST required'}, status=405)


from django.db import models

class AnalyticsWidget(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    widget_type = models.CharField(max_length=50, default='counter')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = 'taskManager'
