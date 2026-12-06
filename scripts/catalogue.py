"""
DemandShock AI - product catalogue (SIMULATED).
Brand names are real-market labels used only to make the simulation recognisable.
Prices are ILLUSTRATIVE INR inputs, NOT verified market prices. No brand affiliation is implied.
Format per line:  Brand|Descriptor|unit|price      (section headers:  # Category | Subcategory)
If unit starts with a digit it is appended to the product name.
"""
GROCERY = "Grocery & FMCG"
ELECT = "Electronics"
FASHION = "Fashion"
BEAUTY = "Beauty & Personal Care"
HOME = "Home & Lifestyle"

_G = """
# Dairy & Eggs | Milk
Amul|Gold Full Cream Milk|1 L|72
Amul|Taaza Toned Milk|1 L|56
Mother Dairy|Full Cream Milk|1 L|68
Mother Dairy|Toned Milk|500 ml|29
Nandini|Toned Milk|1 L|46
Nandini|Homogenised Cow Milk|500 ml|26
# Dairy & Eggs | Butter & Ghee
Amul|Butter|500 g|285
Amul|Pure Ghee|1 L|640
Mother Dairy|Cow Ghee|1 L|650
Nandini|Pure Ghee|1 L|610
Patanjali|Cow's Ghee|1 L|640
Gowardhan|Pure Ghee|1 L|660
# Dairy & Eggs | Paneer
Amul|Fresh Paneer|200 g|90
Mother Dairy|Fresh Paneer|200 g|92
Milky Mist|Paneer|200 g|95
# Dairy & Eggs | Curd & Yogurt
Amul|Masti Dahi|400 g|35
Mother Dairy|Classic Dahi|400 g|38
Nandini|Curd|500 g|30
Epigamia|Greek Yogurt Natural|90 g|50
Mother Dairy|Mishti Doi|400 g|80
# Dairy & Eggs | Cheese
Amul|Processed Cheese Block|500 g|285
Amul|Cheese Slices|200 g|135
Britannia|Cheese Slices|200 g|130
# Staples | Atta
Aashirvaad|Select Sharbati Atta|5 kg|330
Aashirvaad|Superior MP Atta|10 kg|480
Pillsbury|Chakki Fresh Atta|5 kg|255
Fortune|Chakki Fresh Atta|5 kg|250
Annapurna|Atta|5 kg|235
Nature Fresh|Sampoorna Atta|5 kg|260
# Staples | Rice
India Gate|Basmati Rice Classic|5 kg|780
Daawat|Rozana Super Basmati Rice|5 kg|640
Kohinoor|Super Value Basmati Rice|5 kg|610
Fortune|Everyday Basmati Rice|5 kg|560
24 Mantra|Organic Sona Masoori Rice|5 kg|450
Lal Qilla|Basmati Rice|5 kg|700
# Staples | Dal & Pulses
Tata Sampann|Toor Dal|1 kg|190
Tata Sampann|Moong Dal|1 kg|150
Tata Sampann|Chana Dal|1 kg|130
Tata Sampann|Masoor Dal|1 kg|110
Tata Sampann|Kabuli Chana|1 kg|160
24 Mantra|Organic Toor Dal|1 kg|210
# Staples | Edible Oil
Fortune|Sunlite Refined Sunflower Oil|1 L|150
Fortune|Kachi Ghani Mustard Oil|1 L|165
Dhara|Kachi Ghani Mustard Oil|1 L|170
Dhara|Refined Sunflower Oil|1 L|140
Saffola|Gold Refined Oil|1 L|185
Gemini|Refined Sunflower Oil|1 L|145
Parachute|Pure Coconut Oil|1 L|330
KLF Coconad|Coconut Oil|1 L|310
Patanjali|Kachi Ghani Mustard Oil|1 L|160
# Staples | Salt, Sugar & Jaggery
Tata|Salt|1 kg|28
Tata|Salt Lite|1 kg|48
Aashirvaad|Iodised Salt|1 kg|26
Madhur|Pure Sugar|1 kg|52
Uttam|Sugar|1 kg|50
24 Mantra|Organic Jaggery Powder|500 g|90
# Staples | Spices & Masalas
MDH|Chana Masala|100 g|88
MDH|Garam Masala|100 g|95
MDH|Kitchen King Masala|100 g|92
Everest|Garam Masala|100 g|90
Everest|Turmeric Powder|200 g|70
Everest|Kashmirilal Chilli Powder|100 g|75
Badshah|Pav Bhaji Masala|100 g|85
Aachi|Sambar Powder|200 g|75
Eastern|Sambar Powder|200 g|80
Eastern|Chicken Masala|100 g|70
Tata Sampann|Turmeric Powder|200 g|65
# Snacks & Packaged Foods | Biscuits
Parle|Parle-G Glucose Biscuits|800 g|80
Parle|Hide & Seek Chocolate Chip Cookies|100 g|35
Parle|Monaco Classic Crackers|200 g|40
Parle|Krackjack Biscuits|200 g|40
Britannia|Good Day Butter Cookies|200 g|45
Britannia|Marie Gold Biscuits|250 g|40
Britannia|Bourbon Cream Biscuits|150 g|40
Britannia|50-50 Maska Chaska|100 g|20
Britannia|NutriChoice Digestive Biscuits|250 g|85
Sunfeast|Dark Fantasy Choco Fills|300 g|150
Sunfeast|Marie Light Biscuits|250 g|40
Oreo|Original Creme Biscuits|120 g|35
# Snacks & Packaged Foods | Noodles & Pasta
Maggi|2-Minute Masala Noodles|280 g|62
Maggi|Atta Noodles|290 g|62
Maggi|Cuppa Noodles Masala|70 g|45
Sunfeast Yippee|Magic Masala Noodles|240 g|50
Top Ramen|Curry Noodles|280 g|56
Ching's Secret|Hakka Noodles|150 g|40
Del Monte|Penne Pasta|500 g|110
# Snacks & Packaged Foods | Ready to Cook
MTR|Rava Idli Mix|500 g|110
MTR|Gulab Jamun Mix|200 g|85
MTR|Dosa Mix|500 g|90
Gits|Instant Dhokla Mix|200 g|95
Kitchens of India|Dal Makhani Ready-to-Eat|285 g|140
# Snacks & Packaged Foods | Namkeen & Chips
Haldiram's|Aloo Bhujia|400 g|130
Haldiram's|Moong Dal Namkeen|200 g|60
Haldiram's|Khatta Meetha Namkeen|200 g|55
Bikaji|Bikaneri Bhujia|400 g|125
Bikaji|Aloo Bhujia|200 g|70
Balaji|Masala Masti Wafers|135 g|40
Balaji|Ratlami Sev|200 g|55
Lay's|India's Magic Masala Chips|52 g|20
Lay's|Classic Salted Chips|52 g|20
Kurkure|Masala Munch|90 g|20
Bingo|Mad Angles Achaari Masti|72 g|20
Pringles|Original Chips|107 g|110
# Snacks & Packaged Foods | Indian Sweets
Haldiram's|Soan Papdi|500 g|190
Haldiram's|Kaju Katli|250 g|230
Haldiram's|Rasgulla Tin|1 kg|280
Haldiram's|Gulab Jamun Tin|1 kg|270
Bikaji|Soan Papdi|500 g|200
# Snacks & Packaged Foods | Dry Fruits
Happilo|Premium California Almonds|500 g|560
Happilo|Premium Whole Cashews|500 g|560
Happilo|Premium Dates|500 g|230
Nutraj|Premium Almonds|500 g|520
Nutraj|Seedless Raisins|500 g|220
Farmley|Premium Mixed Dry Fruits|500 g|520
# Snacks & Packaged Foods | Chocolates
Cadbury|Dairy Milk Silk|150 g|160
Cadbury|Dairy Milk|52 g|40
Cadbury|Celebrations Assorted Gift Pack|190 g|250
Cadbury|5 Star|40 g|20
Cadbury|Bournville Rich Cocoa Dark Chocolate|80 g|90
Nestle|KitKat 4 Finger|37 g|30
Ferrero Rocher|Chocolate Gift Box T16|200 g|780
Amul|Dark Chocolate|150 g|170
# Beverages | Tea
Tata Tea|Gold|500 g|290
Tata Tea|Premium|500 g|250
Brooke Bond|Red Label Tea|500 g|260
Taj Mahal|Tea|500 g|380
Wagh Bakri|Premium Leaf Tea|500 g|270
Lipton|Green Tea Honey Lemon|25 bags|190
Tetley|Green Tea Lemon & Honey|25 bags|170
# Beverages | Coffee
Nescafe|Classic Instant Coffee|100 g|330
Bru|Instant Coffee|100 g|270
Bru|Gold Premium Instant Coffee|100 g|330
Tata Coffee|Grand Instant Coffee|100 g|250
Narasu's|Coffee Powder|500 g|360
Continental|Xtra Instant Coffee|100 g|200
# Beverages | Health Drinks
Bournvita|Health Drink|500 g|265
Horlicks|Classic Malt|500 g|275
Boost|Health Drink|500 g|260
Glucon-D|Instant Energy Orange|450 g|190
Tang|Orange Instant Drink Mix|500 g|210
# Beverages | Soft Drinks
Coca-Cola|Soft Drink|750 ml|40
Thums Up|Soft Drink|750 ml|40
Sprite|Soft Drink|750 ml|40
Pepsi|Soft Drink|750 ml|40
Mountain Dew|Soft Drink|750 ml|40
7UP|Soft Drink|750 ml|40
Limca|Soft Drink|750 ml|40
Appy Fizz|Sparkling Apple Drink|600 ml|45
# Beverages | Juices
Real|Fruit Power Mixed Fruit Juice|1 L|120
Tropicana|Orange Delight Juice|1 L|120
B Natural|Mixed Fruit Juice|1 L|105
Paper Boat|Aamras|250 ml|40
Maaza|Mango Drink|600 ml|40
Slice|Mango Drink|600 ml|40
# Beverages | Water
Bisleri|Packaged Drinking Water|1 L|20
Kinley|Packaged Drinking Water|1 L|20
Aquafina|Packaged Drinking Water|1 L|20
Himalayan|Natural Mineral Water|1 L|55
# Beverages | Energy Drinks
Red Bull|Energy Drink|250 ml|125
Monster|Energy Drink|350 ml|125
Sting|Energy Drink|250 ml|20
Gatorade|Sports Drink Orange|500 ml|50
# Frozen & Desserts | Ice Cream
Amul|Vanilla Magic Ice Cream Tub|1 L|215
Amul|Mango Kulfi|1 pc|30
Vadilal|Butterscotch Ice Cream Tub|1 L|240
Havmor|Choco Chips Ice Cream Tub|700 ml|270
Kwality Wall's|Cornetto Chocolate Cone|1 pc|50
Kwality Wall's|Magnum Classic|1 pc|100
# Household Care | Mosquito Repellent
Good Knight|Gold Flash Liquid Refill|45 ml|80
All Out|Ultra Liquid Refill|45 ml|80
Mortein|Insta5 Liquid Refill|45 ml|79
Odomos|Mosquito Repellent Cream|50 g|60
# Household Care | Detergent
Surf Excel|Matic Front Load Liquid|2 L|520
Surf Excel|Easy Wash Powder|1 kg|130
Ariel|Matic Front Load Powder|2 kg|560
Tide|Plus Double Power Powder|1 kg|120
Rin|Advanced Detergent Powder|1 kg|100
Wheel|Active 2-in-1 Powder|1 kg|100
Comfort|Fabric Conditioner|860 ml|210
# Household Care | Cleaners
Vim|Dishwash Liquid Gel|750 ml|155
Harpic|Power Plus Toilet Cleaner|1 L|190
Lizol|Disinfectant Floor Cleaner|975 ml|200
Colin|Glass & Household Cleaner|500 ml|100
Dettol|Antiseptic Disinfectant Liquid|1 L|300
Scotch-Brite|Scrub Pad Pack of 3|1 pack|55
# Snacks & Packaged Foods | Breakfast Cereals
Kellogg's|Corn Flakes Original|475 g|195
Kellogg's|Chocos|700 g|270
Quaker|Oats|1 kg|190
Saffola|Masala Oats|500 g|195
Bagrry's|Crunchy Muesli|750 g|330
# Snacks & Packaged Foods | Sauces & Spreads
Kissan|Fresh Tomato Ketchup|950 g|130
Maggi|Hot & Sweet Tomato Chilli Sauce|1 kg|150
Veeba|Eggless Mayonnaise|250 g|100
Kissan|Mixed Fruit Jam|500 g|175
Nutella|Hazelnut Spread|350 g|399
Pintola|All Natural Peanut Butter|350 g|215
Ching's Secret|Schezwan Chutney|250 g|115
# Snacks & Packaged Foods | Pickles & Papad
Mother's Recipe|Mango Pickle|500 g|180
Lijjat|Urad Papad|200 g|70
Bedekar|Lime Pickle|400 g|150
"""

_E = """
# Mobiles | Smartphones
Samsung|Galaxy M35 5G 128GB|each|19999
Samsung|Galaxy A15 5G 128GB|each|16999
Xiaomi|Redmi Note 13 5G 128GB|each|17999
Xiaomi|Redmi 13C 128GB|each|9499
POCO|X6 Neo 5G 128GB|each|15999
Realme|Narzo 70x 5G 128GB|each|11999
OnePlus|Nord CE4 5G 128GB|each|24999
Vivo|T3 5G 128GB|each|19999
Oppo|A78 5G 128GB|each|16999
iQOO|Z9 5G 128GB|each|19999
Motorola|Moto G64 5G 128GB|each|14999
Apple|iPhone 15 128GB|each|69900
Apple|iPhone 16 128GB|each|79900
Nothing|Phone (2a) 128GB|each|23999
Lava|Blaze 5G 128GB|each|10999
Samsung|Galaxy S24 5G 256GB|each|74999
Vivo|V30 5G 128GB|each|33999
# Audio | Earbuds
boAt|Airdopes 141 TWS Earbuds|each|1299
boAt|Airdopes 131 TWS Earbuds|each|1099
boAt|Rockerz 450 Bluetooth Headphones|each|1499
boAt|Rockerz 255 Pro+ Neckband|each|1199
Noise|Buds VS104 TWS Earbuds|each|999
Noise|Buds N1 TWS Earbuds|each|1299
Realme|Buds T300 TWS Earbuds|each|2299
OnePlus|Nord Buds 2r TWS Earbuds|each|1999
JBL|Wave Beam TWS Earbuds|each|3499
JBL|Tune 510BT Wireless Headphones|each|3299
Sony|WH-CH520 Wireless Headphones|each|4990
Sony|WF-C510 TWS Earbuds|each|4990
Samsung|Galaxy Buds FE TWS Earbuds|each|6999
Boult|Z40 TWS Earbuds|each|1499
# Wearables | Smartwatches & Bands
boAt|Wave Call 2 Smartwatch|each|1999
Noise|ColorFit Pulse 3 Smartwatch|each|1999
Fire-Boltt|Ninja Call Pro Plus Smartwatch|each|1799
Xiaomi|Smart Band 8 Active|each|1999
Samsung|Galaxy Fit3 Band|each|4999
Apple|Watch SE GPS 40mm|each|29900
Amazfit|Bip 5 Smartwatch|each|7999
Fastrack|Reflex Vox 2 Smartwatch|each|2995
Realme|Watch 3 Smartwatch|each|3999
# Audio | Speakers
boAt|Stone 352 Bluetooth Speaker|each|1399
boAt|Aavante Bar 1500 Soundbar|each|3999
JBL|Go 3 Bluetooth Speaker|each|2999
JBL|Flip 6 Bluetooth Speaker|each|9999
Sony|SRS-XB100 Bluetooth Speaker|each|4990
Zebronics|Juke Bar 9500 Soundbar|each|6999
Xiaomi|Soundbar 2.0 Speaker|each|3999
Portronics|SoundDrum P Bluetooth Speaker|each|1999
JBL|Charge 5 Bluetooth Speaker|each|13999
# Home Entertainment | Televisions
Samsung|43 inch Crystal 4K Smart TV|each|30990
LG|43 inch UHD 4K Smart TV|each|31990
Sony|Bravia 43 inch Full HD Smart TV|each|38990
Xiaomi|Smart TV X 43 inch 4K|each|27999
Redmi|Smart TV 32 inch HD|each|11999
TCL|43 inch 4K Smart Google TV|each|24990
OnePlus|Y1S 43 inch Full HD TV|each|22999
Vu|Premium 43 inch 4K Smart TV|each|24999
Hisense|43 inch 4K Smart TV|each|23990
Acer|I Series 43 inch 4K Smart TV|each|25999
Toshiba|43 inch 4K Smart TV|each|24990
# Large Appliances | ACs
Voltas|1.5 Ton 3 Star Inverter Split AC|each|36990
LG|1.5 Ton 5 Star Dual Inverter Split AC|each|47990
Daikin|1.5 Ton 3 Star Inverter Split AC|each|42990
Samsung|1.5 Ton 3 Star Inverter Split AC|each|39990
Carrier|1.5 Ton 3 Star Inverter Split AC|each|38990
Blue Star|1.5 Ton 3 Star Inverter Split AC|each|38490
Hitachi|1.5 Ton 3 Star Inverter Split AC|each|40990
Lloyd|1.5 Ton 3 Star Inverter Split AC|each|34990
Panasonic|1.5 Ton 3 Star Inverter Split AC|each|41990
# Computers | Laptops
HP|15s Intel Core i3 Laptop|each|38990
HP|Victus Gaming Laptop Ryzen 5|each|62990
Dell|Inspiron 15 Intel Core i5 Laptop|each|52990
Dell|Vostro 3520 Intel Core i3 Laptop|each|39990
Lenovo|IdeaPad Slim 3 Ryzen 5 Laptop|each|43990
Lenovo|LOQ Gaming Laptop Core i5|each|67990
ASUS|Vivobook 15 Intel Core i5 Laptop|each|46990
Acer|Aspire Lite Ryzen 5 Laptop|each|35990
Apple|MacBook Air M2 13 inch|each|99900
MSI|Thin GF63 Gaming Laptop|each|56990
HP|Pavilion 14 Intel Core i5 Laptop|each|61990
# Computers | Tablets
Samsung|Galaxy Tab A9+ 64GB|each|17999
Apple|iPad 10th Gen 64GB|each|34900
Lenovo|Tab M10 3rd Gen|each|14999
Realme|Pad 2 Wi-Fi|each|17999
# Computers | Computer Accessories
Logitech|M331 Silent Wireless Mouse|each|1295
Logitech|K380 Bluetooth Keyboard|each|2995
HP|Wireless Mouse 220|each|899
Dell|KB216 Wired Keyboard|each|799
SanDisk|Ultra Dual Drive 128GB Pen Drive|each|1099
Samsung|T7 Portable SSD 1TB|each|9999
WD|Elements 1TB Portable HDD|each|4499
TP-Link|Archer C6 Wi-Fi Router|each|2599
# Mobiles | Power & Charging
Mi|Power Bank 3i 20000mAh|each|2299
Ambrane|10000mAh Power Bank|each|1199
Anker|PowerCore 20000mAh Power Bank|each|3499
Samsung|25W Fast Charger|each|1499
Apple|20W USB-C Power Adapter|each|1900
boAt|WCD 20W Wall Charger|each|599
Realme|SuperVOOC 65W Charger|each|1499
Portronics|Konnect C USB-C Cable|each|399
"""

_F = """
# Menswear | Men's Topwear
Puma|Men's Round Neck Cotton T-Shirt|each|999
Adidas|Men's Essentials Logo T-Shirt|each|1499
Levi's|Men's Graphic Print T-Shirt|each|1199
Allen Solly|Men's Polo T-Shirt|each|1299
Van Heusen|Men's Formal Shirt|each|1799
Peter England|Men's Casual Shirt|each|1299
U.S. Polo Assn.|Men's Polo T-Shirt|each|1699
Roadster|Men's Pullover Hoodie|each|1599
Jack & Jones|Men's Puffer Jacket|each|3999
Puma|Men's Fleece Sweatshirt|each|2499
Wrogn|Men's Slim Fit Casual Shirt|each|1499
H&M|Men's Regular Fit Cotton T-Shirt|each|799
Adidas|Men's Zip Hoodie|each|3299
# Menswear | Men's Bottomwear
Levi's|511 Slim Fit Jeans|each|3299
Wrangler|Men's Straight Fit Jeans|each|2299
Lee|Men's Slim Fit Jeans|each|2499
Pepe Jeans|Men's Tapered Jeans|each|2599
Puma|Men's Track Pants|each|1999
Adidas|Men's Training Shorts|each|1799
# Womenswear | Women's Western Wear
H&M|Women's Floral Dress|each|1999
Vero Moda|Women's Midi Dress|each|2299
ONLY|Women's Cotton Top|each|1299
Max|Women's Casual Top|each|699
Tokyo Talkies|Women's Printed Top|each|599
Levi's|Women's High Rise Skinny Jeans|each|3299
Puma|Women's Training Leggings|each|1799
Allen Solly|Women's Formal Shirt|each|1599
# Womenswear | Women's Ethnic Wear
Biba|Anarkali Kurta Set|each|2999
W|Cotton Straight Kurta|each|1299
Aurelia|Printed Kurta Set|each|1799
Libas|Embroidered Kurta Set|each|2199
Global Desi|Printed Maxi Kurta|each|1699
Fabindia|Women's Cotton Kurta|each|1990
Nalli|Kanjivaram Silk Saree|each|15000
Soch|Banarasi Silk Saree|each|6999
Anouk|Ethnic Palazzo Kurta Set|each|2299
Biba|Festive Silk Lehenga|each|8999
# Menswear | Men's Ethnic Wear
Manyavar|Kurta Pyjama Set|each|3999
Manyavar|Nehru Jacket|each|3499
Fabindia|Men's Cotton Kurta|each|2290
Raymond|Ethnix Kurta Set|each|3299
Soch|Men's Festive Sherwani Set|each|9999
# Footwear | Sports Shoes
Puma|Softride Running Shoes|each|3499
Adidas|Runfalcon Running Shoes|each|3999
Nike|Revolution 6 Running Shoes|each|3695
Campus|Running Shoes|each|1799
Reebok|Energen Run Shoes|each|2499
ASICS|Gel-Contend Running Shoes|each|4299
Skechers|Go Walk Walking Shoes|each|4499
Sparx|Men's Sports Shoes|each|1299
Bata|Power Sports Shoes|each|1999
# Footwear | Casual Footwear & Sandals
Crocs|Classic Clog|each|3495
Bata|Men's Sandals|each|1299
Woodland|Casual Shoes|each|4295
Paragon|Flip Flops|each|299
Puma|Flip Flops|each|999
Red Tape|Men's Casual Sneakers|each|2299
Metro|Women's Casual Sandals|each|1999
# Innerwear | Innerwear
Jockey|Men's Cotton Vest Pack of 2|each|749
Jockey|Women's T-Shirt Bra|each|899
Rupa Frontline|Men's Brief Pack of 3|each|449
Lux Cozi|Men's Vest Pack of 3|each|499
Amante|Women's Padded Bra|each|1099
# Accessories | Watches
Titan|Neo Analog Men's Watch|each|4995
Fastrack|Analog Casual Watch|each|1795
Casio|F-91W Digital Watch|each|1295
Sonata|Analog Men's Watch|each|1295
Timex|Easy Reader Analog Watch|each|3495
Fossil|Grant Chronograph Watch|each|9995
# Accessories | Sunglasses & Wallets
Ray-Ban|Aviator Sunglasses|each|8990
Fastrack|Wayfarer Sunglasses|each|1099
Hidesign|Men's Leather Wallet|each|2490
Woodland|Men's Leather Wallet|each|1295
Titan|Glares Aviator Sunglasses|each|3500
Tommy Hilfiger|Men's Leather Wallet|each|2999
# Accessories | Bags & Backpacks
Wildcraft|Laptop Backpack 35L|each|1899
American Tourister|Casual Backpack|each|2099
Skybags|School Backpack|each|1599
Safari|Cabin Trolley Bag|each|3999
Puma|Phase Backpack|each|1299
"""

_B = """
# Skincare | Skincare
Nivea|Soft Light Moisturising Cream|200 ml|299
Nivea|Nourishing Body Lotion|400 ml|370
Cetaphil|Gentle Skin Cleanser|250 ml|620
Himalaya|Purifying Neem Face Wash|150 ml|185
Mamaearth|Vitamin C Face Wash|100 ml|299
Mamaearth|Ubtan Face Wash|100 ml|299
Lakme|Sun Expert Ultra Matte Gel SPF 50|50 ml|399
Neutrogena|Ultra Sheer Dry-Touch Sunscreen SPF 50|88 ml|649
The Derma Co|Hyaluronic Sunscreen Gel SPF 50|50 g|499
Minimalist|10% Niacinamide Face Serum|30 ml|599
Pond's|Cold Cream|100 ml|120
Garnier|Bright Complete Vitamin C Serum|30 ml|399
Plum|Green Tea Pore Cleansing Face Wash|100 ml|345
Vaseline|Intensive Care Deep Restore Lotion|400 ml|330
# Haircare | Haircare
Dove|Intense Repair Shampoo|340 ml|340
Head & Shoulders|Cool Menthol Shampoo|340 ml|330
Clinic Plus|Strong & Long Shampoo|340 ml|190
Pantene|Hair Fall Control Shampoo|340 ml|290
TRESemme|Keratin Smooth Shampoo|340 ml|380
Sunsilk|Black Shine Shampoo|340 ml|230
L'Oreal Paris|Total Repair 5 Shampoo|340 ml|330
Mamaearth|Onion Hair Oil|250 ml|349
Bajaj|Almond Drops Hair Oil|200 ml|190
Parachute|Advansed Coconut Hair Oil|250 ml|140
Indulekha|Bringha Hair Oil|100 ml|499
Kesh King|Ayurvedic Hair Oil|100 ml|240
WOW Skin Science|Apple Cider Vinegar Shampoo|300 ml|499
Matrix|Biolage Smoothproof Conditioner|196 ml|650
# Bath & Body | Bath & Body
Dove|Cream Beauty Bathing Bar Pack of 3|3 x 100 g|215
Lux|Soft Touch Soap Pack of 4|4 x 100 g|190
Pears|Pure & Gentle Soap Pack of 3|3 x 125 g|240
Dettol|Original Soap Pack of 4|4 x 125 g|210
Santoor|Sandal & Turmeric Soap Pack of 4|4 x 100 g|185
Lifebuoy|Total 10 Soap Pack of 4|4 x 100 g|160
Mysore Sandal|Soap Pack of 3|3 x 75 g|290
Himalaya|Nourishing Body Lotion|400 ml|320
# Oral Care | Oral Care
Colgate|Strong Teeth Toothpaste|200 g|120
Pepsodent|Germicheck Toothpaste|200 g|105
Sensodyne|Repair & Protect Toothpaste|100 g|215
Dabur|Red Toothpaste|200 g|110
Close Up|Ever Fresh Gel Toothpaste|150 g|105
Oral-B|Medium Toothbrush Pack of 3|3 pc|130
Listerine|Cool Mint Mouthwash|500 ml|330
Patanjali|Dant Kanti Toothpaste|200 g|105
# Fragrance | Deodorants & Fragrance
Fogg|Scent Xpressio Body Spray|150 ml|249
Axe|Dark Temptation Deodorant|150 ml|219
Nivea Men|Fresh Active Deodorant|150 ml|229
Engage|On Woman Deodorant|150 ml|199
Park Avenue|Storm Deodorant|150 ml|199
Wild Stone|Edge Perfume Spray|120 ml|299
Set Wet|Cool Charm Deodorant|150 ml|179
Denver|Hamilton Deodorant|165 ml|189
Skinn by Titan|Celeste Eau de Parfum Women|50 ml|1995
Skinn by Titan|Raw Eau de Parfum Men|50 ml|1995
# Makeup | Makeup
Lakme|9to5 Primer + Matte Lipstick|each|550
Lakme|Eyeconic Kajal|each|199
Maybelline|Fit Me Matte Foundation|30 ml|549
Maybelline|Colossal Kajal|each|249
Sugar Cosmetics|Matte Attack Transferproof Lipstick|each|699
Nykaa|Matte to Last Lipstick|each|399
Revlon|Super Lustrous Lipstick|each|749
L'Oreal Paris|Infallible Foundation|30 ml|999
Colorbar|Velvet Matte Lipstick|each|650
Lakme|Absolute Perfect Radiance Compact|each|450
# Men's Grooming | Men's Grooming
Gillette|Guard Razor With 2 Cartridges|each|75
Gillette|Mach3 Razor|each|229
Beardo|Beard Growth Oil|50 ml|450
Ustraa|Beard Wash|100 ml|250
Bombay Shaving Company|Shaving Foam|266 g|220
Park Avenue|Aftershave Lotion|100 ml|215
"""

_H = """
# Kitchen | Cookware
Prestige|Svachh Pressure Cooker|5 L|2250
Hawkins|Contura Pressure Cooker|3 L|1950
Pigeon|Favourite Induction Base Cookware Set|each|1399
Prestige|Omega Deluxe Non-Stick Kadai|each|1299
Vinod|Stainless Steel Casserole Set|each|1599
Wonderchef|Nutri-Pot Non-Stick Pot|each|1499
Milton|Pro Cook Stainless Steel Pot|each|1199
Tefal|Non-Stick Fry Pan|each|1799
Cello|Non-Stick Tawa|each|899
Borosil|Stainless Steel Pressure Cooker|3 L|2499
# Kitchen | Dinnerware
Borosil|Vision Glass Dinner Set|each|1899
Cello|Opalware Dinner Set 18 Pcs|each|1699
Larah by Borosil|Opalware Dinner Set 19 Pcs|each|2499
Corelle|Livingware Dinner Set|each|2999
Cello|Imperial Melamine Dinner Set|each|1399
# Kitchen | Kitchen Appliances
Philips|Air Fryer HD9200|each|7999
Prestige|Iris Mixer Grinder 750W|each|4299
Bajaj|Rex Mixer Grinder 500W|each|2999
Preethi|Zodiac Mixer Grinder|each|9199
Butterfly|Jet Elite Mixer Grinder|each|3999
Pigeon|Induction Cooktop|each|1999
Philips|Daily Collection Induction Cooktop|each|2495
Eureka Forbes|Aquaguard Water Purifier|each|14999
# Kitchen | Storage & Bottles
Milton|Thermosteel Flask|1 L|1099
Cello|Puro Steel-X Water Bottle|1 L|499
Milton|Duo DLX Lunch Box|each|899
Signoraware|Airtight Container Set|each|699
Borosil|Hydra Glass Bottle|1 L|549
Cello|Checkers Storage Container Set|each|599
# Furnishing | Bedding & Furnishing
Wakefit|Orthopedic Memory Foam Mattress Queen|each|12999
Wakefit|Memory Foam Pillow|each|1299
Bombay Dyeing|Cotton Double Bedsheet Set|each|1199
Spaces|Cotton Bedsheet King|each|1499
Raymond Home|Quilted Duvet Double|each|2499
Welspun|Soft Cotton Bath Towel|each|599
# Lighting | Lighting
Philips|LED Bulb 9W Pack of 4|each|499
Syska|LED Bulb 12W Pack of 2|each|299
Wipro|Garnet 9W LED Bulb Pack of 4|each|449
Havells|LED Batten 20W|each|599
Philips|Festive LED String Lights|each|799
# Cooling | Fans & Cooling
Havells|Stealth Ceiling Fan 1200mm|each|3299
Usha|Ceiling Fan 1200mm|each|2599
Orient Electric|Aeroslim Ceiling Fan|each|3799
Bajaj|Pygmy Table Fan|each|1699
Symphony|Diet 12T Personal Air Cooler|each|5999
# Heating | Heating & Water Heaters
Bajaj|New Shakti 15L Storage Water Heater|each|6499
Havells|Instanio 3L Instant Water Heater|each|3499
Crompton|Arno Neo 15L Storage Water Heater|each|6799
Usha|Room Heater 2000W|each|2299
Orient Electric|Fan Room Heater|each|2699
"""

# simulated launch dates for selected products (name substring -> ISO date)
LAUNCH_OVERRIDES = {
    "iPhone 16": "2024-09-20",
    "Galaxy M35": "2024-07-17",
    "Nord CE4": "2024-04-04",
    "Phone (2a)": "2024-03-12",
    "Narzo 70x": "2024-04-24",
    "Moto G64": "2024-05-14",
    "Galaxy Buds FE": "2024-02-20",
    "Galaxy Fit3": "2024-06-10",
    "Reflex Vox 2": "2024-08-05",
    "Sony WF-C510": "2024-10-15",
    "WF-C510": "2024-10-15",
    "Realme Buds T300": "2024-05-01",
    "Lava Blaze 5G": "2024-11-05",
    "Neutrogena Ultra Sheer": "2025-02-10",
    "Air Fryer HD9200": "2024-03-01",
}


def _parse(block, domain):
    out, cat, sub = [], None, None
    for ln in block.strip().splitlines():
        ln = ln.strip()
        if not ln:
            continue
        if ln.startswith("#"):
            cat, sub = [s.strip() for s in ln[1:].split("|")]
            continue
        brand, desc, unit, price = ln.split("|")
        name = f"{brand} {desc}"
        if unit[0].isdigit():
            name = f"{name} {unit}"
        out.append(dict(domain=domain, category=cat, subcategory=sub, brand=brand, product_name=name,
                        unit=unit, base_price=float(price)))
    return out


def build_catalogue():
    rows = (_parse(_G, GROCERY) + _parse(_E, ELECT) + _parse(_F, FASHION) + _parse(_B, BEAUTY) + _parse(_H, HOME))
    for i, r in enumerate(rows, 1):
        r["product_id"] = i
        r["launch_override"] = None
        for k, v in LAUNCH_OVERRIDES.items():
            if k.lower() in r["product_name"].lower():
                r["launch_override"] = v
    return rows


if __name__ == "__main__":
    from collections import Counter
    c = build_catalogue()
    print(len(c), Counter(r["domain"] for r in c))
