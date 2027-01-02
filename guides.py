"""The guides at /guides: plain answers to what people in Pakistan search for before they buy an oud or an attar.

Each guide can be edited in the admin (Pages and guides). In the text: "## " starts a heading, an empty line starts a
new paragraph, [words](/address) is a link to a page of this site, and {pricelist} is today's price of every oil.
  (address, short name for links, title on Google, description on Google, heading, text, questions)
"""
GUIDES = [
    dict(key="oud-price-in-pakistan", short="Oud price in Pakistan", seo="Oud Price in Pakistan 2027: Pure Oud Oil per 3 ml",
         desc="What pure oud oil costs in Pakistan today, per 3 ml, and why one bottle is a few hundred rupees and another is 85,000. With our own price list.",
         title="Oud price in Pakistan: what pure oil really costs",
         body="""In Pakistan you can buy something called oud for a few hundred rupees, and something else called oud for more than eighty thousand. Both bottles may hold 3 ml. The difference is what is in them.

## Our prices today, per 3 ml
{pricelist}

These are pure oils, distilled with water, with no chemical additions. Delivery is across Pakistan and you can pay cash on delivery. See them all in [the shop](/shop).

## Why pure oud is expensive
Oud is not simply a wood. It is the dark resin an agarwood tree makes, over many years, where it has been hurt. Most trees never make any. The wood that does carry resin has to be found, cleaned by hand, soaked and distilled for days, and a whole kilogram gives only a very small amount of oil.

The densest wood costs the most. That is why [Oud Kinam](/attar/oud-kinam) is the most expensive oil we sell, and why [Oud Cambodi](/attar/oud-cambodi) and the Sri Lankan ouds sit below it.

## What the cheap bottles are
Most low-priced oud attars are perfume oils: a carrier oil with aroma chemicals that smell like oud. Many smell pleasant and there is nothing wrong with wearing one. They are just not oud oil, and they should not be priced or described as if they were.

## How to compare two prices fairly
Compare the same size. 3 ml, 6 ml and 12 ml (one tola is about 12 ml) are the common ones, so divide the price by the millilitres first.

Ask how it was made. A seller of pure oud can tell you the origin and whether it was distilled with water or steam, or blended.

Ask to smell it. We arrange [private viewings](/#viewing), or you can message us on WhatsApp.""",
         faq=[("What is the price of 3 ml pure oud oil in Pakistan?", "With us, pure Cambodian and Sri Lankan oud oils and aged kinam are priced per 3 ml on this page, and the prices are kept up to date."),
              ("Why is kinam oud so expensive?", "Kinam is the densest and rarest grade of agarwood. Very little is found, and it gives little oil.")],
         products=["oud-kinam", "oud-cambodi", "silani-oud", "ceylon-oud"]),
    dict(key="how-to-check-pure-oud", short="How to check pure oud", seo="How to Check if Oud Oil Is Pure: 6 Simple Checks",
         desc="Six simple checks for pure oud oil at home: how it changes on skin, on paper and with time, what to ask the seller, and the tests that do not prove anything.",
         title="How to check if oud oil is pure",
         body="""No single home test proves that an oud is pure. Only a laboratory can do that. But a few simple checks together will tell you a lot.

## 1. Watch it change on skin
Pure oud moves. It may open smoky, sharp or even a little sour, then turn sweeter and woodier over the next hour. A blended oil usually smells much the same from the first minute to the last.

## 2. Give it a day on cloth
Touch a little to cotton and smell it the next morning. Real oud leaves a soft woody scent behind. Many synthetic oils leave something flat or soapy.

## 3. Look for alcohol
Pure oil feels like oil. If it is thin, feels cold and dries in seconds, there is alcohol in it.

## 4. Ask where the wood came from
Cambodian, Sri Lankan, Indian and kinam ouds all smell different. A seller who knows the oil will say which one it is.

## 5. Ask how it was distilled
Water distillation is the traditional way: wood and water in a still, and nothing else. All of [our oils](/shop) are made this way, with no chemical additions.

## 6. Be honest about the price
Nobody can sell 3 ml of pure oud for a few hundred rupees. Our guide to [oud prices in Pakistan](/guides/oud-price-in-pakistan) explains why.

## Tests that do not prove much
The freezer test and the water test are popular online. Some pure ouds thicken in the cold and others stay liquid, and every oil floats or sinks in its own way. Use them for interest, not as proof.""",
         faq=[("Does pure oud oil stain clothes?", "Dark ouds can mark light cloth. Touch the inside of a collar or cuff, or wear it on skin."),
              ("Does pure oud contain alcohol?", "No. Pure oud oil and traditional attars contain no alcohol.")],
         products=["oud-cambodi", "silani-oud", "oud-kinam"]),
    dict(key="types-of-oud", short="Types of oud", seo="Types of Oud: Kinam, Cambodian, Sri Lankan and Indian",
         desc="Kinam, Cambodi, Silani, Ceylon and Hindi oud explained in plain words: how each one smells, who it suits, and which to choose as your first pure oud.",
         title="Types of oud: kinam, Cambodian, Sri Lankan and Indian",
         body="""Oud takes its character from where the tree grew, how old the resin is and how the oil was distilled. These are the names you will meet most often in Pakistan.

## Kinam (kynam)
The densest and rarest grade of agarwood, rather than a country. The oil is dark and slow, bitter and smoky at first and then deep and sweet. People who already love oud usually end up here. Ours is [Oud Kinam](/attar/oud-kinam).

## Cambodian (Cambodi)
Sweet, slightly fruity and balsamic, with very little sharpness. It is the easiest pure oud to like and a good first one. See [Oud Cambodi](/attar/oud-cambodi).

## Sri Lankan (Silani or Ceylon)
In Sri Lanka agarwood forms in the local walla patta tree. The oils lean soft, sweet and smoky. We keep two: [Silani Oud](/attar/silani-oud), darker and more resinous, and [Ceylon Oud](/attar/ceylon-oud), greener and lighter.

## Indian (Hindi or Assami)
Strong, leathery and sometimes animalic at the start, much loved in the Gulf. We do not sell a Hindi oud at the moment.

## Which one should you choose?
For a first oud, choose Cambodi. For every day, Ceylon. For weddings and evenings, Silani or Cambodi. For a collector, Kinam.

If oud feels like too much, start with an attar: [French Jasmine](/attar/french-jasmine), [Iranian Zafran](/attar/iranian-zafran) or [Indian Sandalwood](/attar/indian-sandalwood).""",
         faq=[("Which oud is best for beginners?", "Cambodian oud. It is sweet and smooth, with little of the sharpness some ouds open with."),
              ("Is Silani oud the same as Ceylon oud?", "Both names mean oud from Sri Lanka. We use them for two different oils: Silani is darker and more resinous, Ceylon is greener and softer.")],
         products=["oud-kinam", "oud-cambodi", "silani-oud", "ceylon-oud"]),
    dict(key="oud-attar-or-perfume", short="Oud, attar or perfume?", seo="Oud vs Attar vs Perfume: What Is the Difference?",
         desc="Oud, attar and perfume are not the same thing. What each one is made of, which has alcohol, which lasts longer, and which suits you.",
         title="Oud, attar or perfume: what is the difference?",
         body="""The three words are often mixed up in shops. Here is the short version.

## Oud
One material: the oil distilled from resin-rich agarwood. When a bottle says pure oud, there should be nothing else in it.

## Attar
The traditional name for a perfume oil distilled from a plant, such as jasmine, rose, sandalwood or saffron. An oud oil can be called an attar, but most attars are not oud. A true attar has no alcohol.

## Perfume (spray)
Scented oils thinned with alcohol so they can be sprayed. It spreads further in the first hour and fades sooner. An oud perfume usually contains a small amount of oud, or a scent that imitates it.

## Which lasts longer?
Oils. They sit close to the skin and fade slowly, and on cloth they can stay until the next day. A spray is louder and shorter.

## Which should you buy?
If you pray in what you wear and prefer no alcohol, choose an attar or a pure oud. If you like a scent that people notice across a room for an hour, choose a spray. Many people wear a pure oil underneath and a spray on top.

Our seven are all pure oils: four ouds and three attars, distilled with water. They are in [the shop](/shop).""",
         faq=[("Is attar alcohol free?", "A traditional attar is an oil and contains no alcohol. Ours contain none."),
              ("Is attar stronger than perfume?", "It is more concentrated, but it stays closer to the skin. It lasts longer and travels less far.")],
         products=["indian-sandalwood", "french-jasmine", "oud-cambodi"]),
    dict(key="how-to-wear-attar", short="How to wear attar", seo="How to Apply Attar and Oud Oil So It Lasts",
         desc="Where to put attar and oud oil, how much to use, how to make it last longer, how to layer it, and how to store the bottle.",
         title="How to wear attar and oud oil",
         body="""Pure oil is strong, and a 3 ml bottle lasts for months when it is used well.

## Where to put it
The wrists, the sides of the neck, behind the ears and the inside of the elbow. These places are warm and help the oil open. For clothes, touch the inside of a collar or cuff.

## How much
One touch of the glass applicator for each spot. Two spots are enough for the office, three or four for a wedding.

## Do not rub
Rubbing warms the oil too fast and you lose the opening. Touch it on, and leave it for ten minutes before you decide whether you like it.

## Make it last longer
Put it on clean skin straight after a shower, or over a little plain, unscented cream. Dry skin drinks oil and lets go of the scent sooner.

## Layering
Sandalwood goes under almost anything. Try [Indian Sandalwood](/attar/indian-sandalwood) first with a touch of [French Jasmine](/attar/french-jasmine) over it, or [Iranian Zafran](/attar/iranian-zafran) with a pure oud.

## Keep the bottle well
Close the cap tightly and keep it upright, cool and away from the sun. Good oud gets rounder with age.

## Be careful
Patch test on the inside of your arm before first wear. Pure oils are for the outside of the body only, and away from the eyes.""",
         faq=[("How many drops of attar should I use?", "One touch of the applicator per spot, on two to four spots."),
              ("How long does a 3 ml bottle last?", "With two or three touches a day, usually a few months.")],
         products=["indian-sandalwood", "iranian-zafran", "french-jasmine"]),
    dict(key="best-attar-for-men-and-women", short="Choosing an attar or a gift", seo="Best Attar for Men and Women in Pakistan: How to Choose",
         desc="How to choose an attar or oud for yourself or as a gift in Pakistan: for men, for women, for summer, winter, weddings and Eid, at every price.",
         title="Choosing an attar: for him, for her, and as a gift",
         body="""There is no rule about which attar is for men and which is for women. These are simply the choices people are happiest with.

## For men
[Oud Cambodi](/attar/oud-cambodi) is the easiest to wear every week. [Silani Oud](/attar/silani-oud) is smokier, and [Indian Sandalwood](/attar/indian-sandalwood) is calm enough for the office and the mosque.

## For women
[French Jasmine](/attar/french-jasmine) is soft and floral. [Iranian Zafran](/attar/iranian-zafran) is warm and a little sweet, and lovely with a touch of oud in winter.

## By season
In summer, keep to jasmine and sandalwood. In winter, oud and saffron come into their own.

## For a wedding or Eid
Choose something that lasts the evening: Cambodi, Silani or Kinam. Put it on an hour before you leave.

## As a gift
If you do not know their taste, sandalwood and Cambodi are the safest. For someone who already loves oud, [Oud Kinam](/attar/oud-kinam) is the one they will remember. Every bottle comes in its presentation box.

## By budget
{pricelist}

Each price is for 3 ml, delivered anywhere in Pakistan with cash on delivery. All seven are in [the shop](/shop).""",
         faq=[("Which attar is best for daily use?", "Indian Sandalwood or French Jasmine: both are soft and stay close to the skin."),
              ("Which oud makes the best gift?", "Oud Cambodi for most people, and Oud Kinam for someone who already collects oud.")],
         products=["oud-cambodi", "french-jasmine", "iranian-zafran", "oud-kinam"]),
]
BY_KEY = {g["key"]: g for g in GUIDES}
