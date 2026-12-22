"""Izdomāti sākumdati: 3 kameras, 6 brieži un 18 apmeklējumi. Īstu vietu un cilvēku šeit nav."""
# kods, nosaukums, baterija %, signāls, pēdējā saite pirms tik minūtēm
KAMERAS = [
    ("RDE-01", "Ozolu barotava", 80, "labs", 12),
    ("RDE-02", "Purva stiga", 34, "vājš", 60),
    ("RDE-03", "Meža pļava", 12, "nav", 540),
]
# numurs, klase, CIC no, CIC līdz, pirmoreiz redzēts, vai sekoju
BRIEZI = [
    (12, "pieaudzis bullis", 185, 201, "2023-09-14", True),
    (7, "pieaudzis bullis", 198, 224, "2024-09-02", True),
    (3, "pieaudzis bullis", 171, 189, "2025-09-21", False),
    (9, "pieaudzis bullis", 158, 178, "2026-10-03", False),
    (15, "jauns bullis", 136, 160, "2026-09-18", False),
    (4, "pieaudzis bullis", 191, 207, "2023-08-30", False),
]
# pirms tik minūtēm, kamera, suga, klase, skaits, MI drošība %, buļļa numurs, statuss, temperatūra, piezīme
APMEKLEJUMI = [
    (70, "RDE-02", "stirna", None, 1, 93, None, "automātiski", 2, ""),
    (145, "RDE-02", "staltbriedis", "pieaudzis bullis", 1, 74, 7, "jāpārbauda", 1, "Vai tas ir bullis Nr. 7?"),
    (168, "RDE-01", "staltbriedis", "pieaudzis bullis", 1, 97, 12, "automātiski", 1, ""),
    (255, "RDE-02", "alnis", None, 1, 76, None, "jāpārbauda", 0, ""),
    (380, "RDE-01", "mežacūka", None, 4, 95, None, "automātiski", 0, "Cūka ar sivēniem"),
    (515, "RDE-01", "staltbriedis", "govs", 1, 71, None, "jāpārbauda", -1, "Var būt arī stirna"),
    (660, "RDE-02", "lapsa", None, 1, 91, None, "automātiski", -1, ""),
    (925, "RDE-03", "staltbriedis", "govs", 3, 96, None, "automātiski", 2, "Govis ar teļu"),
    (1570, "RDE-01", "staltbriedis", "pieaudzis bullis", 1, 96, 3, "automātiski", 0, ""),
    (1655, "RDE-02", "stirna", None, 2, 94, None, "automātiski", -2, ""),
    (1740, "RDE-01", "jenotsuns", None, 1, 92, None, "automātiski", -2, ""),
    (1895, "RDE-01", "staltbriedis", "jauns bullis", 1, 94, 15, "automātiski", -1, ""),
    (1985, "RDE-02", "staltbriedis", "pieaudzis bullis", 1, 95, None, "automātiski", -1, "Bullis bez numura"),
    (2655, "RDE-01", "staltbriedis", "govs", 2, 95, None, "automātiski", 3, ""),
    (3020, "RDE-01", "staltbriedis", "pieaudzis bullis", 1, 98, 12, "automātiski", 0, ""),
    (3135, "RDE-03", "staltbriedis", "pieaudzis bullis", 1, 93, 9, "automātiski", -3, ""),
    (3300, "RDE-01", "mežacūka", None, 5, 97, None, "automātiski", -2, ""),
    (3725, "RDE-02", "staltbriedis", "pieaudzis bullis", 1, 96, 7, "automātiski", 1, ""),
]
