from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import redirect_to_login
from django.db import transaction
from django.db.models import F, IntegerField, OuterRef, Subquery, Value
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import AnswerForm, QuestionForm
from .models import Answer, AnswerLike, Question, QuestionLike, Tag
from .utils import paginate


ANSWERS_PER_PAGE = 10


def with_question_user_vote(queryset, user):
    if not user.is_authenticated:
        return queryset.annotate(user_vote=Value(0, output_field=IntegerField()))
    vote = QuestionLike.objects.filter(
        user=user,
        question=OuterRef('pk'),
    ).values('value')[:1]
    return queryset.annotate(
        user_vote=Subquery(vote, output_field=IntegerField()),
    )


def with_answer_user_vote(queryset, user):
    if not user.is_authenticated:
        return queryset.annotate(user_vote=Value(0, output_field=IntegerField()))
    vote = AnswerLike.objects.filter(
        user=user,
        answer=OuterRef('pk'),
    ).values('value')[:1]
    return queryset.annotate(
        user_vote=Subquery(vote, output_field=IntegerField()),
    )


def index(request):
    questions = with_question_user_vote(Question.objects.new(), request.user)
    page = paginate(questions, request)
    return render(request, 'questions/index.html', {
        'questions': page.object_list, 'page_obj': page,
    })


def hot(request):
    questions = with_question_user_vote(Question.objects.best(), request.user)
    page = paginate(questions, request)
    return render(request, 'questions/hot.html', {
        'questions': page.object_list, 'page_obj': page,
    })


def tag_questions(request, tag):
    tag_obj = get_object_or_404(Tag, slug=tag)
    page = paginate(
        with_question_user_vote(Question.objects.by_tag(tag_obj), request.user),
        request,
    )
    return render(request, 'questions/tag.html', {
        'questions': page.object_list, 'page_obj': page, 'tag': tag_obj,
    })


def question_detail(request, question_id):
    question = get_object_or_404(
        with_question_user_vote(Question.objects.with_details(), request.user),
        pk=question_id,
    )

    if request.method == 'POST' and not request.user.is_authenticated:
        return redirect_to_login(request.get_full_path())

    form = AnswerForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        answer = form.save(request.user, question)
        answers_count = question.answers.count()
        page_number = (answers_count - 1) // ANSWERS_PER_PAGE + 1
        return redirect(
            f'{question.get_absolute_url()}?page={page_number}#answer-{answer.pk}'
        )

    answers = with_answer_user_vote(
        question.answers.with_details().order_by('created_at', 'id'),
        request.user,
    )
    page = paginate(answers, request, per_page=ANSWERS_PER_PAGE)
    return render(request, 'questions/question.html', {
        'question': question,
        'answers': page.object_list,
        'page_obj': page,
        'form': form,
    })


@login_required
def ask(request):
    form = QuestionForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        question = form.save(request.user)
        return redirect(question)

    return render(request, 'questions/ask.html', {'form': form})


def _change_vote(request, model, like_model, target_field, object_id):
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Требуется авторизация.'}, status=401)

    try:
        value = int(request.POST.get('value', ''))
    except (TypeError, ValueError):
        value = 0
    if value not in (like_model.LIKE, like_model.DISLIKE):
        return JsonResponse({'error': 'Недопустимая оценка.'}, status=400)

    with transaction.atomic():
        target = get_object_or_404(model.objects.select_for_update(), pk=object_id)
        lookup = {'user': request.user, target_field: target}
        vote = like_model.objects.filter(**lookup).first()

        if vote is None:
            like_model.objects.create(value=value, **lookup)
            delta = value
            user_vote = value
        elif vote.value == value:
            vote.delete()
            delta = -value
            user_vote = 0
        else:
            delta = value - vote.value
            vote.value = value
            vote.save(update_fields=['value'])
            user_vote = value

        model.objects.filter(pk=target.pk).update(rating=F('rating') + delta)
        target.refresh_from_db(fields=['rating'])

    return JsonResponse({'rating': target.rating, 'user_vote': user_vote})


@require_POST
def vote_question(request, question_id):
    return _change_vote(
        request, Question, QuestionLike, 'question', question_id,
    )


@require_POST
def vote_answer(request, answer_id):
    return _change_vote(request, Answer, AnswerLike, 'answer', answer_id)


@require_POST
def mark_correct(request, answer_id):
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Требуется авторизация.'}, status=401)

    raw_value = request.POST.get('is_correct')
    if raw_value not in ('true', 'false'):
        return JsonResponse({'error': 'Недопустимое значение.'}, status=400)
    is_correct = raw_value == 'true'

    with transaction.atomic():
        answer = get_object_or_404(
            Answer.objects.select_for_update().select_related('question'),
            pk=answer_id,
        )
        if answer.question.author_id != request.user.id:
            return JsonResponse(
                {'error': 'Только автор вопроса может выбрать верный ответ.'},
                status=403,
            )

        cleared_ids = []
        if is_correct:
            cleared_ids = list(
                Answer.objects.filter(
                    question=answer.question,
                    is_correct=True,
                ).exclude(pk=answer.pk).values_list('pk', flat=True)
            )
            Answer.objects.filter(pk__in=cleared_ids).update(is_correct=False)
        answer.is_correct = is_correct
        answer.save(update_fields=['is_correct'])

    return JsonResponse({
        'is_correct': answer.is_correct,
        'cleared_answer_ids': cleared_ids,
    })
