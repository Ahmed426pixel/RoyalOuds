"""The starting product data. The first time the site runs, these products are copied into the database; from
then on you change products, prices and sizes in the admin panel (/admin), not here.

HOUSE_SCENES below is tied to the house film's frames and stays here.

Every product has its own film in public/static/frames/<slug>/ (made by tools/build_media.py from the film and photo
you supply), and they are shown on the site in the order below: palest oil to darkest.

  film      the folder its film and logo are kept under (it stays the same if the product is renamed)
  faq       questions shown on its page
  oil       the colour of the oil, used for the glow around the bottle and for small accents
  n1 / n2   the name in two halves; n2 is set in italic (Oud *Kinam*)
  upright   True if the film was shot upright (9:16); on large screens it is then shown as a tall panel
  chapters  the words laid over the film; a and b are the frame numbers (1 to 240) where each one shows
"""

ATTARS = [
    dict(slug="french-jasmine", film="french-jasmine", name="French Jasmine", n1="French", n2="Jasmine", oil="#e8ad86", upright=False,
         kind="Pure jasmine oil", size="3 ml", price=16800, price_usd=60, edition=60,
         line="Pure jasmine oil, picked at first light and water-distilled in copper.",
         story="French Jasmine is built around flowers picked at first light, when they hold the most scent. They go into the copper still with water the same morning, and the oil is collected a drop at a time and rested until it turns soft and round. It opens green and dewy, then settles into a creamy, almost honeyed white floral that stays close to the skin.",
         top="Dew, green stems", heart="Jasmine grandiflorum", base="Soft musk, pale wood",
         faq=[
             ("What does French Jasmine smell like?", "Green and dewy in the first minutes, then a creamy white floral with a little honey. It is soft rather than sharp."),
             ("Is it for men or women?", "Both wear it. Alone it is a classic floral; over a touch of oud it turns warmer and darker."),
         ],
         chapters=[
             dict(a=10, b=80, title="Picked before the sun.", body="Jasmine gives up its scent for a few hours at dawn. We gather it then, one flower at a time."),
             dict(a=88, b=166, title="Honey, held in a petal.", body="Distilled in water the same morning, then rested in the dark until the green edge softens."),
         ]),
    dict(slug="indian-sandalwood", film="sandal-oud", name="Indian Sandalwood", n1="Indian", n2="Sandalwood", oil="#c9d43c", upright=False,
         kind="Pure sandalwood oil", size="3 ml", price=8500, price_usd=30, edition=40,
         line="Pure Indian sandalwood oil, green-gold, creamy and slow.",
         story="Indian Sandalwood is one wood and water, and nothing else: pale heartwood, shaved thin, distilled in copper over days and rested until the oil goes quiet. It opens creamy and pale, then slowly turns warm and golden on skin.",
         top="Fresh shavings, soft spice", heart="Creamy sandalwood", base="Warm resin, skin musk",
         faq=[
             ("What is Indian sandalwood oil used for?", "It is worn as an attar on skin and clothes. Its creamy, steady scent also makes it a good first layer under oud or jasmine."),
             ("Is this a blend with oud?", "No. It is sandalwood on its own, distilled with water, with nothing added."),
         ],
         chapters=[
             dict(a=10, b=80, title="Shaved thin, by hand.", body="Pale sandalwood heartwood, cut into curls so the oil gives itself up slowly."),
             dict(a=88, b=166, title="Green-gold in the light.", body="Distilled with water for days, then rested until it goes quiet."),
         ]),
    dict(slug="ceylon-oud", film="ceylon-oud", name="Ceylon Oud", n1="Ceylon", n2="Oud", oil="#e6a640", upright=True,
         kind="Sri Lankan oud oil", size="3 ml", price=57000, price_usd=200, edition=35,
         line="Pure Sri Lankan oud oil, smoke from a misty island forest drawn into gold.",
         story="Ceylon Oud begins with resin-rich wood from a misty Sri Lankan rainforest. The wood is soaked and distilled with water, and the oil is drawn off one drop at a time and rested in the dark until it is smooth and clear. It opens smoky and green, then settles into a soft, sweet, woody warmth that stays close to the skin.",
         top="Smoke, wet leaves", heart="Ceylon oud", base="Soft wood, warm amber",
         faq=[
             ("Where does Ceylon oud come from?", "From Sri Lanka, once called Ceylon, where agarwood forms in the local walla patta tree. Sri Lankan ouds are known for a softer, sweeter smoke."),
             ("How is it different from Silani Oud?", "Both are Sri Lankan. Ceylon Oud is greener and softer; Silani Oud is darker, sweeter and more resinous."),
         ],
         chapters=[
             dict(a=10, b=80, title="It begins with the rain.", body="Resin-rich wood from a misty island forest, soaked and warmed in water until the oil rises."),
             dict(a=88, b=166, title="Smoke, drawn into gold.", body="The oil comes over one drop at a time and rests in the dark until it runs clear."),
         ]),
    dict(slug="iranian-zafran", film="iranian-zafran", name="Iranian Zafran", n1="Iranian", n2="Zafran", oil="#ef5f22", upright=False,
         kind="Pure saffron oil", size="3 ml", price=5600, price_usd=20, edition=50,
         line="Pure saffron oil from the Iranian highlands, the colour of its threads.",
         story="Iranian Zafran starts with saffron grown on high, dry ground, where the crocus opens for a few weeks each autumn. The red threads are picked by hand, steeped in water and distilled slowly in copper into a clear oil. It opens warm and a little dry, then settles into a soft, honeyed saffron that glows on skin.",
         top="Saffron, dry spice", heart="Iranian saffron threads", base="Honey, soft amber",
         faq=[
             ("What does zafran attar smell like?", "Warm, dry and a little leathery, then softly honeyed, like saffron threads in warm milk."),
             ("Will saffron oil stain clothes?", "It can. Wear it on skin, or touch the inside of a collar rather than light cloth."),
         ],
         chapters=[
             dict(a=10, b=80, title="Three threads to a flower.", body="Saffron from the Iranian highlands, picked by hand in the few autumn weeks the crocus blooms."),
             dict(a=88, b=166, title="The colour of the threads.", body="Distilled with water and drawn off slowly. Nothing is added, not even colour."),
         ]),
    dict(slug="silani-oud", film="silani-oud", name="Silani Oud", n1="Silani", n2="Oud", oil="#de7d22", upright=False,
         kind="Sri Lankan oud oil", size="3 ml", price=57000, price_usd=200, edition=40,
         line="Pure Sri Lankan oud oil, gold drawn from dense, dark heartwood.",
         story="Silani Oud is the darker of our two Sri Lankan ouds. Dense, dark heartwood is soaked, then distilled with water until the resin gives up its oil, which is drawn off as fine gold and rested until it is smooth. It opens smoky and sweet, then settles into a deep, warm, resinous wood that stays close and lasts.",
         top="Smoke, sweet resin", heart="Silani oud", base="Dark wood, warm amber",
         faq=[
             ("What is Silani oud?", "Silani means from Sri Lanka. It is oud oil distilled from Sri Lankan agarwood; ours is made from the denser, darker heartwood."),
             ("How long does it last on skin?", "Oud oils are concentrated and stay close for hours. How long depends on your skin and the weather; on cloth it lasts longer."),
         ],
         chapters=[
             dict(a=10, b=80, title="Gold, hidden in black wood.", body="Water and slow heat wake the resin inside dense oud heartwood until it begins to run."),
             dict(a=88, b=166, title="One drop at a time.", body="Collected by hand, then rested until the oil is smooth and clear."),
         ]),
    dict(slug="oud-cambodi", film="oud-cambodi", name="Oud Cambodi", n1="Oud", n2="Cambodi", oil="#b8662c", upright=True,
         kind="Cambodian oud oil", size="3 ml", price=29000, price_usd=100, edition=30,
         line="Pure Cambodian oud oil, sweet and dark, years in the making.",
         story="Oud Cambodi is made from resin-rich heartwood that has spent years darkening inside the tree. The wood is distilled with water in copper over many days, and the oil is rested until it is smooth. It opens sweet and slightly fruity, then turns deep, warm and woody on skin.",
         top="Sweet resin, dried fruit", heart="Cambodian oud", base="Warm wood, soft amber",
         faq=[
             ("Why is Cambodian oud so popular?", "It is sweet and slightly fruity where some Indian ouds are sharp, so it is easy to wear and a good first pure oud."),
             ("When should I wear Oud Cambodi?", "Evenings, weddings, Eid and cool weather suit it best. One touch is enough for a room."),
         ],
         chapters=[
             dict(a=10, b=80, title="Deep in the heartwood.", body="Oud forms slowly inside the tree, where the resin gathers and darkens over many years."),
             dict(a=88, b=166, title="Sweet, dark and slow.", body="Distilled with water in copper for days, then rested until the oil is smooth."),
         ]),
    dict(slug="oud-kinam", film="oud-kinam", name="Oud Kinam", n1="Oud", n2="Kinam", oil="#c8331d", upright=False,
         kind="Aged oud oil", size="3 ml", price=85000, price_usd=300, edition=40,
         line="Pure aged kinam oud oil, almost black and red in the light.",
         story="Kinam is the name given to the darkest, densest grade of agarwood. The tree makes it slowly, in answer to an injury, and the resin is only ready after many years. We distil it with water in copper over several days and rest the oil until it stops changing. It opens smoky and resinous, then turns deep, sweet and woody on skin.",
         top="Smoke, bitter resin", heart="Aged kinam oud", base="Dark wood, warm amber",
         faq=[
             ("What is kinam oud?", "Kinam, also written kynam, is the densest and rarest grade of agarwood. It forms over many years and very little of it is found, which is why it costs the most."),
             ("Why is it almost black?", "The colour comes from the resin itself. Hold the bottle to the light and it shows deep red. No colour is added."),
         ],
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
    ("Gathered", "Flowers at first light, resin and wood chosen by hand.", "img/craft-1.webp"),
    ("Distilled", "With water and nothing else, in small copper stills, run for days.", "img/craft-2.webp"),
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


def by_film(folder):
    return next((a for a in ATTARS if a["film"] == folder), None)
