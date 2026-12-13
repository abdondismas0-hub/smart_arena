from django.test import Client, TestCase
from django.urls import reverse

from .models import Order, ShippingCompany, ShippingRequest, ShippingSetting
from .services import build_whatsapp_url, format_whatsapp_number


class ShippingAndWhatsAppTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.setting = ShippingSetting.get_solo()
        self.active_company = ShippingCompany.objects.create(
            name="Kilimanjaro Express",
            coverage_areas="Dar es Salaam, Arusha, Moshi",
            estimated_delivery="Masaa 24",
            estimated_cost=10000,
            is_active=True,
        )
        self.inactive_company = ShippingCompany.objects.create(
            name="Old Inactive Carrier",
            is_active=False,
        )

    def test_phone_number_formatting_for_whatsapp(self):
        self.assertEqual(format_whatsapp_number("0712 345 678"), "255712345678")
        self.assertEqual(format_whatsapp_number("+255 754 111 222"), "255754111222")
        self.assertEqual(format_whatsapp_number("712345678"), "255712345678")
        self.assertEqual(build_whatsapp_url(""), "")
        self.assertIn("https://wa.me/255712345678?text=", build_whatsapp_url("0712345678", "Habari"))

    def test_shipping_not_available_for_now_by_default(self):
        res = self.client.get(reverse("orders:shipping"))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "Not Available for Now")
        self.assertNotContains(res, "Jaza Taarifa za Usafirishaji")

        post_res = self.client.post(
            reverse("orders:shipping"),
            data={
                "shipping_company": self.active_company.id,
                "customer_name": "Juma",
                "customer_phone": "0712345678",
                "destination_region": "Arusha",
                "destination_address": "Stendi Kuu",
            },
        )
        self.assertEqual(post_res.status_code, 302)
        self.assertEqual(ShippingRequest.objects.count(), 0)

    def test_active_shipping_flow_and_whatsapp_payload(self):
        self.setting.is_shipping_available = True
        self.setting.store_whatsapp_number = "0712 345 678"
        self.setting.save()

        get_res = self.client.get(reverse("orders:shipping"))
        self.assertEqual(get_res.status_code, 200)
        self.assertContains(get_res, "Kilimanjaro Express")
        self.assertNotContains(get_res, "Old Inactive Carrier")
        self.assertContains(get_res, "https://wa.me/255712345678")

        # Attempt selecting inactive company must fail form validation
        bad_post = self.client.post(
            reverse("orders:shipping"),
            data={
                "shipping_company": self.inactive_company.id,
                "customer_name": "Juma",
                "customer_phone": "0712345678",
                "destination_region": "Mwanza",
                "destination_address": "Nyegezi",
            },
        )
        self.assertEqual(bad_post.status_code, 200)
        self.assertEqual(ShippingRequest.objects.count(), 0)

        # Valid submission with active company
        good_post = self.client.post(
            reverse("orders:shipping"),
            data={
                "shipping_company": self.active_company.id,
                "customer_name": "Abdon Dismas",
                "customer_phone": "0755 000 111",
                "destination_region": "Arusha",
                "destination_address": "Sakina",
                "order_reference": "Oda #99",
                "package_notes": "Tafadhali piga simu kabla ya kutuma",
            },
        )
        self.assertEqual(ShippingRequest.objects.count(), 1)
        req = ShippingRequest.objects.first()
        self.assertRedirects(good_post, reverse("orders:shipping_sent", kwargs={"request_id": req.id}))

        sent_page = self.client.get(reverse("orders:shipping_sent", kwargs={"request_id": req.id}))
        self.assertEqual(sent_page.status_code, 200)
        self.assertContains(sent_page, "https://wa.me/255712345678?text=")
        self.assertContains(sent_page, "Kilimanjaro Express")
        self.assertContains(sent_page, "Abdon Dismas")

        # Separate client without session ownership cannot view sent request (IDOR guard)
        other_client = Client()
        unauth_res = other_client.get(reverse("orders:shipping_sent", kwargs={"request_id": req.id}))
        self.assertEqual(unauth_res.status_code, 302)

    def test_global_whatsapp_button_renders_on_homepage(self):
        self.setting.store_whatsapp_number = "+255 712 000 999"
        self.setting.save()
        home_res = self.client.get(reverse("core:home"))
        self.assertEqual(home_res.status_code, 200)
        self.assertContains(home_res, "https://wa.me/255712000999?text=")
        self.assertContains(home_res, "WhatsApp Msaada")

    def test_order_prefill_blocks_unauthorized_order_id(self):
        self.setting.is_shipping_available = True
        self.setting.save()
        private_order = Order.objects.create(
            full_name="Private Buyer",
            phone="0799888777",
            region="Mbeya",
            address="Uyole",
            total_amount=50000,
        )
        res = self.client.get(reverse("orders:shipping") + f"?order={private_order.id}")
        self.assertEqual(res.status_code, 200)
        self.assertNotContains(res, "Private Buyer")
