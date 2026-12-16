from django.test import TestCase
from django.urls import reverse


class LandingPagePresentationTests(TestCase):
    def test_landing_page_uses_the_verified_bootstrap_stylesheet(self):
        response = self.client.get(reverse("core:home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            'integrity="sha384-QWTKZyjpPEjISv5WaRU9OFeRpok6YctnYmDr5pNlyT2bRjXh0JMhjY6hW+ALEwIH"',
        )
        self.assertContains(response, 'href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css"')
        self.assertContains(response, 'id="main-content"')
        self.assertContains(response, 'id="darkModeToggle"')

    def test_demo_form_has_styled_fields_and_accessible_labels(self):
        response = self.client.get(reverse("core:home"))

        self.assertContains(response, 'class="form-control"')
        self.assertContains(response, 'autocomplete="email"')
        self.assertContains(response, 'for="id_school_name"')
