import unittest

from app.config import (
    ConfigurationError,
    DEMO_WRITE_APPROVAL_TOKEN,
    Settings,
)


class SettingsTests(unittest.TestCase):
    def setUp(self):
        self.env = {
            "DB_PROFILE": "TEST",
            "ORACLE_USER": "PLACEMENT_TEST",
            "ORACLE_PASSWORD": "test-only-password-value",
            "ORACLE_HOST": "localhost",
            "ORACLE_PORT": "1521",
            "ORACLE_SERVICE": "freepdb1",
            "FLASK_SECRET_KEY": (
                "0123456789abcdef0123456789abcdef"
            ),
            "LOG_LEVEL": "INFO",
        }

        self.shell_env = {}

    def build_settings(self):
        return Settings.from_env(
            self.env,
            process_env=self.shell_env,
        )

    def test_valid_test_profile(self):
        settings = self.build_settings()

        self.assertEqual(settings.profile, "TEST")
        self.assertTrue(settings.writes_enabled)
        self.assertEqual(
            settings.banner,
            "TEST DATABASE - WRITES ENABLED",
        )

    def test_valid_demo_profile_with_shell_approval(self):
        self.env["DB_PROFILE"] = "DEMO"
        self.env["ORACLE_USER"] = "PLACEMENT_REBUILD"
        self.shell_env["DEMO_WRITE_APPROVAL"] = (
            DEMO_WRITE_APPROVAL_TOKEN
        )

        settings = self.build_settings()

        self.assertEqual(settings.profile, "DEMO")
        self.assertTrue(settings.writes_enabled)
        self.assertIn("WRITE APPROVAL", settings.banner)

    def test_demo_without_approval_is_read_only(self):
        self.env["DB_PROFILE"] = "DEMO"
        self.env["ORACLE_USER"] = "PLACEMENT_REBUILD"

        settings = self.build_settings()

        self.assertFalse(settings.writes_enabled)
        self.assertEqual(
            settings.banner,
            "DEMO DATABASE - READ ONLY",
        )

    def test_approval_in_config_mapping_is_not_enough(self):
        self.env["DB_PROFILE"] = "DEMO"
        self.env["ORACLE_USER"] = "PLACEMENT_REBUILD"

        # Simulate the token appearing in a .env-derived mapping.
        self.env["DEMO_WRITE_APPROVAL"] = (
            DEMO_WRITE_APPROVAL_TOKEN
        )

        # The actual process environment contains no approval.
        self.shell_env = {}

        settings = self.build_settings()

        self.assertFalse(settings.writes_enabled)

    def test_profile_user_mismatch_is_rejected(self):
        self.env["ORACLE_USER"] = "PLACEMENT_REBUILD"

        with self.assertRaises(ConfigurationError):
            self.build_settings()

    def test_missing_profile_is_rejected(self):
        self.env.pop("DB_PROFILE")

        with self.assertRaises(ConfigurationError):
            self.build_settings()

    def test_invalid_profile_is_rejected(self):
        self.env["DB_PROFILE"] = "PRODUCTION"

        with self.assertRaises(ConfigurationError):
            self.build_settings()

    def test_missing_password_is_rejected(self):
        self.env.pop("ORACLE_PASSWORD")

        with self.assertRaises(ConfigurationError):
            self.build_settings()

    def test_placeholder_password_is_rejected(self):
        self.env["ORACLE_PASSWORD"] = "replace-me"

        with self.assertRaises(ConfigurationError):
            self.build_settings()

    def test_short_secret_key_is_rejected(self):
        self.env["FLASK_SECRET_KEY"] = "too-short"

        with self.assertRaises(ConfigurationError):
            self.build_settings()

    def test_placeholder_secret_key_is_rejected(self):
        self.env["FLASK_SECRET_KEY"] = (
            "replace-with-a-random-secret-of-at-least-32-characters"
        )

        with self.assertRaises(ConfigurationError):
            self.build_settings()

    def test_non_numeric_port_is_rejected(self):
        self.env["ORACLE_PORT"] = "not-a-port"

        with self.assertRaises(ConfigurationError):
            self.build_settings()

    def test_out_of_range_port_is_rejected(self):
        self.env["ORACLE_PORT"] = "70000"

        with self.assertRaises(ConfigurationError):
            self.build_settings()

    def test_invalid_log_level_is_rejected(self):
        self.env["LOG_LEVEL"] = "TRACE"

        with self.assertRaises(ConfigurationError):
            self.build_settings()

    def test_repr_does_not_expose_secrets(self):
        settings = self.build_settings()
        output = repr(settings)

        self.assertNotIn(
            self.env["ORACLE_PASSWORD"],
            output,
        )
        self.assertNotIn(
            self.env["FLASK_SECRET_KEY"],
            output,
        )


if __name__ == "__main__":
    unittest.main()
