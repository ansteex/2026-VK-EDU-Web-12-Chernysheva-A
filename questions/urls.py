from django.urls import path

from . import views

app_name = 'questions'

urlpatterns = [
    path('', views.index, name='index'),
    path('hot/', views.hot, name='hot'),
    path('tag/<str:tag>/', views.tag_questions, name='tag'),
    path('question/<int:question_id>/', views.question_detail, name='question'),
    path(
        'question/<int:question_id>/vote/',
        views.vote_question,
        name='vote_question',
    ),
    path('answer/<int:answer_id>/vote/', views.vote_answer, name='vote_answer'),
    path('answer/<int:answer_id>/correct/', views.mark_correct, name='mark_correct'),
    path('ask/', views.ask, name='ask'),
]
