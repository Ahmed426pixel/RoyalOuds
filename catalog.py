"""The starting product data. The first time the site runs, these products are copied into the database; from
then on you change products, prices and sizes in the admin panel (/admin), not here.

HOUSE_SCENES below is tied to the house film's frames and stays here.

Every product has its own film in public/static/frames/<slug>/ (made by tools/build_media.py from the film and photo
you supply), and they are shown on the site in the order below: palest oil to darkest.

  oil       the colour of the oil, used for the glow around the bottle and for small accents
  n1 / n2   the name in two halves; n2 is set in italic (Oud *Kinam*)
  upright   True if the film was shot upright (9:16); on large screens it is then shown as a tall panel
  chapters  the words laid over the film; a and b are the frame numbers (1 to 240) where each one shows
"""

ATTARS = [
    dict(slug="french-jasmine", name="French Jasmine", n1="French", n2="Jasmine", oil="#e8ad86", upright=False,
         kind="Jasmine absolute", size="50 ml", price=450000, edition=60,
         line="Jasmine absolute, picked at first light and rested in crystal.",
         story="French Jasmine is built around flowers picked at first light, when they hold the most scent. They are steamed gently in copper, and the oil is collected a drop at a time and rested until it turns soft and round. It opens green and dewy, then settles into a creamy, almost honeyed white floral that stays close to the skin.",
         top="Dew, green stems", heart="Jasmine grandiflorum", base="Soft musk, pale wood",
         chapters=[
             dict(a=10, b=80, title="Picked before the sun.", body="Jasmine gives up its scent for a few hours at dawn. We gather it then, one flower at a time."),
             dict(a=88, b=166, title="Honey, held in a petal.", body="Steamed the same morning, then rested in the dark until the green edge softens."),
         ]),
    dict(slug="sandal-oud", name="Sandal Oud", n1="Sandal", n2="Oud", oil="#c9d43c", upright=False,
         kind="Sandalwood extrait", size="50 ml", price=750000, edition=40,
         line="Sandalwood extrait, green-gold and slow, the house's flagship.",
         story="Sandal Oud is the house's flagship: one sandalwood, distilled in copper over days and rested until the oil goes quiet. It opens creamy and pale, then slowly turns warm and golden on skin. There are forty in the edition. When they are gone, they are gone.",
         top="Fresh shavings, soft spice", heart="Creamy sandalwood", base="Warm resin, skin musk",
         chapters=[
             dict(a=10, b=80, title="Shaved thin, by hand.", body="Pale sandalwood heartwood, cut into curls so the oil gives itself up slowly."),
             dict(a=88, b=166, title="Green-gold in the light.", body="Distilled for days in copper, then rested until it goes quiet."),
         ]),
    dict(slug="ceylon-oud", name="Ceylon Oud", n1="Ceylon", n2="Oud", oil="#e6a640", upright=True,
         kind="Ceylon oud oil", size="30 ml", price=540000, edition=35,
         line="Ceylon oud oil, smoke from a misty island forest drawn into gold.",
         story="Ceylon Oud begins with resin-rich wood from a misty island rainforest. The resin is warmed until its smoke rises, then drawn off one drop at a time and rested in the dark until the oil is smooth and clear. It opens smoky and green, then settles into a soft, sweet, woody warmth that stays close to the skin.",
         top="Smoke, wet leaves", heart="Ceylon oud", base="Soft wood, warm amber",
         chapters=[
             dict(a=10, b=80, title="It begins with the rain.", body="Resin-rich wood from a misty island forest, warmed slowly until its smoke rises."),
             dict(a=88, b=166, title="Smoke, drawn into gold.", body="The oil comes over one drop at a time and rests in the dark until it runs clear."),
         ]),
    dict(slug="iranian-zafran", name="Iranian Zafran", n1="Iranian", n2="Zafran", oil="#ef5f22", upright=False,
         kind="Saffron pure oil", size="30 ml", price=380000, edition=50,
         line="Saffron pure oil from the Iranian highlands, the colour of its threads.",
         story="Iranian Zafran starts with saffron grown on high, dry ground, where the crocus opens for a few weeks each autumn. The red threads are picked by hand, steeped in copper and drawn off slowly into a clear oil. It opens warm and a little dry, then settles into a soft, honeyed saffron that glows on skin.",
         top="Saffron, dry spice", heart="Iranian saffron threads", base="Honey, soft amber",
         chapters=[
             dict(a=10, b=80, title="Three threads to a flower.", body="Saffron from the Iranian highlands, picked by hand in the few autumn weeks the crocus blooms."),
             dict(a=88, b=166, title="The colour of the threads.", body="Steeped in copper and drawn off slowly. Nothing is added to the colour."),
         ]),
    dict(slug="silani-oud", name="Silani Oud", n1="Silani", n2="Oud", oil="#de7d22", upright=False,
         kind="Silani oud oil", size="30 ml", price=590000, edition=40,
         line="Silani oud oil, gold drawn from dense, dark heartwood.",
         story="Silani Oud is built from dense, dark oud heartwood that has been slowly heated until the resin wakes. The oil is drawn off as fine gold, a little at a time, and rested until it is smooth. It opens smoky and sweet, then settles into a deep, warm, resinous wood that stays close and lasts.",
         top="Smoke, sweet resin", heart="Silani oud", base="Dark wood, warm amber",
         chapters=[
             dict(a=10, b=80, title="Gold, hidden in black wood.", body="Slow heat wakes the resin inside dense oud heartwood until it begins to run."),
             dict(a=88, b=166, title="One drop at a time.", body="Collected by hand, then rested until the oil is smooth and clear."),
         ]),
    dict(slug="oud-cambodi", name="Oud Cambodi", n1="Oud", n2="Cambodi", oil="#b8662c", upright=True,
         kind="Cambodian oud oil", size="30 ml", price=780000, edition=30,
         line="Cambodian oud oil, sweet and dark, years in the making.",
         story="Oud Cambodi is made from resin-rich heartwood that has spent years darkening inside the tree. The resin is warmed until it runs, then distilled in copper over many days and rested until the oil is smooth. It opens sweet and slightly fruity, then turns deep, warm and woody on skin.",
         top="Sweet resin, dried fruit", heart="Cambodian oud", base="Warm wood, soft amber",
         chapters=[
             dict(a=10, b=80, title="Deep in the heartwood.", body="Oud forms slowly inside the tree, where the resin gathers and darkens over many years."),
             dict(a=88, b=166, title="Sweet, dark and slow.", body="Warmed until it runs, distilled in copper for days, then rested until the oil is smooth."),
         ]),
    dict(slug="oud-kinam", name="Oud Kinam", n1="Oud", n2="Kinam", oil="#c8331d", upright=False,
         kind="Aged oud oil", size="50 ml", price=650000, edition=40,
         line="Aged kinam oud, almost black and red in the light.",
         story="Kinam is the name given to the darkest, densest grade of agarwood. The tree makes it slowly, in answer to an injury, and the resin is only ready after many years. We distil it in copper over several days and rest the oil until it stops changing. It opens smoky and resinous, then turns deep, sweet and woody on skin.",
         top="Smoke, bitter resin", heart="Aged kinam oud", base="Dark wood, warm amber",
         chapters=[
             dict(a=10, b=80, title="Smoke from the darkest wood.", body="Kinam is the densest grade of agarwood. A single chip, warmed, fills a room."),
             dict(a=88, b=166, title="Almost black. Red in the light.", body="Distilled slowly and rested for months, until the smoke settles into the oil."),
         ]),
]

for _i, _a in enumerate(ATTARS):
    _a["no"] = _i + 1

# The house film on the home page: one scene from each film, in the order above (see tools/build_media.py).
# a and b are the frames (1 to 240) where each product's name shows.
HOUSE_SCENES = [(1, 37), (38, 71), (72, 105), (106, 139), (140, 173), (174, 207), (208, 240)]
# The home film on phones and tablets (public/films/house-*.mp4, made by tools/build_videos.py) holds each scene longer.
# Seconds between which each name shows, in the same order; then the closing line. The opening title shows until 2.9.
HOUSE_VIDEO = [(3.1, 4.5), (4.75, 7.2), (7.5, 9.95), (10.25, 12.7), (13.0, 15.45), (15.75, 18.2), (18.5, 21.0)]
HOUSE_VIDEO_END = (21.2, 23.6)

CRAFT = [
    ("Gathered", "Flowers at first light, resin and wood from growers we have worked with for years.", "img/craft-1.webp"),
    ("Distilled", "Small copper stills, run for days. A lot is forty bottles at most.", "img/craft-2.webp"),
    ("Rested", "Months in glass, in the dark, until the oil stops changing.", "img/craft-3.webp"),
    ("Sealed", "Cut crystal and a cap of hammered silver, numbered by hand.", "img/craft-4.webp"),
]


def by_slug(slug):
    return next((a for a in ATTARS if a["slug"] == slug), None)


def next_of(slug):
    i = [a["slug"] for a in ATTARS].index(slug)
    return ATTARS[(i + 1) % len(ATTARS)]


def prev_of(slug):
    i = [a["slug"] for a in ATTARS].index(slug)
    return ATTARS[(i - 1) % len(ATTARS)]
