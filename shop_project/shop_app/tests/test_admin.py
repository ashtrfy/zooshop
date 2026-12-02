from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from shop_app.models import Order, OrderStatus, Product

from .helpers import PASSWORD, make_order_refs, make_product, make_user


class AdminTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser('admin', 'a@a.ru', PASSWORD)
        self.client.login(username='admin', password=PASSWORD)

    def test_admin_adds_product(self):  # ТК-5.1
        product = make_product('Образец')
        data = {
            'name': 'Новый товар', 'description': 'Описание', 'image': '',
            'price': '1500.00', 'weight': 800, 'quantity': 12,
            'category': product.category_id, 'manufacturer': product.manufacturer_id,
        }
        response = self.client.post(reverse('admin:shop_app_product_add'), data)
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Product.objects.filter(name='Новый товар', quantity=12).exists())
        catalog = self.client.get(reverse('catalog'))
        self.assertContains(catalog, 'Новый товар')

    def test_admin_changes_order_status(self):  # ТК-5.2
        user = make_user('buyer')
        point, payment = make_order_refs()
        created = OrderStatus.objects.create(name='Создан')
        collected = OrderStatus.objects.create(name='Собран')
        order = Order.objects.create(user=user, pickup_point=point, payment_method=payment, status=created)
        response = self.client.post(reverse('admin:shop_app_order_change', args=[order.pk]), {
            'user': user.pk, 'pickup_point': point.pk,
            'payment_method': payment.pk, 'status': collected.pk,
        })
        self.assertEqual(response.status_code, 302)
        order.refresh_from_db()
        self.assertEqual(order.status.name, 'Собран')

    def test_buyer_has_no_access_to_admin(self):
        self.client.logout()
        make_user('buyer')
        self.client.login(username='buyer', password=PASSWORD)
        response = self.client.get(reverse('admin:index'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/admin/login/', response.url)
