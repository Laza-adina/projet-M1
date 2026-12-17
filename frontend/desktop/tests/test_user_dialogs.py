# test_user_dialogs.py
import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from user_dialogs import PasswordDialog, UserDialog


class FakeClient:
    def __init__(self):
        self.calls = []

    def request_with_status(self, method, path, data, callback):
        self.calls.append((method, path, data))
        QTimer.singleShot(0, lambda: callback(True, {"message": "ok"}, 200))


class UserDialogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_create_user_requires_matching_passwords(self):
        client = FakeClient()
        dialog = UserDialog(client)
        dialog.open()
        dialog.username.setText("personne")
        dialog.password.setText("long-password-123")
        dialog.confirm.setText("different-password")
        dialog.save()
        self.assertEqual(client.calls, [])
        dialog.confirm.setText("long-password-123")
        dialog.role.setCurrentIndex(dialog.role.findData("gestionnaire_rh"))
        dialog.save()
        self.assertEqual(client.calls[0][0:2], ("POST", "/users"))
        self.assertEqual(client.calls[0][2]["role"], "gestionnaire_rh")
        self.app.processEvents()

    def test_change_password_uses_profile_endpoint(self):
        client = FakeClient()
        dialog = PasswordDialog(client)
        dialog.open()
        dialog.current.setText("ancien-mot-de-passe")
        dialog.password.setText("nouveau-mot-de-passe")
        dialog.confirm.setText("nouveau-mot-de-passe")
        dialog.save()
        self.assertEqual(client.calls[0][0:2], ("POST", "/users/me/password"))
        self.app.processEvents()


if __name__ == "__main__":
    unittest.main()
