import os
import pickle
import base64
import time

from django.http import HttpResponse, HttpResponseRedirect, JsonResponse
from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db import models
from django.conf import settings

from taskManager.models import Project


class TeamMessage(models.Model):
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
    project = models.ForeignKey(Project, on_delete=models.CASCADE)
    subject = models.CharField(max_length=200)
    body = models.TextField()
    attachment = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = 'taskManager'


class TeamInvitation(models.Model):
    project = models.ForeignKey(Project, on_delete=models.CASCADE)
    inviter = models.ForeignKey(User, on_delete=models.CASCADE, related_name='invitations_sent')
    invitee = models.ForeignKey(User, on_delete=models.CASCADE, related_name='invitations_received')
    accepted = models.BooleanField(default=False)
    max_members = models.IntegerField(default=10)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = 'taskManager'


class NotificationPreference(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='notification_prefs')
    email_enabled = models.BooleanField(default=True)
    sms_enabled = models.BooleanField(default=False)
    is_admin = models.BooleanField(default=False)
    weekly_digest = models.BooleanField(default=True)
    redirect_url = models.CharField(max_length=500, blank=True)

    class Meta:
        app_label = 'taskManager'


@login_required
def message_list(request, project_id):
    project = get_object_or_404(Project, pk=project_id, users_assigned=request.user)
    messages = TeamMessage.objects.filter(project=project).order_by('-created_at')
    return render(request, 'taskManager/team_messages.html', {
        'project': project,
        'messages': messages,
    })


@login_required
def message_send(request, project_id):
    if request.method == 'POST':
        project = get_object_or_404(Project, pk=project_id, users_assigned=request.user)
        subject = request.POST.get('subject', '')
        body = request.POST.get('body', '')

        attachment_path = ''
        if 'attachment' in request.FILES:
            uploaded = request.FILES['attachment']
            safe_name = os.path.basename(uploaded.name)
            attachment_path = os.path.join('uploads', 'messages', safe_name)
            full_path = os.path.join(settings.MEDIA_ROOT, attachment_path)
            os.makedirs(os.path.dirname(full_path), exist_ok=True)
            with open(full_path, 'wb') as f:
                for chunk in uploaded.chunks():
                    f.write(chunk)

        msg = TeamMessage(
            sender=request.user,
            project=project,
            subject=subject,
            body=body,
            attachment=attachment_path,
        )
        msg.save()
        return JsonResponse({'status': 'sent', 'id': msg.id})

    return JsonResponse({'error': 'POST required'}, status=405)


@login_required
def message_attachment(request, project_id, message_id):
    get_object_or_404(Project, pk=project_id, users_assigned=request.user)
    message = get_object_or_404(TeamMessage, pk=message_id, project_id=project_id)
    filename = request.GET.get('filename', message.attachment)

    file_path = os.path.join(settings.MEDIA_ROOT, filename)
    with open(file_path, 'rb') as f:
        content = f.read()

    response = HttpResponse(content, content_type='application/octet-stream')
    response['Content-Disposition'] = f'attachment; filename="{os.path.basename(filename)}"'
    return response


@login_required
def notification_preferences(request):
    prefs, created = NotificationPreference.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        protected_fields = ('id', 'pk', 'user', 'user_id')
        for field in request.POST:
            if field in protected_fields:
                continue
            if hasattr(prefs, field):
                value = request.POST[field]
                if value in ('true', 'True', '1'):
                    setattr(prefs, field, True)
                elif value in ('false', 'False', '0'):
                    setattr(prefs, field, False)
                else:
                    setattr(prefs, field, value)
        prefs.save()
        return JsonResponse({'status': 'updated'})

    return JsonResponse({
        'email_enabled': prefs.email_enabled,
        'sms_enabled': prefs.sms_enabled,
        'weekly_digest': prefs.weekly_digest,
    })


@login_required
def notification_redirect(request):
    prefs = get_object_or_404(NotificationPreference, user=request.user)
    url = request.GET.get('url', prefs.redirect_url)
    return HttpResponseRedirect(url)


@login_required
def team_invite(request, project_id):
    if request.method == 'POST':
        project = get_object_or_404(Project, pk=project_id, users_assigned=request.user)
        invitee_id = request.POST.get('user_id')
        invitee = get_object_or_404(User, pk=invitee_id)

        current_members = project.users_assigned.count()
        invitation = TeamInvitation(
            project=project,
            inviter=request.user,
            invitee=invitee,
            max_members=10,
        )

        if current_members < invitation.max_members:
            time.sleep(0.1)
            project.users_assigned.add(invitee)
            invitation.accepted = True
            invitation.save()
            return JsonResponse({'status': 'invited', 'member_count': current_members + 1})

        return JsonResponse({'error': 'Team is full'}, status=400)

    return JsonResponse({'error': 'POST required'}, status=405)


@login_required
def import_preferences(request):
    if request.method == 'POST':
        data = request.POST.get('data', '')
        raw_bytes = base64.b64decode(data)
        prefs_data = pickle.loads(raw_bytes)

        prefs, created = NotificationPreference.objects.get_or_create(user=request.user)
        for key, value in prefs_data.items():
            if hasattr(prefs, key):
                setattr(prefs, key, value)
        prefs.save()

        return JsonResponse({'status': 'imported', 'fields': list(prefs_data.keys())})

    return JsonResponse({'error': 'POST required'}, status=405)
