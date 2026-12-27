import html, secrets
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse
from db import connect
from refund import refund, office_page
from webhook import handle_webhook, send_webhook

def start_payment(con, booking_id):
    row = con.execute(
        "SELECT amount_paise FROM bookings WHERE id=?", (booking_id,)).fetchone()
    paid = con.execute(
        "SELECT 1 FROM payments WHERE booking_id=? AND status='paid'",
        (booking_id,)).fetchone()
    if row is None or paid:
        return None
    number = "PAY-" + secrets.token_hex(6)
    with con:
        con.execute(
            "INSERT INTO payments (booking_id, amount_paise, payment_number) "
            "VALUES (?, ?, ?)", (booking_id, row[0], number))
    return number

def home_page(con):
    out = "<h1>Khelbaadi Turfs</h1>"
    for bid, name, paise in con.execute("SELECT * FROM bookings").fetchall():
        out += (f"<p>Booking {bid}: {html.escape(name)}, Rs {paise/100:.2f}</p>"
                f"<form method='post' action='/pay'>"
                f"<input type='hidden' name='booking_id' value='{bid}'>"
                f"<button>Pay</button></form>")
    return out

def gateway_page(number):
    n = html.escape(number)
    return (f"<h1>Pretend payment service</h1><p>{n}</p>"
            f"<form method='post' action='/gateway/result'>"
            f"<input type='hidden' name='number' value='{n}'>"
            f"<button name='action' value='paid'>Pay now</button> "
            f"<button name='action' value='cancelled'>Cancel</button></form>")

class Handler(BaseHTTPRequestHandler):
    def send_page(self, body, code=200):
        data = ("<meta name='viewport' content='width=device-width'>" + body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def form(self):
        size = int(self.headers.get("Content-Length", 0))
        data = parse_qs(self.rfile.read(size).decode())
        return {k: v[0] for k, v in data.items()}

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/office":
            con = connect()
            self.send_page(office_page(con))
            con.close()
            return
        if url.path == "/":
            con = connect()
            self.send_page(home_page(con))
            con.close()
        elif url.path == "/gateway":
            number = parse_qs(url.query).get("number", [""])[0]
            self.send_page(gateway_page(number))
        else:
            self.send_page("Not found", 404)

    def do_POST(self):
        if self.path == "/refund":
            form = self.form()
            con = connect()
            ok = refund(con, form.get("number"), form.get("rupees"))
            message = "Refund done" if ok else "Refund refused"
            self.send_page(office_page(con, message), 200 if ok else 400)
            con.close()
            return
        if self.path == "/webhook":
            size = int(self.headers.get("Content-Length", 0))
            con = connect()
            status = handle_webhook(con, self.rfile.read(size), self.headers.get("X-Signature", ""))
            con.close()
            return self.send_page("ok" if status == 200 else "error", status)
        if self.path == "/gateway/result":
            form = self.form()
            status = send_webhook(form.get("number"), form.get("action"))
            con = connect()
            row = con.execute("SELECT status FROM payments WHERE payment_number=?",
                              (form.get("number"),)).fetchone()
            con.close()
            result = row[0] if row and status == 200 else "failed"
            return self.send_page(f"<h1>Payment {result}</h1><a href='/'>Home</a>")
        if self.path != "/pay":
            return self.send_page("Not found", 404)
        con = connect()
        number = start_payment(con, self.form().get("booking_id"))
        con.close()
        if number is None:
            return self.send_page("Cannot pay this booking", 400)
        self.send_response(303)
        self.send_header("Location", "/gateway?number=" + number)
        self.end_headers()

if __name__ == "__main__":
    con = connect()
    if not con.execute("SELECT 1 FROM bookings").fetchone():
        with con:
            con.execute("INSERT INTO bookings (customer, amount_paise) VALUES ('Ravi', 50000)")
    con.close()
    print("Open http://127.0.0.1:8000")
    ThreadingHTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
