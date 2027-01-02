"""Every piece of wording on the public site, with its default.

The admin panel (Site text) lists these by group. Whatever is saved there replaces the default; clearing a field
brings the default back. Kinds:
  line   one line of plain text
  text   a paragraph of plain text
  rich   like line, but *words between stars* are set in italic (the gold accent on headings)

Placeholders that are filled in automatically (only where the label mentions them):
  {brand} store name   {count} number of products   {name} product name   {n} a number
  {first} customer's first name   {order} order number   {total} order total   {amount} an amount   {year} this year
  {whatsapp} the WhatsApp number   {courier} the delivery company (Daewoo Fastex)
"""

GROUPS = [
    ("Navigation and menu", [
        ("nav.film", "Top bar: link to the film", "The film", "line"),
        ("nav.collection", "Top bar: link to the collection", "Collection", "line"),
        ("nav.shop", "Top bar: link to the shop", "Shop", "line"),
        ("nav.craft", "Top bar: link to the craft", "Craft", "line"),
        ("nav.cta", "Top bar: viewing button", "Private viewing", "line"),
        ("nav.bag", "Top bar: bag button", "Bag", "line"),
        ("menu.film", "Phone menu: film", "The house film", "line"),
        ("menu.collection", "Phone menu: collection", "The collection", "line"),
        ("menu.shop", "Phone menu: shop", "Shop all", "line"),
        ("menu.craft", "Phone menu: craft", "The craft", "line"),
        ("menu.viewing", "Phone menu: viewing", "Private viewing", "line"),
        ("menu.whatsapp", "Phone menu: WhatsApp link", "WhatsApp", "line"),
        ("menu.support", "Floating WhatsApp button", "WhatsApp us", "line"),
        ("menu.support_msg", "Message the WhatsApp button starts with", "Hello, I have a question about your ouds.", "line"),
    ]),
    ("Google and search engines", [
        ("meta.description", "Home page description on Google (about 150 characters)", "Pure water-distilled oud oil and attar in Pakistan, 0% chemicals: Kinam, Cambodian and Sri Lankan oud, sandalwood, jasmine, saffron. Cash on delivery.", "text"),
        ("seo.home_title", "Home page title on Google (under 60 characters)", "Pure Oud Oil & Attar Online in Pakistan | {brand}", "line"),
        ("seo.shop_title", "Shop page title on Google", "Buy Oud & Attar Online in Pakistan | Shop {brand}", "line"),
        ("seo.shop_desc", "Shop page description on Google ({names} = the product names)", "Oud and attar prices in Pakistan per 3 ml: {names}. Pure water-distilled oils, 0% chemicals, cash on delivery.", "text"),
        ("seo.product_title", "Product page title on Google ({name}, {size}, {brand})", "{name} ({size}) Price in Pakistan | {brand}", "line"),
        ("seo.product_desc", "Product page description on Google ({name}, {line}, {size}, {price})", "{line} {size}, {price}. Water-distilled, 0% chemicals. Cash on delivery across Pakistan.", "text"),
        ("seo.oud_title", "Oud page (/oud) title on Google", "Pure Oud Oil in Pakistan: 3 ml Prices | {brand}", "line"),
        ("seo.oud_desc", "Oud page description on Google", "Pure oud oil in Pakistan: Oud Kinam, Cambodian oud and Sri Lankan oud, water-distilled with 0% chemicals. 3 ml bottles, cash on delivery.", "text"),
        ("seo.attar_title", "Attar page (/attar) title on Google", "Pure Attar in Pakistan: Jasmine, Sandalwood, Zafran | {brand}", "line"),
        ("seo.attar_desc", "Attar page description on Google", "Alcohol-free pure attar in Pakistan: French Jasmine, Indian Sandalwood and Iranian Zafran. Water-distilled, 0% chemicals, 3 ml, cash on delivery.", "text"),
        ("seo.guides_title", "Guides page title on Google", "Oud and Attar Guides: Prices, Types, How to Check | {brand}", "line"),
        ("seo.guides_desc", "Guides page description on Google", "Plain guides to oud and attar in Pakistan: what pure oud costs, how to check it, the types of oud, and how to wear it.", "text"),
        ("seo.legal_desc", "Policy pages description on Google ({title})", "{title} for {brand}: oud oil and attar delivered across Pakistan by {courier}.", "text"),
    ]),
    ("Purity: 0% chemicals", [
        ("pure.badge", "Short line on product pages and in the shop", "0% chemicals. Pure water-distilled oil.", "line"),
        ("pure.label", "Home page section: label", "Our promise", "line"),
        ("pure.title", "Home page section: title", "0% chemical additions. *Pure water-distilled oils.*", "rich"),
        ("pure.text", "Home page section: text", "Wood or flower goes into the still with water, and nothing else does. No chemical additions, no carrier oil, no alcohol, no colour. What rises with the steam is what you wear.", "text"),
        ("pure.p1", "Point 1", "0% chemicals", "line"),
        ("pure.p1t", "Point 1: text", "Nothing is added at any step, before or after the still.", "line"),
        ("pure.p2", "Point 2", "Water-distilled", "line"),
        ("pure.p2t", "Point 2: text", "The old way: copper, water, a low fire and several days.", "line"),
        ("pure.p3", "Point 3", "Pure oil", "line"),
        ("pure.p3t", "Point 3: text", "Not thinned and not blended. 3 ml is 3 ml of oil.", "line"),
    ]),
    ("Home page: about oud (for Google)", [
        ("about.label", "Label", "Oud and attar", "line"),
        ("about.title", "Title", "Pure oud oil and attar, *online in Pakistan*", "rich"),
        ("about.p1", "First paragraph", "{brand} makes oud oil and attar the slow way: aged agarwood and rare flowers, distilled with water in small copper stills, with 0% chemical additions, then rested in the dark and sealed by hand in crystal. The collection runs from soft French jasmine and Iranian saffron (zafran) attar to Indian Sandalwood, Ceylon oud, Silani oud, Cambodian oud and Oud Kinam, the deepest of them all.", "text"),
        ("about.p2", "Second paragraph", "Order online from anywhere in Pakistan, from Lahore, Karachi and Islamabad to Rawalpindi, Faisalabad, Multan, Peshawar and Sargodha. Every order is delivered by {courier}. Pay cash on delivery, or by bank transfer and send us the screenshot on WhatsApp. For men and women, for every day, weddings, Eid and gifts.", "text"),
    ]),
    ("Questions and answers (FAQ)", [
        ("faq.label", "Label", "Questions", "line"),
        ("faq.title", "Title", "Oud and attar, *answered*", "rich"),
        ("faq.q1", "Question 1", "What is oud?", "line"),
        ("faq.a1", "Answer 1", "Oud is the dark, fragrant resin that forms inside agarwood trees. Distilled into an oil, it is one of the oldest and most precious perfume materials in the world, worn across Pakistan, South Asia and the Gulf.", "text"),
        ("faq.q2", "Question 2", "What is the difference between oud and attar?", "line"),
        ("faq.a2", "Answer 2", "Attar is the traditional name for a perfume oil distilled from flowers, woods, spices or resins. Oud is one of those materials. Oud Kinam, Oud Cambodi, Silani Oud and Ceylon Oud are oud oils; French Jasmine, Iranian Zafran and Indian Sandalwood are attars of jasmine, saffron and sandalwood.", "text"),
        ("faq.q3", "Question 3", "How do I apply oud or attar?", "line"),
        ("faq.a3", "Answer 3", "Touch the glass applicator to your wrists, the side of your neck, behind the ears or to your clothes. Do not rub it in; let it warm on the skin. One or two touches are enough. Patch test before first wear.", "text"),
        ("faq.q4", "Question 4", "How long does oud oil last?", "line"),
        ("faq.a4", "Answer 4", "Oud oils are concentrated, so a little goes a long way and the scent stays close for hours. How long exactly depends on the oil, your skin and the weather.", "text"),
        ("faq.q5", "Question 5", "Do you deliver all over Pakistan?", "line"),
        ("faq.a5", "Answer 5", "Yes. Every order is sent by {courier} to any city in Pakistan, including Lahore, Karachi, Islamabad, Rawalpindi, Faisalabad, Multan, Peshawar, Sialkot, Gujranwala, Quetta and Sargodha. Orders usually leave within two working days of confirmation.", "text"),
        ("faq.q6", "Question 6", "How can I pay?", "line"),
        ("faq.a6", "Answer 6", "Two ways: cash on delivery, paid to the {courier} courier when your parcel arrives, or bank transfer to our account, shown after you order. After a bank transfer, send the payment screenshot on WhatsApp to {whatsapp}.", "text"),
        ("faq.q7", "Question 7", "Are your ouds original and pure?", "line"),
        ("faq.a7", "Answer 7", "Yes. Every oil is distilled with water in copper, with 0% chemical additions, no carrier oil and no alcohol, then rested and bottled by hand. You can smell any of them before you decide: book a private viewing or message us on WhatsApp.", "text"),
        ("faq.q8", "Question 8", "Which oud should I choose?", "line"),
        ("faq.a8", "Answer 8", "For a deep, dark oud, choose Oud Kinam or Oud Cambodi. For something warm and smoky, Silani Oud or Ceylon Oud. For a softer attar, French Jasmine, Iranian Zafran or Indian Sandalwood. Every bottle comes in its presentation box, so each one makes a fine gift.", "text"),
        ("faq.q9", "Question 9", "What sizes do you sell?", "line"),
        ("faq.a9", "Answer 9", "3 ml bottles. Each product page shows its price in rupees and in US dollars.", "text"),
        ("faq.q10", "Question 10", "Can I return an oud?", "line"),
        ("faq.a10", "Answer 10", "Unopened, sealed bottles can be returned within 7 days of delivery. If an item arrives damaged or is not the one you ordered, message us within 48 hours with photographs and we will replace it or refund you.", "text"),
        ("faq.q11", "Question 11 (leave empty to hide)", "What is the price of oud in Pakistan?", "line"),
        ("faq.a11", "Answer 11 ({prices} = the price of every oil)", "Our prices for 3 ml of pure oil today: {prices}.", "text"),
        ("faq.q12", "Question 12 (leave empty to hide)", "", "line"),
        ("faq.a12", "Answer 12", "", "text"),
    ]),
    ("Home page: the opening film", [
        ("home.hero_label1", "Small label, first part", "Maison d'attar", "line"),
        ("home.hero_label2", "Small label, second part", "Seven oils", "line"),
        ("home.hero_line1", "Big title, first line", "Seven oils.", "rich"),
        ("home.hero_line2", "Big title, second line", "*One* crystal flacon.", "rich"),
        ("home.hero_sub", "Sentence under the title", "Pure water-distilled oils with 0% chemicals, rested in the dark and sealed by hand under a cap of hammered silver.", "text"),
        ("common.scroll_film", "Link to a product's film", "Scroll its film", "line"),
        ("common.watch_film", "The same link on phones, where films play by themselves", "Watch its film", "line"),
        ("home.end_label", "Label when the film ends", "The collection", "line"),
        ("home.end_title", "Title when the film ends", "Seven, *numbered* by hand.", "rich"),
        ("common.hint_fine", "Scroll hint on computers", "Scroll to play the film", "line"),
        ("common.hint_touch", "Scroll hint on phones", "Scroll to see more", "line"),
    ]),
    ("Home page: sections", [
        ("home.statement", "Big statement after the film", "Every oil we make is distilled with water in copper, with nothing added, rested in the dark and sealed by hand in one crystal flacon under a cap of hammered silver.", "text"),
        ("home.coll_label", "Collection label ({count} = number of products)", "The collection", "line"),
        ("home.coll_count", "Collection count ({count})", "{count} attars", "line"),
        ("home.coll_title", "Collection title", "Seven oils, *one flacon*", "rich"),
        ("common.edition_of", "Edition line ({n} = edition size)", "Edition of {n}", "line"),
        ("home.craft_label", "Craft label", "The craft", "line"),
        ("home.craft_title", "Craft title", "From wood and flower *to crystal*", "rich"),
        ("home.index_label", "Index label", "Index", "line"),
        ("home.index_title", "Index title", "All *seven*", "rich"),
        ("home.viewing_title", "Viewing section title", "Smell all seven, at home.", "line"),
        ("home.viewing_text", "Viewing section text", "We bring the seven flacons to you and leave a sample of the one you choose. Or order straight from the shop: delivered by {courier}, with cash on delivery or bank transfer.", "text"),
    ]),
    ("Product pages", [
        ("pdp.size", "Fact label: size", "Size", "line"),
        ("pdp.sizes", "Size value when there are several ({n})", "{n} sizes", "line"),
        ("pdp.edition", "Fact label: edition", "Edition", "line"),
        ("pdp.flacons", "Edition value ({n})", "{n} flacons", "line"),
        ("pdp.price", "Fact label: price", "Price", "line"),
        ("pdp.from", "Before the lowest price when there are several sizes", "From", "line"),
        ("pdp.opens", "Note label: top", "Opens", "line"),
        ("pdp.heart", "Note label: heart", "Heart", "line"),
        ("pdp.stays", "Note label: base", "Stays", "line"),
        ("pdp.buy_btn", "Button when the film ends", "Order now", "line"),
        ("pdp.ask_whatsapp", "WhatsApp link", "Ask on WhatsApp", "line"),
        ("pdp.whatsapp_msg", "WhatsApp message ({name})", "Hello, I would like to ask about {name}.", "line"),
        ("pdp.back", "Back link on the film", "The collection", "line"),
        ("pdp.oil_label", "Story label", "The oil", "line"),
        ("rev.label", "Reviews: small label", "Reviews", "line"),
        ("rev.title", "Reviews: title ({name})", "What people say about {name}", "line"),
        ("rev.empty", "Reviews: when there are none yet", "No reviews yet. Be the first to write one.", "line"),
        ("rev.form", "Reviews: form title", "Write a review", "line"),
        ("rev.name", "Reviews: name box", "Your name", "line"),
        ("rev.body", "Reviews: review box", "Your review", "line"),
        ("rev.public", "Reviews: note under the form", "We check every review before it goes up. Approved reviews show here with your name, your photos and a verified mark.", "line"),
        ("rev.submit", "Reviews: button", "Send review", "line"),
        ("rev.sending", "Reviews: button while sending", "Sending", "line"),
        ("rev.thanks", "Reviews: thank you", "Thank you. We check every review first; yours will show here, marked verified, once it is approved.", "line"),
        ("rev.verified", "Reviews: verified line above the list", "Verified reviews", "line"),
        ("rev.verified_note", "Reviews: what verified means", "Every review here was checked and approved by {brand} before it was published.", "text"),
        ("rev.badge", "Reviews: the mark on each review", "Verified", "line"),
        ("rev.stars", "Reviews: stars box", "Your rating", "line"),
        ("rev.photos", "Reviews: photo button", "Add photos", "line"),
        ("rev.photos_note", "Reviews: photo note", "Up to 3, JPG, PNG or WebP (optional)", "line"),
        ("pdp.faq", "Product questions: title ({name})", "About {name}", "line"),
        ("rev.more", "Reviews: button that shows the rest", "Show all reviews", "line"),
        ("rev.error", "Reviews: when something goes wrong", "Your review could not be sent. Please try again.", "line"),
        ("pdp.next", "Next product label", "Next", "line"),
        ("pdp.viewing_title", "Viewing title ({name})", "Smell {name} before you decide.", "line"),
        ("pdp.viewing_text", "Viewing text", "We bring the flacon to you, with the others if you like, so you can try it on your own skin.", "text"),
    ]),
    ("Ordering a product", [
        ("buy.label", "Label above the order box", "Order", "line"),
        ("buy.size", "Size chooser", "Choose a size", "line"),
        ("buy.qty", "Quantity", "Quantity", "line"),
        ("buy.add", "Add button", "Add to bag", "line"),
        ("buy.now", "Buy button", "Buy now", "line"),
        ("buy.sold_out", "When out of stock", "Sold out", "line"),
        ("buy.low", "Low stock ({n})", "Only {n} left", "line"),
        ("buy.added", "After adding", "Added to your bag", "line"),
        ("buy.note", "Note under the buttons", "Delivered across Pakistan by {courier}. Pay cash on delivery, or by bank transfer and send us the screenshot on WhatsApp.", "text"),
        ("buy.courier", "Delivery line next to the courier logo", "Delivered by", "line"),
    ]),
    ("Shop page", [
        ("shop.label", "Label", "Order online", "line"),
        ("shop.title", "Title", "All seven, *to your door*", "rich"),
        ("shop.intro", "Introduction", "Choose an oil and a size. {courier} delivers it anywhere in Pakistan. Pay cash on delivery, or by bank transfer and send us the screenshot on WhatsApp.", "text"),
        ("shop.film", "Link to the film", "Watch its film", "line"),
        ("shop.details", "Link to a product without a film", "See details", "line"),
    ]),
    ("Oud, attar and guide pages", [
        ("oud.title", "Oud page: title", "Pure oud oil *in Pakistan*", "rich"),
        ("oud.intro", "Oud page: introduction", "Four pure ouds: aged kinam, Cambodian, and two from Sri Lanka. Each is distilled with water in copper, with 0% chemical additions, and sold in 3 ml crystal bottles. {courier} delivers anywhere in Pakistan, and you can pay in cash at the door.", "text"),
        ("attar.title", "Attar page: title", "Pure attar *in Pakistan*", "rich"),
        ("attar.intro", "Attar page: introduction", "Three alcohol-free attars: French jasmine, Indian sandalwood and Iranian zafran (saffron). One plant and water in each, and nothing else. 3 ml crystal bottles, delivered by {courier} with cash on delivery.", "text"),
        ("guides.label", "Guides: label", "Guides", "line"),
        ("guides.title", "Guides: title", "Oud and attar, *in plain words*", "rich"),
        ("guides.intro", "Guides: introduction", "What pure oud costs, how to check it, which one to choose and how to wear it.", "text"),
        ("guides.products", "Guides: title above the products", "In this guide", "line"),
        ("foot.guides", "Footer: guides column title", "Good to know", "line"),
    ]),
    ("Bag", [
        ("bag.title", "Title", "Your bag", "line"),
        ("bag.empty", "When empty", "Your bag is empty.", "line"),
        ("bag.browse", "Link when empty", "Browse the collection", "line"),
        ("bag.remove", "Remove link", "Remove", "line"),
        ("bag.subtotal", "Subtotal", "Subtotal", "line"),
        ("bag.delivery", "Delivery", "Delivery", "line"),
        ("bag.free", "Free delivery value", "Free", "line"),
        ("bag.free_over", "Free delivery note ({amount})", "Free delivery on orders over {amount}", "line"),
        ("bag.total", "Total", "Total", "line"),
        ("bag.checkout", "Checkout button", "Checkout", "line"),
        ("bag.close", "Close button", "Close", "line"),
    ]),
    ("Checkout", [
        ("co.title", "Page title", "Checkout", "line"),
        ("co.details", "Heading: details", "Your details", "line"),
        ("co.name", "Field: name", "Full name", "line"),
        ("co.phone", "Field: phone", "Phone or WhatsApp", "line"),
        ("co.email", "Field: email", "Email (for your receipt, optional)", "line"),
        ("co.address_h", "Heading: address", "Delivery address", "line"),
        ("co.city", "Field: city", "City", "line"),
        ("co.address", "Field: address", "House, street and area", "line"),
        ("co.notes", "Field: notes", "Delivery notes (optional)", "line"),
        ("co.pay_h", "Heading: payment", "Payment", "line"),
        ("co.cod", "Cash on delivery: name", "Cash on delivery", "line"),
        ("co.cod_note", "Cash on delivery: note", "Delivered by {courier}. Pay the courier in cash when your parcel arrives.", "text"),
        ("co.cod_limit", "Cash on delivery not available ({amount})", "Cash on delivery is available for orders up to {amount}.", "line"),
        ("co.bank", "Bank transfer: name", "Bank transfer", "line"),
        ("co.bank_note", "Bank transfer: note", "Transfer the total to our bank account, then send the payment screenshot on WhatsApp to {whatsapp}. We send your order by {courier} as soon as it is confirmed.", "text"),
        ("co.courier", "Delivery box: heading", "Delivery", "line"),
        ("co.courier_note", "Delivery box: text", "Your order is delivered by {courier} to your door, anywhere in Pakistan. We call or WhatsApp you to confirm it before it leaves.", "text"),
        ("co.summary", "Heading: summary", "Your order", "line"),
        ("co.place", "Button: place order", "Place order", "line"),
        ("co.placing", "Button while sending", "Placing your order", "line"),
        ("co.agree", "Line under the button", "By placing this order you agree to our terms of sale.", "text"),
    ]),
    ("Order confirmation", [
        ("ord.title", "Title ({first})", "Thank you, {first}.", "line"),
        ("ord.number", "Order number label", "Order number", "line"),
        ("ord.cod", "Cash on delivery message ({order}, {total})", "Your order {order} is placed. We will call or WhatsApp you to confirm it, then send it by {courier}. Please keep {total} ready in cash for the courier.", "text"),
        ("ord.bank", "Bank transfer message ({order}, {total})", "Your order {order} is placed. Please transfer {total} to the account below, then send the payment screenshot on WhatsApp to {whatsapp}. We send your order by {courier} as soon as the payment is confirmed.", "text"),
        ("ord.step1", "Bank transfer step 1", "Transfer the exact amount to the account below.", "line"),
        ("ord.step2", "Bank transfer step 2", "Take a screenshot of the payment.", "line"),
        ("ord.step3", "Bank transfer step 3 ({whatsapp})", "Send it on WhatsApp to {whatsapp} with the button below.", "line"),
        ("ord.screenshot", "Button: send payment screenshot", "Send payment screenshot on WhatsApp", "line"),
        ("ord.screenshot_msg", "WhatsApp message with the screenshot ({order}, {total})", "Hello, I have paid {total} for order {order}. Here is my payment screenshot:", "line"),
        ("ord.bank_paid", "Bank transfer received ({order})", "Your payment was received and your order {order} is confirmed. We will message you when it is on its way.", "text"),
        ("ord.bank_ref", "Bank transfer reference line ({order})", "Please write {order} as the payment reference.", "line"),
        ("ord.whatsapp", "WhatsApp button", "Confirm my order on WhatsApp", "line"),
        ("ord.whatsapp_msg", "WhatsApp message ({order}, {total})", "Hello, I have placed order {order} for {total}.", "line"),
        ("ord.bank_h", "Bank details heading", "Our bank account", "line"),
        ("ord.cancelled", "Cancelled order message ({order})", "Order {order} has been cancelled. Message us on WhatsApp if this is a mistake.", "text"),
        ("ord.status", "Status label", "Status", "line"),
        ("ord.payment", "Payment label", "Payment", "line"),
        ("ord.deliver_to", "Delivery label", "Delivering to", "line"),
        ("ord.continue", "Link back to the shop", "Continue shopping", "line"),
    ]),
    ("Private viewing form", [
        ("viewing.label", "Section label", "Private viewing", "line"),
        ("form.name", "Field: name", "Your name", "line"),
        ("form.phone", "Field: phone", "Phone or WhatsApp", "line"),
        ("form.email", "Field: email", "Email (optional)", "line"),
        ("form.attar", "Field: attar", "Attar you would like to smell", "line"),
        ("form.any", "Attar choice: any", "Bring a selection", "line"),
        ("form.message", "Field: message", "Anything we should know (optional)", "line"),
        ("form.submit", "Button", "Request a viewing", "line"),
        ("form.sending", "Button while sending", "Sending", "line"),
        ("form.or_whatsapp", "WhatsApp link", "or message us on WhatsApp", "line"),
        ("form.thanks", "After sending ({first})", "Thank you, {first}. We will message you within one working day to arrange a time.", "text"),
    ]),
    ("Footer", [
        ("foot.say", "Big line", "Smell it *before* you decide.", "rich"),
        ("foot.products", "Products column title", "The seven", "line"),
        ("foot.contact", "Contact column title", "Contact", "line"),
        ("foot.small", "Policies column title", "Small print", "line"),
        ("foot.copyright", "Copyright ({year}, {brand})", "© {year} {brand}", "line"),
        ("foot.fine", "Fine print", "Attars are for external use on skin and clothing. Patch test before first wear.", "text"),
    ]),
]

DEFAULTS = {k: d for _, items in GROUPS for k, _, d, _ in items}
KINDS = {k: kind for _, items in GROUPS for k, _, _, kind in items}

# The policy pages. "## " at the start of a line makes a heading; a blank line starts a new paragraph.
PAGES = {
    "terms": ("Terms of sale", """These terms are a starting point and should be reviewed by your own legal adviser.

## Orders
An order is placed when you complete checkout on this site. We confirm every order by phone, WhatsApp or email before we send it. We may cancel an order if a product is no longer available or the details given cannot be confirmed; any payment taken is then refunded in full.

## Prices and payment
Prices are shown in Pakistani rupees, with the price in US dollars beside them, and include the presentation box and numbering. Orders on this site are charged in rupees. You can pay in two ways: in cash on delivery, or by bank transfer to our account. After a bank transfer, send us the payment screenshot on WhatsApp; we send the order once the payment is confirmed. Prices may change between lots.

## Delivery
We deliver across Pakistan with Daewoo Fastex. Delivery charges, if any, are shown before you place your order.

## Lots and natural variation
Our attars are made in small lots from natural materials. Colour, strength and character may vary slightly between lots. This is expected and is not a defect.

## Returns and refunds
Because attars are sold sealed and numbered, we cannot accept returns once a bottle has been opened. If an item arrives damaged or is not the one you ordered, tell us within 48 hours of delivery with photographs and we will replace it or refund you. Refunds are made by bank transfer.

## Safe use
For external use only. Keep away from eyes and out of reach of children. Patch test before first wear. Stop using the product if irritation occurs.

## Contact
Questions about these terms: {email}."""),
    "privacy": ("Privacy policy", """This policy is a starting point and should be reviewed by your own legal adviser.

## What we collect
When you order, we collect your name, phone number, delivery address and, if you give it, your email. When you request a viewing, we collect your name, phone number and anything you tell us. When you write a review, we keep your name, your words, your stars and any photos you add, and we show them on the site once we have approved the review. We store the time of each request and a technical address used to stop abuse.

## Payments
If you pay by bank transfer, the payment screenshot you send us on WhatsApp is used only to confirm your payment.

## How we use it
We use your details only to confirm, deliver and support your order or viewing. We do not sell your details and we do not share them with advertisers.

## Who sees it
Staff of {brand}, and Daewoo Fastex, who deliver your order, limited to what they need to deliver it.

## How long we keep it
Enquiries that do not lead to a sale are deleted after 12 months. Records of completed sales are kept as long as the law requires.

## Your choices
Ask us at any time to see, correct or delete what we hold about you: {email}.

## Cookies
This site uses one small cookie to remember your bag. It does not use advertising or tracking cookies."""),
    "delivery": ("Delivery and returns", """## Delivery
Every order is delivered across Pakistan by Daewoo Fastex. Orders are usually dispatched within two working days of confirmation and arrive within two to five working days.

## Cash on delivery
Pay the Daewoo Fastex courier in cash when your parcel arrives. Please keep the exact amount ready; the courier cannot open the parcel before payment.

## Bank transfer
Transfer the order total to the bank account shown after you order, then send the payment screenshot on WhatsApp with your order number. We send your order as soon as the payment is confirmed.

## Damaged or wrong items
If an item arrives damaged or is not the one you ordered, message us within 48 hours of delivery with photographs. We will replace it or refund you in full.

## Returns
Because attars are sold sealed and numbered, we cannot accept returns once a bottle has been opened. Unopened, sealed bottles can be returned within 7 days of delivery; the return delivery is paid by you and the refund is made once the bottle reaches us.

## Contact
WhatsApp or email us at {email} with your order number."""),
}
