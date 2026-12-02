from django.test import TestCase
from django.urls import reverse

from shop_app.models import Review

from .helpers import PASSWORD, make_product, make_review, make_user


class ProductPageTests(TestCase):
    def setUp(self):
        self.product = make_product('Сухой корм', price=2000, quantity=7)
        self.url = reverse('product', args=[self.product.pk])

    def test_product_page_shows_details(self):  # ТК-3.1
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Сухой корм')
        self.assertContains(response, '2000')
        self.assertContains(response, 'В наличии: 7')

    def test_unknown_product_returns_404(self):
        self.assertEqual(self.client.get(reverse('product', args=[9999])).status_code, 404)

    def test_authorized_user_can_add_review(self):  # ТК-3.2
        user = make_user('reviewer')
        self.client.login(username='reviewer', password=PASSWORD)
        response = self.client.post(self.url, {'rating': '5', 'text': 'Хороший корм'})
        self.assertRedirects(response, self.url)
        review = Review.objects.get()
        self.assertEqual((review.user, review.rating, review.text), (user, 5, 'Хороший корм'))

    def test_guest_cannot_add_review(self):
        response = self.client.post(self.url, {'rating': '5', 'text': 'Текст'})
        self.assertRedirects(response, reverse('login'))
        self.assertEqual(Review.objects.count(), 0)

    def test_average_rating(self):  # ТК-3.3
        for i, score in enumerate((5, 4, 3)):
            make_review(self.product, make_user(f'u{i}'), score)
        response = self.client.get(self.url)
        self.assertAlmostEqual(response.context['rating'], 4.0)

    def test_rating_is_empty_without_reviews(self):
        response = self.client.get(self.url)
        self.assertIsNone(response.context['rating'])
