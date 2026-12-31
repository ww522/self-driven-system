import unittest
from app import auth


class PasswordTests(unittest.TestCase):
    def test_salted_password_hash(self):
        first = auth.hash_password('test-password-long-enough')
        self.assertNotEqual(first, auth.hash_password('test-password-long-enough'))
        self.assertTrue(auth.verify_password('test-password-long-enough', first))
        self.assertFalse(auth.verify_password('wrong', first))
