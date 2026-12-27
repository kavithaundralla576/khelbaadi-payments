import html
from decimal import Decimal

def refund(con, number, rupees):
    try:
        amount = Decimal(rupees) * 100
        paise = int(amount)
    except (ArithmeticError, ValueError, TypeError):
        return False
    if paise != amount or not 0 < paise <= 10**12:
        return False
    with con:
        done = con.execute(
            "UPDATE payments SET refunded_paise = refunded_paise + ? "
            "WHERE payment_number=? AND status='paid' "
            "AND refunded_paise + ? <= amount_paise",
            (paise, number, paise))
    return done.rowcount == 1

def office_page(con, message=""):
    out = f"<h1>Office</h1><p><b>{message}</b></p>"
    rows = con.execute(
        "SELECT payment_number, amount_paise, refunded_paise "
        "FROM payments WHERE status='paid'").fetchall()
    for number, paid, back in rows:
        n = html.escape(number)
        out += (f"<p>{n}: paid Rs {paid/100:.2f}, refunded Rs {back/100:.2f}</p>"
                f"<form method='post' action='/refund'>"
                f"<input type='hidden' name='number' value='{n}'>"
                f"Rs <input name='rupees' type='number' step='0.01'> "
                f"<button>Refund</button></form>")
    return out
