import hashlib, hmac, json, os
from urllib.request import Request, urlopen
from urllib.error import HTTPError

SECRET = os.environ.get("WEBHOOK_SECRET", "pretend-secret").encode()

def sign(body):
    return hmac.new(SECRET, body, hashlib.sha256).hexdigest()

def handle_webhook(con, body, signature):
    if not hmac.compare_digest(sign(body).encode(), signature.encode()):
        return 401
    try:
        data = json.loads(body)
        number, status = data["number"], data["status"]
    except (ValueError, KeyError, TypeError):
        return 400
    if status not in ("paid", "cancelled"):
        return 400
    if not con.execute("SELECT 1 FROM payments WHERE payment_number=?",
                       (number,)).fetchone():
        return 404
    with con:
        con.execute("UPDATE payments SET status=? "
                    "WHERE payment_number=? AND status='started'",
                    (status, number))
    return 200

# The pretend payment service signs and sends its message
def send_webhook(number, status):
    body = json.dumps({"number": number, "status": status}).encode()
    request = Request("http://127.0.0.1:8000/webhook", data=body,
                      headers={"Content-Type": "application/json",
                               "X-Signature": sign(body)})
    try:
        with urlopen(request, timeout=5) as response:
            return response.status
    except HTTPError as error:
        return error.code
