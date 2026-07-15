from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone


class PerformanceReview(models.Model):
    reviewer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reviews_given')
    subject = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reviews_received')
    rating = models.IntegerField(choices=[(i, i) for i in range(1, 6)])
    feedback = models.TextField()
    goals = models.TextField(blank=True)
    salary_recommendation = models.DecimalField(max_digits=10, decimal_places=2, null=True)
    is_final = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'taskManager'


def is_manager(user):
    return user.is_staff


@login_required
@user_passes_test(is_manager)
def review_list(request):
    reviews = PerformanceReview.objects.all().order_by('-created_at')
    data = [{
        'id': r.id,
        'subject': r.subject.username,
        'reviewer': r.reviewer.username,
        'rating': r.rating,
        'is_final': r.is_final,
        'created_at': r.created_at.isoformat(),
    } for r in reviews]
    return JsonResponse({'reviews': data})


@login_required
@user_passes_test(is_manager)
def review_detail(request, review_id):
    review = get_object_or_404(PerformanceReview, pk=review_id)
    return JsonResponse({
        'id': review.id,
        'subject': review.subject.username,
        'subject_email': review.subject.email,
        'reviewer': review.reviewer.username,
        'rating': review.rating,
        'feedback': review.feedback,
        'goals': review.goals,
        'salary_recommendation': str(review.salary_recommendation),
        'is_final': review.is_final,
        'created_at': review.created_at.isoformat(),
    })


@login_required
@user_passes_test(is_manager)
def review_create(request):
    if request.method == 'POST':
        subject_id = request.POST.get('subject_id')
        subject = get_object_or_404(User, pk=subject_id)

        review = PerformanceReview(
            reviewer=request.user,
            subject=subject,
            rating=int(request.POST.get('rating', 3)),
            feedback=request.POST.get('feedback', ''),
            goals=request.POST.get('goals', ''),
            salary_recommendation=request.POST.get('salary_recommendation'),
        )
        review.save()
        return JsonResponse({'status': 'created', 'id': review.id})

    return JsonResponse({'error': 'POST required'}, status=405)


@login_required
@user_passes_test(is_manager)
def review_update(request, review_id):
    if request.method == 'POST':
        review = get_object_or_404(PerformanceReview, pk=review_id)

        if request.POST.get('rating'):
            review.rating = int(request.POST['rating'])
        if request.POST.get('feedback'):
            review.feedback = request.POST['feedback']
        if request.POST.get('goals'):
            review.goals = request.POST['goals']
        if request.POST.get('salary_recommendation'):
            review.salary_recommendation = request.POST['salary_recommendation']
        if request.POST.get('is_final'):
            review.is_final = request.POST['is_final'] in ('true', 'True', '1')

        review.updated_at = timezone.now()
        review.save()
        return JsonResponse({'status': 'updated'})

    return JsonResponse({'error': 'POST required'}, status=405)


@login_required
@user_passes_test(is_manager)
def review_delete(request, review_id):
    if request.method == 'POST':
        review = get_object_or_404(PerformanceReview, pk=review_id)
        review.delete()
        return JsonResponse({'status': 'deleted'})

    return JsonResponse({'error': 'POST required'}, status=405)
