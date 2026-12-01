"""Reviewed district crop-system evidence, independent of production frequency.

These 2011 contingency plans describe farming systems, not current field conditions.
An absent entry means unverified coverage. It never means a crop is impossible.
"""

REGIONS = {
    ("karnataka", "raichur"): {
        "name": "Raichur",
        "source": "https://icar-crida.res.in/CP/Karnataka/UAS,%20Raichur/KA10-Raichur%203.2.2011.pdf",
        "year": 2011,
        "systems": {
            ("chickpea", "Rabi"): {
                "soils": ("Black",), "page": 19,
                "description": "Rainfed chickpea on medium-to-deep black soil with conserved root-zone moisture.",
                "sowing": "October to November in the district rainfed reference, subject to establishment moisture.",
            },
            ("pigeonpeas", "Kharif"): {
                "soils": ("Red", "Black"), "page": 19,
                "description": "Pigeon pea in black soil or red clay loam.",
                "sowing": "July in the district rainfed reference, subject to establishment moisture.",
            },
            ("blackgram", "Kharif"): {
                "soils": ("Red", "Black"), "page": 19,
                "description": "Black gram with pigeon pea in black soil or red clay loam. Sole-crop management needs local confirmation.",
            },
            ("mungbean", "Kharif"): {
                "soils": ("Red", "Black"), "page": 19,
                "description": "Green gram with pigeon pea in black soil or red clay loam. Sole-crop management needs local confirmation.",
            },
        },
    },
    ("karnataka", "kalaburagi"): {
        "name": "Kalaburagi (Gulbarga)",
        "source": "https://www.icar-crida.res.in/CP-2012/statewiseplans/Karnataka%20(Pdf)/UAS,%20Raichur/KA8-Gulbarga%203.2.2011.pdf",
        "year": 2011,
        "systems": {
            ("chickpea", "Rabi"): {
                "soils": ("Black",), "page": 15,
                "description": "Rainfed chickpea on medium-to-deep black soil with conserved root-zone moisture.",
            },
            ("pigeonpeas", "Kharif"): {
                "soils": ("Red", "Black"), "page": 13,
                "description": "Pigeon pea in black soil or red clay loam.",
            },
            ("blackgram", "Kharif"): {
                "soils": ("Red", "Black"), "page": 13,
                "description": "Black gram with pigeon pea in black soil or red clay loam. Sole-crop management needs local confirmation.",
            },
            ("mungbean", "Kharif"): {
                "soils": ("Red", "Black"), "page": 13,
                "description": "Green gram with pigeon pea in black soil or red clay loam. Sole-crop management needs local confirmation.",
            },
        },
    },
}


def regional_system(state, district, crop, season):
    region = REGIONS.get((state, district))
    if region is None:
        return None
    system = region["systems"].get((crop, season))
    if system is None:
        return None
    return {
        **system, "district": region["name"], "year": region["year"],
        "source": region["source"] + "#page=" + str(system["page"]),
    }
