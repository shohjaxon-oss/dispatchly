"""Freight & Commercial Trucking Bilingual Glossary (Step 07).

Defines invariant domain terms that must remain preserved or mapped deterministically
across Uzbek, Russian, and English dispatch communications.
"""

from __future__ import annotations

# Invariant freight abbreviations and technical industry terms
INVARIANT_TERMS: set[str] = {
    "BOL",
    "POD",
    "Rate Con",
    "RateCon",
    "TONU",
    "Dry Van",
    "Reefer",
    "Flatbed",
    "Step Deck",
    "Lumper",
    "Detention",
    "Layover",
    "Deadhead",
    "Dock",
    "Appointment",
    "Appt",
    "Trailer",
    "Tractor",
    "Seal",
    "MC",
    "DOT",
    "ELD",
    "HOS",
    "Scale Ticket",
    "Cat Scale",
}

# Standard dispatch translations (uz <-> en and ru <-> en)
UZ_TO_EN_GLOSSARY: dict[str, str] = {
    "yuklash": "pickup",
    "tushirish": "delivery",
    "yetib keldim": "arrived",
    "yuklandim": "loaded",
    "jo'nadim": "departed",
    "yetkazdim": "delivered",
    "muammo": "issue / problem",
    "buzildim": "breakdown / mechanical failure",
    "avariya": "accident",
    "tirbandlik": "traffic congestion",
    "kechikaman": "running late",
    "kechikish": "delay",
    "kutish": "detention / waiting",
    "yoqilg'i": "fuel",
    "hujjat": "document / paper",
    "imzolandi": "signed",
    "muhr": "stamp / seal",
    "qabul qildim": "confirmed / accepted",
    "rad etildi": "refused",
    "manzil": "address",
    "omborda": "at warehouse",
    "navbat": "queue / line",
    "og'irlik": "weight",
    "harorat": "temperature",
    "yo'ldaman": "in transit / on route",
    "dam olyapman": "off duty / 10hr reset",
}

RU_TO_EN_GLOSSARY: dict[str, str] = {
    "погрузка": "pickup",
    "разгрузка": "delivery",
    "прибыл": "arrived",
    "загрузился": "loaded",
    "выехал": "departed",
    "доставил": "delivered",
    "проблема": "issue / problem",
    "поломка": "breakdown / mechanical failure",
    "авария": "accident",
    "пробка": "traffic congestion",
    "опаздываю": "running late",
    "задержка": "delay",
    "простой": "detention / waiting",
    "топливо": "fuel",
    "документ": "document / paper",
    "подписан": "signed",
    "печать": "stamp / seal",
    "принял": "confirmed / accepted",
    "отказ": "refused",
    "адрес": "address",
    "на складе": "at warehouse",
    "очередь": "queue / line",
    "вес": "weight",
    "температура": "temperature",
    "в пути": "in transit / on route",
    "отдыхаю": "off duty / 10hr reset",
}

EN_TO_UZ_GLOSSARY: dict[str, str] = {v: k for k, v in UZ_TO_EN_GLOSSARY.items()}
EN_TO_RU_GLOSSARY: dict[str, str] = {v: k for k, v in RU_TO_EN_GLOSSARY.items()}
