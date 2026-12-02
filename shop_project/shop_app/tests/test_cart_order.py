from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from shop_app.models import Order, OrderItem

from .helpers import PASSWORD, make_order_refs, make_product, make_user


class CartTests(TestCase):
    def add(self, product):
        return self.client.post(reverse('cart_add', args=[product.pk]))

    def test_add_product_to_cart(self):  # ТК-4.1
        product = make_product(quantity=5)
        self.add(product)
        self.assertEqual(self.client.session['cart'], {str(product.pk): 1})

    def test_quantity_is_limited_by_stock(self):  # ТК-4.2
        product = make_product(quantity=2)
        for _ in range(4):
            self.add(product)
        self.assertEqual(self.client.session['cart'][str(product.pk)], 2)

    def test_remove_product_from_cart(self):  # ТК-4.3
        product = make_product(quantity=5)
        self.add(product)
        self.client.post(reverse('cart_remove', args=[product.pk]))
        self.assertEqual(self.client.session['cart'], {})

    def test_cart_total(self):
        a, b = make_product('A', price=2000, quantity=5), make_product('B', price=250, quantity=5)
        self.add(a); self.add(a); self.add(b)
        response = self.client.get(reverse('cart'))
        self.assertEqual(response.context['total'], Decimal('4250'))

    def test_get_request_does_not_change_cart(self):
        product = make_product(quantity=5)
        self.client.get(reverse('cart_add', args=[product.pk]))
        self.assertEqual(self.client.session.get('cart', {}), {})


class OrderTests(TestCase):
    def setUp(self):
        self.user = make_user('buyer')
        self.point, self.payment = make_order_refs()
        self.a = make_product('A', price=2000, quantity=5)
        self.b = make_product('B', price=250, quantity=5)

    def fill_cart(self):
        session = self.client.session
        session['cart'] = {str(self.a.pk): 2, str(self.b.pk): 1}
        session.save()

    def order(self):
        return self.client.post(reverse('order_create'), {
            'pickup_point': self.point.pk, 'payment_method': self.payment.pk,
        })

    def test_guest_cannot_create_order(self):  # ТК-4.4
        self.fill_cart()
        response = self.client.post(reverse('order_create'))
        self.assertRedirects(response, reverse('login'))
        self.assertEqual(Order.objects.count(), 0)

    def test_empty_cart_redirects_to_cart(self):
        self.client.login(username='buyer', password=PASSWORD)
        self.assertRedirects(self.client.get(reverse('order_create')), reverse('cart'))

    def test_order_requires_pickup_point_and_payment(self):
        self.client.login(username='buyer', password=PASSWORD)
        self.fill_cart()
        response = self.client.post(reverse('order_create'), {})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Order.objects.count(), 0)

    def test_successful_order(self):  # ТК-4.5
        self.client.login(username='buyer', password=PASSWORD)
        self.fill_cart()
        response = self.order()
        self.assertRedirects(response, reverse('orders'))
        order = Order.objects.get()
        self.assertEqual(order.status.name, 'Создан')
        self.assertEqual(order.user, self.user)
        self.assertEqual(order.items.count(), 2)
        self.assertEqual(order.total(), Decimal('4250'))
        self.assertEqual(self.client.session['cart'], {})

    def test_stock_is_reduced_after_order(self):
        self.client.login(username='buyer', password=PASSWORD)
        self.fill_cart()
        self.order()
        self.a.refresh_from_db(); self.b.refresh_from_db()
        self.assertEqual((self.a.quantity, self.b.quantity), (3, 4))

    def test_order_keeps_price_at_moment_of_purchase(self):
        self.client.login(username='buyer', password=PASSWORD)
        self.fill_cart()
        self.order()
        self.a.price = Decimal('5000'); self.a.save()
        item = OrderItem.objects.get(product=self.a)
        self.assertEqual(item.price, Decimal('2000'))
        self.assertEqual(Order.objects.get().total(), Decimal('4250'))

    def test_orders_page_shows_only_own_orders(self):
        other = make_user('other')
        self.client.login(username='buyer', password=PASSWORD)
        self.fill_cart(); self.order()
        self.client.logout()
        self.client.login(username='other', password=PASSWORD)
        response = self.client.get(reverse('orders'))
        self.assertEqual(len(response.context['orders']), 0)
        self.assertEqual(other.order_set.count(), 0)
