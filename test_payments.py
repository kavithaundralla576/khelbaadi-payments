import json, unittest
from db import connect
from app import start_payment
from webhook import handle_webhook, sign
from refund import refund

class PaymentTests(unittest.TestCase):
    def setUp(self):
        self.con = connect(":memory:")
        self.con.execute("INSERT INTO bookings VALUES (1, 'Ravi', 50000)")
        self.number = start_payment(self.con, 1)

    def tearDown(self):
        self.con.close()

    def send(self, status, signature=None):
        body = json.dumps({"number": self.number, "status": status}).encode()
        return handle_webhook(self.con, body, signature or sign(body))

    def rows(self):
        return self.con.execute(
            "SELECT status, refunded_paise FROM payments").fetchall()

    def test_paid(self):
        self.assertEqual(self.send("paid"), 200)
        self.assertEqual(self.rows(), [("paid", 0)])

    def test_cancelled(self):
        self.assertEqual(self.send("cancelled"), 200)
        self.assertEqual(self.rows(), [("cancelled", 0)])

    def test_wrong_signature(self):
        self.assertEqual(self.send("paid", "wrong"), 401)
        self.assertEqual(self.rows(), [("started", 0)])

    def test_message_twice(self):
        self.send("paid")
        self.send("paid")
        self.assertEqual(self.rows(), [("paid", 0)])

    def test_refund_too_large(self):
        self.send("paid")
        self.assertFalse(refund(self.con, self.number, "600"))
        self.assertTrue(refund(self.con, self.number, "200"))
        self.assertFalse(refund(self.con, self.number, "400"))
        self.assertEqual(self.rows(), [("paid", 20000)])

if __name__ == "__main__":
    unittest.main()
