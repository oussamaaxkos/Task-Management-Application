from django.test import TestCase

# Create your tests here.
class DashboardTest(TestCase):
    def test_login_is_required(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 302)
    