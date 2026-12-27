# Task 4: Online Payments with Webhooks and Refunds

## The way of the money

    [Customer]          [Your app]        [Pretend payment service]
        |--- click Pay ---->|                        |
        |                   | save "started"         |
        |<-- payment page --|                        |
        |------------- Pay now / Cancel ------------>|
        |                   |<-- signed /webhook ----|
        |                   | check signature        |
        |                   | set "paid"/"cancelled" |
        |<-- show result ---|                        |

Office -> app: refund (never more than the amount paid).
No real money is used.

## How to run
- App: `python app.py`, then open http://127.0.0.1:8000
- Office refunds: http://127.0.0.1:8000/office
- Tests: `python -m unittest -v`
