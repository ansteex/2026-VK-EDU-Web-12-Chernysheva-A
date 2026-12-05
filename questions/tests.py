from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from core.models import Profile

from .models import Answer, AnswerLike, Question, QuestionLike


class AjaxActionsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.author = User.objects.create_user('author', password='password')
        cls.voter = User.objects.create_user('voter', password='password')
        cls.stranger = User.objects.create_user('stranger', password='password')
        for user in (cls.author, cls.voter, cls.stranger):
            Profile.objects.create(user=user)
        cls.question = Question.objects.create(
            title='Вопрос', text='Текст', author=cls.author,
        )
        cls.answer = Answer.objects.create(
            question=cls.question, text='Ответ', author=cls.voter,
        )
        cls.other_answer = Answer.objects.create(
            question=cls.question, text='Другой ответ', author=cls.stranger,
            is_correct=True,
        )

    def test_question_vote_can_be_changed_and_removed(self):
        self.client.force_login(self.voter)
        url = reverse('questions:vote_question', args=[self.question.pk])

        self.assertEqual(self.client.post(url, {'value': 1}).json()['rating'], 1)
        self.assertEqual(self.client.post(url, {'value': -1}).json()['rating'], -1)
        result = self.client.post(url, {'value': -1}).json()

        self.assertEqual(result, {'rating': 0, 'user_vote': 0})
        self.assertFalse(QuestionLike.objects.exists())

    def test_answer_vote(self):
        self.client.force_login(self.author)
        url = reverse('questions:vote_answer', args=[self.answer.pk])

        result = self.client.post(url, {'value': 1}).json()

        self.assertEqual(result['rating'], 1)
        self.assertEqual(AnswerLike.objects.get().value, 1)

    def test_vote_requires_authentication_and_post(self):
        url = reverse('questions:vote_question', args=[self.question.pk])

        self.assertEqual(self.client.post(url, {'value': 1}).status_code, 401)
        self.client.force_login(self.voter)
        self.assertEqual(self.client.get(url).status_code, 405)

    def test_only_question_author_can_mark_correct_answer(self):
        url = reverse('questions:mark_correct', args=[self.answer.pk])
        self.client.force_login(self.stranger)
        self.assertEqual(
            self.client.post(url, {'is_correct': 'true'}).status_code,
            403,
        )

        self.client.force_login(self.author)
        result = self.client.post(url, {'is_correct': 'true'}).json()

        self.answer.refresh_from_db()
        self.other_answer.refresh_from_db()
        self.assertTrue(self.answer.is_correct)
        self.assertFalse(self.other_answer.is_correct)
        self.assertEqual(result['cleared_answer_ids'], [self.other_answer.pk])
