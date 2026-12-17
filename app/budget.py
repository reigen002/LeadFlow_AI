"""Display normalized values only when they can be read from the quoted budget."""

import re
from decimal import Decimal
from pydantic import BaseModel


class BudgetView(BaseModel):
    quote: str | None
    currency: str | None = None
    amount: Decimal | None = None
    lower: Decimal | None = None
    upper: Decimal | None = None


def budget_view(quote):
    view = BudgetView(quote=quote)
    if not quote:
        return view
    code = re.search(r"\b(USD|INR|GBP|EUR)\b", quote, re.I)
    symbols = {"₹": "INR", "£": "GBP", "€": "EUR"}
    view.currency = (
        code[1].upper()
        if code
        else next((v for k, v in symbols.items() if k in quote), None)
    )
    numbers = re.findall(
        r"(?<!\d)(\d[\d,]*(?:\.\d+)?)\s*(lakh[s]?|crore[s]?|[kKmM]\b)?", quote, re.I
    )
    scales = {
        "k": 1000,
        "m": 1000000,
        "lakh": 100000,
        "lakhs": 100000,
        "crore": 10000000,
        "crores": 10000000,
    }
    values = [
        Decimal(n.replace(",", "")) * scales.get(scale.lower(), 1)
        for n, scale in numbers
    ]
    if len(values) == 1:
        if re.search(r"\b(up to|at most|under|max(?:imum)?)\b", quote, re.I):
            view.upper = values[0]
        elif re.search(r"\b(at least|over|min(?:imum)?)\b", quote, re.I):
            view.lower = values[0]
        else:
            view.amount = values[0]
    elif (
        len(values) == 2
        and values[0] <= values[1]
        and re.search(r"[-–]|\bto\b", quote, re.I)
    ):
        view.upper = values[1]
        if bool(numbers[0][1]) == bool(numbers[1][1]):
            view.lower = values[0]
    return view
