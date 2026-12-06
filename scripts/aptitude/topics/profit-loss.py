"""Profit and loss: 40 easy, 40 medium, 20 hard.

Each question is written with the right answer first; build with --balance to spread the answer slots.
"""

from fractions import Fraction as F

QUESTIONS = []
_TAGS = []


def Q(level, tag, text, options, check, hints, solution, shortcut, distractors, m=None, s=None, values=None):
    q = {
        "level": {"e": "easy", "m": "medium", "h": "hard"}[level],
        "text": text,
        "options": options,
        "answer": 0,
        "check": check,
        "hints": hints,
        "solution": solution,
        "shortcut": shortcut,
        "mistake": {"option": m or 1, "text": distractors[m or 1]},
        "distractors": distractors,
    }
    if s:
        q["seconds"] = s
    if values:
        q["values"] = values
    QUESTIONS.append(q)
    _TAGS.append(tag)


# ---------------------------------------------------------------- easy

Q("e", "basic",
  "A shopkeeper in Indore buys a ceiling fan for ₹400 and sells it for ₹460. What is his profit percent?",
  ["15%", "60%", "13.04%", "115%"], "F(60, 400) * 100",
  ["Profit = selling price - cost price.", "Profit = ₹60.", "Profit percent is worked out on the cost price."],
  "Profit = 460 - 400 = ₹60.\nProfit % = 60 / 400 x 100 = 15%.",
  "60 / 400 = 15 / 100.",
  {1: "Wrote the ₹60 profit as the percentage.",
   2: "Divided the profit by the selling price instead of the cost price.",
   3: "Gave the selling price as a percentage of the cost price."})

Q("e", "find-sp",
  "A trader buys a pressure cooker for ₹1,250 and sells it at a loss of 8%. What is the selling price?",
  ["₹1,150", "₹1,350", "₹100", "₹1,242"], "1250 * F(92, 100)",
  ["Loss is a percentage of the cost price.", "8% of 1,250 = ₹100.", "Take the loss away from the cost."],
  "Loss = 8% of 1,250 = ₹100.\nSelling price = 1,250 - 100 = ₹1,150.",
  "Selling price = 92% of cost = 0.92 x 1,250.",
  {1: "Added the 8% instead of taking it away.",
   2: "Gave the loss, not the selling price.",
   3: "Took off ₹8 instead of 8 percent."})

Q("e", "find-cp",
  "A mobile cover is sold for ₹690 at a profit of 15%. What did it cost the seller?",
  ["₹600", "₹586.50", "₹675", "₹793.50"], "F(690 * 100, 115)",
  ["The selling price is 115% of the cost price.", "So cost x 1.15 = 690.", "Divide 690 by 1.15."],
  "Selling price = 115% of cost.\nCost = 690 / 1.15 = ₹600.",
  "690 x 100 / 115 = 600.",
  {1: "Took 15% off the selling price, but the 15% is on the cost price.",
   2: "Took off ₹15 instead of 15 percent.",
   3: "Added 15% to the selling price."})

Q("e", "find-cp",
  "Ritu sold her old study table for ₹1,140 and lost 5% on it. What had she paid for the table?",
  ["₹1,200", "₹1,197", "₹1,083", "₹1,145"], "F(1140 * 100, 95)",
  ["The selling price is 95% of what she paid.", "Cost x 0.95 = 1,140.", "Divide 1,140 by 0.95."],
  "Selling price = 95% of cost.\nCost = 1,140 / 0.95 = ₹1,200.",
  "1,140 x 100 / 95 = 1,200.",
  {1: "Added 5% of the selling price, but the 5% is on the cost price.",
   2: "Took another 5% off the selling price.",
   3: "Added ₹5 instead of 5 percent."})

Q("e", "overheads",
  "Imran buys an old bicycle for ₹3,500, spends ₹500 on repairs and sells it for ₹4,400. What is his profit percent?",
  ["10%", "25.71%", "9.09%", "12.5%"], "F(4400 - 4000, 4000) * 100",
  ["His total cost includes the repairs.", "Total cost = ₹4,000.", "Profit = ₹400 on ₹4,000."],
  "Total cost = 3,500 + 500 = ₹4,000.\nProfit = 4,400 - 4,000 = ₹400.\nProfit % = 400 / 4,000 x 100 = 10%.",
  "400 is one tenth of 4,000.",
  {1: "Left out the repair cost: 900 / 3,500.",
   2: "Divided the profit by the selling price.",
   3: "Took the repair cost as the profit: 500 / 4,000."})

Q("e", "discount",
  "A pair of running shoes is marked at ₹1,500 and sold at a discount of 12%. What is the selling price?",
  ["₹1,320", "₹180", "₹1,488", "₹1,680"], "1500 * F(88, 100)",
  ["The discount is on the marked price.", "12% of 1,500 = ₹180.", "Take ₹180 off ₹1,500."],
  "Discount = 12% of 1,500 = ₹180.\nSelling price = 1,500 - 180 = ₹1,320.",
  "Pay 88%: 0.88 x 1,500 = ₹1,320.",
  {1: "Gave the discount, not the selling price.",
   2: "Took off ₹12 instead of 12 percent.",
   3: "Added the discount."})

Q("e", "discount",
  "A wall clock marked at ₹1,200 is sold with a discount of ₹180. What is the discount percent?",
  ["15%", "18%", "17.65%", "85%"], "F(180, 1200) * 100",
  ["Discount percent is on the marked price.", "180 / 1,200.", "180 / 1,200 = 3 / 20."],
  "Discount % = 180 / 1,200 x 100 = 15%.",
  "1% of 1,200 is 12; 180 / 12 = 15.",
  {1: "Wrote the ₹180 discount as 18%.",
   2: "Divided the discount by the selling price (1,020).",
   3: "Gave the selling price as a percentage of the marked price."})

Q("e", "discount",
  "After a discount of 8%, a school bag sells for ₹552. What is its marked price?",
  ["₹600", "₹596.16", "₹560", "₹507.84"], "F(552 * 100, 92)",
  ["The selling price is 92% of the marked price.", "Marked price x 0.92 = 552.", "Divide 552 by 0.92."],
  "Marked price = 552 / 0.92 = ₹600.",
  "552 x 100 / 92 = 600.",
  {1: "Added 8% of ₹552, but the 8% is on the marked price.",
   2: "Added ₹8 instead of 8 percent.",
   3: "Took another 8% off ₹552."})

Q("e", "per-unit",
  "A stationery shop buys 12 pens for ₹96 and sells each pen for ₹10. What is the profit percent?",
  ["25%", "20%", "24%", "2%"], "F(10 - 8, 8) * 100",
  ["Cost of one pen = 96 / 12.", "Cost of one pen = ₹8.", "Profit of ₹2 on ₹8."],
  "Cost per pen = ₹8. Profit per pen = ₹2.\nProfit % = 2 / 8 x 100 = 25%.",
  "Selling 12 pens brings ₹120 on a cost of ₹96: 24 / 96 = 25%.",
  {1: "Divided the profit by the selling price (2 / 10).",
   2: "Took the ₹24 total profit as the percentage.",
   3: "Took the ₹2 profit per pen as the percentage."})

Q("e", "per-unit",
  "A fruit seller buys bananas at 4 for ₹10 and sells them at 3 for ₹10. What is his profit percent?",
  ["33 1/3%", "25%", "75%", "133 1/3%"], "(F(10, 3) - F(10, 4)) / F(10, 4) * 100",
  ["Find the cost and selling price of one banana.", "Cost ₹2.50, selling price ₹3.33.", "Or compare 12 bananas: cost ₹30, sold for ₹40."],
  "Take 12 bananas: cost = 3 x 10 = ₹30, sold for 4 x 10 = ₹40.\nProfit % = 10 / 30 x 100 = 33 1/3%.",
  "Same money, fewer bananas: profit % = (4 - 3) / 3 x 100.",
  {1: "Divided the profit by the selling price: 10 / 40.",
   2: "Gave the cost of 3 bananas (₹7.50) as a percent of ₹10.",
   3: "Gave the selling price as a percentage of the cost."})

Q("e", "count",
  "The cost price of 20 notebooks equals the selling price of 16 notebooks. What is the profit percent?",
  ["25%", "20%", "4%", "80%"], "F(20 - 16, 16) * 100",
  ["Let each notebook cost ₹1, so 20 cost ₹20.", "16 notebooks sell for ₹20.", "16 notebooks cost ₹16."],
  "16 notebooks cost ₹16 and sell for ₹20.\nProfit % = 4 / 16 x 100 = 25%.",
  "Profit % = (20 - 16) / 16 x 100.",
  {1: "Divided by 20 instead of 16.",
   2: "Took the difference in count as the percentage.",
   3: "Gave 16 / 20 as the answer."})

Q("e", "find-sp",
  "A grocer buys a bag of dal for ₹840 and wants a profit of 12.5%. How much profit will he make in rupees?",
  ["₹105", "₹945", "₹84", "₹1,050"], "840 * F(1, 8)",
  ["12.5% is 1/8.", "One eighth of 840.", "840 / 8."],
  "Profit = 12.5% of 840 = 840 / 8 = ₹105.",
  "12.5% = 1/8.",
  {1: "Gave the selling price, not the profit.",
   2: "Took only 10% of 840.",
   3: "Took 125% of 840."})

Q("e", "basic",
  "A shop bought a microwave for ₹2,400 and had to sell it for ₹2,040. What is the loss percent?",
  ["15%", "17.65%", "36%", "85%"], "F(360, 2400) * 100",
  ["Loss = 2,400 - 2,040.", "Loss = ₹360.", "Loss percent is on the cost price."],
  "Loss = ₹360.\nLoss % = 360 / 2,400 x 100 = 15%.",
  "1% of 2,400 is 24; 360 / 24 = 15.",
  {1: "Divided the loss by the selling price.",
   2: "Wrote the ₹360 loss as 36%.",
   3: "Gave the selling price as a percentage of the cost."})

Q("e", "markup",
  "A boutique buys a kurta for ₹500 and marks it 40% above cost. What is the marked price?",
  ["₹700", "₹540", "₹200", "₹300"], "500 * F(140, 100)",
  ["40% of 500 = ₹200.", "Marked price = cost + 40% of cost.", "500 + 200."],
  "Mark-up = 40% of 500 = ₹200.\nMarked price = 500 + 200 = ₹700.",
  "500 x 1.4 = 700.",
  {1: "Added ₹40 instead of 40 percent.",
   2: "Gave the mark-up, not the marked price.",
   3: "Took 40% off instead of adding it."})

Q("e", "per-unit",
  "A kirana store buys 50 kg of rice at ₹42 per kg and sells all of it at ₹48 per kg. What is the total profit?",
  ["₹300", "₹2,400", "₹6", "₹2,100"], "50 * (48 - 42)",
  ["Profit on each kg = 48 - 42.", "That is ₹6 per kg.", "50 kg x ₹6."],
  "Profit per kg = ₹6.\nTotal profit = 50 x 6 = ₹300.",
  "50 x 6 = 300.",
  {1: "Gave the total selling price.",
   2: "Gave the profit on one kg only.",
   3: "Gave the total cost price."})

Q("e", "find-sp",
  "A bookseller sold a book for ₹270 at a loss of 10%. At what price should he have sold it to gain 10%?",
  ["₹330", "₹297", "₹324", "₹300"], "F(270 * 100, 90) * F(110, 100)",
  ["First find the cost price.", "270 is 90% of the cost, so cost = ₹300.", "10% gain on ₹300."],
  "Cost = 270 / 0.9 = ₹300.\nPrice for 10% gain = 300 x 1.1 = ₹330.",
  "Selling price changes in the ratio 110 : 90: 270 x 110 / 90 = 330.",
  {1: "Added 10% to ₹270 instead of to the cost price.",
   2: "Added 20% to ₹270.",
   3: "Gave the cost price."})

Q("e", "overheads",
  "A tailor in Surat uses cloth worth ₹350 and pays ₹150 for stitching a shirt. He sells the shirt for ₹650. What is his profit percent?",
  ["30%", "85.71%", "23.08%", "15%"], "F(650 - 500, 500) * 100",
  ["Total cost = cloth + stitching.", "Total cost = ₹500.", "Profit = ₹150 on ₹500."],
  "Cost = 350 + 150 = ₹500. Profit = 650 - 500 = ₹150.\nProfit % = 150 / 500 x 100 = 30%.",
  "150 / 500 = 30 / 100.",
  {1: "Left out the stitching cost: 300 / 350.",
   2: "Divided the profit by the selling price.",
   3: "Wrote the ₹150 profit as 15%."})

Q("e", "find-sp",
  "An electronics dealer buys a music system for ₹2,750. At what price must he sell it to make a 20% profit?",
  ["₹3,300", "₹2,770", "₹550", "₹3,437.50"], "2750 * F(120, 100)",
  ["20% of 2,750 = ₹550.", "Selling price = cost + profit.", "2,750 + 550."],
  "Profit = 20% of 2,750 = ₹550.\nSelling price = ₹3,300.",
  "2,750 x 1.2 = 3,300.",
  {1: "Added ₹20 instead of 20 percent.",
   2: "Gave the profit, not the selling price.",
   3: "Added 25% instead of 20%."})

Q("e", "per-unit",
  "A vendor buys 100 eggs for ₹500. 10 eggs break on the way, and he sells the rest at ₹6 each. What is his profit percent?",
  ["8%", "20%", "7.41%", "40%"], "F(90 * 6 - 500, 500) * 100",
  ["He sells only 90 eggs.", "He gets 90 x 6 = ₹540.", "Profit = ₹40 on ₹500."],
  "Money received = 90 x 6 = ₹540.\nProfit = 540 - 500 = ₹40.\nProfit % = 40 / 500 x 100 = 8%.",
  "40 / 500 = 8 / 100.",
  {1: "Forgot the broken eggs and sold all 100.",
   2: "Divided the profit by the selling price.",
   3: "Wrote the ₹40 profit as 40%."})

Q("e", "find-cp",
  "A shop sold a table fan at a loss of ₹90, which was 6% of the cost price. What was the cost price?",
  ["₹1,500", "₹1,410", "₹5.40", "₹1,590"], "F(90 * 100, 6)",
  ["6% of the cost = ₹90.", "1% of the cost = ₹15.", "100% = ₹1,500."],
  "Cost = 90 x 100 / 6 = ₹1,500.",
  "1% = 15, so the cost is 1,500.",
  {1: "Gave the selling price (1,500 - 90).",
   2: "Found 6% of ₹90.",
   3: "Added the loss to the cost."})

Q("e", "ratio",
  "A seller's profit on a lamp is one quarter of its selling price. What is his profit percent on the cost price?",
  ["33 1/3%", "25%", "20%", "75%"], "F(1, 3) * 100",
  ["Take the selling price as 4: profit 1.", "Cost = 4 - 1 = 3.", "Profit percent = 1 / 3."],
  "Selling price 4, profit 1, cost 3.\nProfit % = 1 / 3 x 100 = 33 1/3%.",
  "Profit = 1/4 of SP means profit = 1/3 of CP.",
  {1: "Took the profit as a percentage of the selling price.",
   2: "Divided 1 by 5.",
   3: "Gave the cost as a percentage of the selling price."})

Q("e", "free",
  "A supermarket offers 'buy 2, get 1 free' on soaps. What is the real discount on the soaps?",
  ["33 1/3%", "50%", "66 2/3%", "25%"], "F(1, 3) * 100",
  ["You get 3 soaps and pay for 2.", "The free soap is 1 of the 3.", "1 / 3 of the value is free."],
  "Pay for 2, take 3: discount = 1 / 3 = 33 1/3%.",
  "Discount = free / total taken.",
  {1: "Compared the free soap with the 2 paid for.",
   2: "Gave the share paid for.",
   3: "Treated it as 1 free in 4."})

Q("e", "free",
  "A bakery offers 'buy 4 cupcakes, get 1 free'. What discount does a customer really get?",
  ["20%", "25%", "80%", "5%"], "F(1, 5) * 100",
  ["You take 5 and pay for 4.", "1 of the 5 is free.", "1 / 5 = 20%."],
  "Discount = 1 / 5 x 100 = 20%.",
  "Free items / items taken.",
  {1: "Compared the free cupcake with the 4 paid for.",
   2: "Gave the share paid for.",
   3: "Took 1 item in 5 as 5%."})

Q("e", "discount",
  "A shop sells a toaster at 10% off its marked price and still makes a 20% profit. The toaster cost the shop ₹600. What is the marked price?",
  ["₹800", "₹792", "₹780", "₹720"], "F(600 * 120, 100) * F(100, 90)",
  ["Selling price = 120% of ₹600.", "Selling price = ₹720.", "₹720 is 90% of the marked price."],
  "Selling price = 600 x 1.2 = ₹720.\nMarked price = 720 / 0.9 = ₹800.",
  "Marked price = 600 x 1.2 / 0.9 = 800.",
  {1: "Added 10% to ₹720 instead of dividing by 0.9.",
   2: "Added 20% + 10% = 30% to the cost.",
   3: "Stopped at the selling price."})

Q("e", "basic",
  "A mango seller sells mangoes at ₹60 per kg and makes a profit of ₹12 per kg. What is his profit percent?",
  ["25%", "20%", "12%", "80%"], "F(12, 48) * 100",
  ["Cost per kg = 60 - 12.", "Cost = ₹48 per kg.", "12 / 48."],
  "Cost = ₹48 per kg.\nProfit % = 12 / 48 x 100 = 25%.",
  "12 / 48 = 1 / 4.",
  {1: "Divided the profit by the selling price.",
   2: "Took the ₹12 profit as the percentage.",
   3: "Gave the cost as a percentage of the selling price."})

Q("e", "find-sp",
  "A watch is sold for ₹1,710 at a loss of 10%. For how much should it be sold to make a 5% profit?",
  ["₹1,995", "₹1,795.50", "₹1,966.50", "₹1,900"], "F(1710 * 100, 90) * F(105, 100)",
  ["First find the cost: 1,710 is 90% of it.", "Cost = ₹1,900.", "Add 5% to ₹1,900."],
  "Cost = 1,710 / 0.9 = ₹1,900.\nFor 5% profit: 1,900 x 1.05 = ₹1,995.",
  "1,710 x 105 / 90 = 1,995.",
  {1: "Added 5% to ₹1,710 instead of to the cost.",
   2: "Added 15% to ₹1,710.",
   3: "Gave the cost price."})

Q("e", "count",
  "The selling price of 25 pencils is equal to the cost price of 20 pencils. What is the loss percent?",
  ["20%", "25%", "5%", "80%"], "F(25 - 20, 25) * 100",
  ["Take the cost of a pencil as ₹1.", "25 pencils cost ₹25 and sell for ₹20.", "Loss ₹5 on ₹25."],
  "25 pencils: cost ₹25, sold for ₹20.\nLoss % = 5 / 25 x 100 = 20%.",
  "Loss % = (25 - 20) / 25 x 100.",
  {1: "Divided by 20 instead of 25.",
   2: "Took the difference in count as the percentage.",
   3: "Gave 20 / 25 as the answer."})

Q("e", "overheads",
  "An electrician buys 40 LED bulbs at ₹45 each and pays ₹200 to transport them. He sells each bulb for ₹60. What is his profit percent?",
  ["20%", "33.33%", "16.67%", "10%"], "F(40 * 60 - 2000, 2000) * 100",
  ["Total cost = 40 x 45 + 200.", "Total cost = ₹2,000.", "He sells all 40 for ₹2,400."],
  "Cost = 1,800 + 200 = ₹2,000. Selling = 40 x 60 = ₹2,400.\nProfit % = 400 / 2,000 x 100 = 20%.",
  "Cost per bulb = 45 + 5 = 50; profit 10 on 50.",
  {1: "Left out the transport cost: 15 / 45.",
   2: "Divided the profit by the selling price.",
   3: "Took the ₹10 profit per bulb as the percentage."})

Q("e", "discount",
  "A mixer grinder marked at ₹2,000 gets two successive discounts of 10% each. What is the final price?",
  ["₹1,620", "₹1,600", "₹1,980", "₹380"], "2000 * F(9, 10) ** 2",
  ["The second 10% is on the reduced price.", "After the first discount: ₹1,800.", "10% off ₹1,800."],
  "2,000 to 1,800, then 1,800 to 1,620.",
  "2,000 x 0.9 x 0.9 = 1,620.",
  {1: "Took 20% off in one go.",
   2: "Took off ₹10 twice.",
   3: "Gave the total discount."})

Q("e", "count",
  "A cloth merchant gains the cost price of 5 metres by selling 25 metres of cloth. What is his gain percent?",
  ["20%", "25%", "16.67%", "5%"], "F(5, 25) * 100",
  ["Gain = cost of 5 metres.", "Cost of 25 metres is the base.", "5 / 25."],
  "Gain % = cost of 5 m / cost of 25 m x 100 = 20%.",
  "Gain % = 5 / 25 x 100.",
  {1: "Divided by 20 metres instead of 25.",
   2: "Divided by 30 metres.",
   3: "Took the 5 metres as 5%."})

Q("e", "count",
  "By selling 33 metres of ribbon, a shopkeeper gains the selling price of 3 metres. What is his gain percent?",
  ["10%", "9.09%", "8.33%", "3%"], "F(3, 30) * 100",
  ["Gain = selling price of 3 m, so cost of 33 m = selling price of 30 m.", "Gain = 3 parts on a cost of 30 parts.", "3 / 30."],
  "Selling price of 33 m - gain = cost of 33 m = selling price of 30 m.\nGain % = 3 / 30 x 100 = 10%.",
  "When the gain is the SP of x out of n, gain % = x / (n - x) x 100.",
  {1: "Divided by 33 instead of 30.",
   2: "Added 3 to 33 instead of subtracting.",
   3: "Took the 3 metres as 3%."})

Q("e", "find-cp",
  "A dealer made a profit of ₹270, which was 18% of his cost. What was the cost price?",
  ["₹1,500", "₹48.60", "₹1,770", "₹1,350"], "F(270 * 100, 18)",
  ["18% of the cost = ₹270.", "1% = ₹15.", "100% = ₹1,500."],
  "Cost = 270 x 100 / 18 = ₹1,500.",
  "1% = 15, so the cost is 1,500.",
  {1: "Found 18% of ₹270.",
   2: "Gave the selling price.",
   3: "Rounded 18% to 20% and multiplied 270 by 5."})

Q("e", "find-sp",
  "Mr Nair buys a TV for ₹18,000 and later sells it to a friend at a loss of 5%. How much does the friend pay?",
  ["₹17,100", "₹18,900", "₹900", "₹17,995"], "18000 * F(95, 100)",
  ["5% of 18,000 = ₹900.", "Loss means the price goes down.", "18,000 - 900."],
  "Loss = ₹900.\nSelling price = 18,000 - 900 = ₹17,100.",
  "18,000 x 0.95.",
  {1: "Added 5% instead of taking it away.",
   2: "Gave the loss.",
   3: "Took off ₹5 instead of 5 percent."})

Q("e", "per-unit",
  "A small factory makes 80 water bottles at ₹125 each. It wants a total profit of ₹2,000. At what price should it sell each bottle?",
  ["₹150", "₹2,125", "₹25", "₹145"], "125 + F(2000, 80)",
  ["Profit needed per bottle = 2,000 / 80.", "That is ₹25 per bottle.", "Add it to the cost."],
  "Profit per bottle = 2,000 / 80 = ₹25.\nPrice = 125 + 25 = ₹150.",
  "Total needed = 80 x 125 + 2,000 = 12,000; 12,000 / 80 = 150.",
  {1: "Added the whole ₹2,000 to one bottle.",
   2: "Gave only the profit per bottle.",
   3: "Divided ₹2,000 by 100 bottles instead of 80."})

Q("e", "ratio",
  "The cost price and selling price of a saree are in the ratio 5 : 6. What is the profit percent?",
  ["20%", "16.67%", "1%", "120%"], "F(6 - 5, 5) * 100",
  ["Take cost 5 and selling price 6.", "Profit = 1.", "1 / 5."],
  "Profit = 1 on cost 5: 1 / 5 x 100 = 20%.",
  "(6 - 5) / 5 = 20%.",
  {1: "Divided the profit by the selling price.",
   2: "Took the difference of 1 as 1%.",
   3: "Gave the selling price as a percentage of the cost."})

Q("e", "ratio",
  "The cost price and selling price of an old phone are in the ratio 8 : 7. What is the loss percent?",
  ["12.5%", "14.29%", "1%", "87.5%"], "F(8 - 7, 8) * 100",
  ["Take cost 8 and selling price 7.", "Loss = 1.", "1 / 8."],
  "Loss = 1 on cost 8: 1 / 8 x 100 = 12.5%.",
  "1 / 8 = 12.5%.",
  {1: "Divided the loss by the selling price.",
   2: "Took the difference of 1 as 1%.",
   3: "Gave the selling price as a percentage of the cost."})

Q("e", "discount",
  "An online store gives a flat ₹250 off on a jacket priced at ₹1,250. What is the discount percent?",
  ["20%", "25%", "80%", "2.5%"], "F(250, 1250) * 100",
  ["Discount percent is on the price before the discount.", "250 / 1,250.", "250 / 1,250 = 1 / 5."],
  "Discount % = 250 / 1,250 x 100 = 20%.",
  "1,250 / 250 = 5, so the discount is one fifth.",
  {1: "Divided the discount by the price paid (₹1,000).",
   2: "Gave the share paid.",
   3: "Wrote ₹250 as 2.5 percent."})

Q("e", "basic",
  "A sweet shop makes kaju katli at a cost of ₹320 per kg and sells it at ₹400 per kg. What is the profit as a percentage of the selling price?",
  ["20%", "25%", "80%", "8%"], "F(80, 400) * 100",
  ["Profit = ₹80 per kg.", "Here the base is the selling price.", "80 / 400."],
  "Profit = 80. As a share of the selling price: 80 / 400 x 100 = 20%.",
  "80 / 400 = 1 / 5.",
  {1: "Worked out the profit on the cost price, but the question asks on the selling price.",
   2: "Gave the cost as a share of the selling price.",
   3: "Wrote ₹80 as 8%."})

Q("e", "basic",
  "A dealer bought a second-hand scooter for ₹28,000 and sold it a month later for ₹25,200. What is his loss percent?",
  ["10%", "11.11%", "28%", "90%"], "F(2800, 28000) * 100",
  ["Loss = ₹2,800.", "Loss percent is on the cost price.", "2,800 / 28,000."],
  "Loss = 28,000 - 25,200 = ₹2,800.\nLoss % = 2,800 / 28,000 x 100 = 10%.",
  "2,800 is one tenth of 28,000.",
  {1: "Divided the loss by the selling price.",
   2: "Wrote the ₹2,800 loss as 28%.",
   3: "Gave the selling price as a percentage of the cost."})

Q("e", "chain",
  "A wholesaler sells a cooler to a retailer at 20% profit. The retailer sells it to a customer at 25% profit for ₹1,500. What did the cooler cost the wholesaler?",
  ["₹1,000", "₹900", "₹1,200", "₹825"], "F(1500, 1) / (F(6, 5) * F(5, 4))",
  ["Work backwards from ₹1,500.", "The retailer's cost = 1,500 / 1.25 = ₹1,200.", "The wholesaler's cost = 1,200 / 1.2."],
  "Retailer's cost = 1,500 / 1.25 = ₹1,200.\nWholesaler's cost = 1,200 / 1.2 = ₹1,000.",
  "1,500 / (1.2 x 1.25) = 1,500 / 1.5 = 1,000.",
  {1: "Took 25% and then 20% off the selling price instead of dividing.",
   2: "Stopped at the retailer's cost.",
   3: "Took 45% off ₹1,500."})

# ---------------------------------------------------------------- medium

Q("m", "two-items",
  "A shopkeeper sells two mixers for ₹990 each. On one he gains 10% and on the other he loses 10%. What is the overall result?",
  ["Loss of ₹20", "No profit, no loss", "Gain of ₹20", "Loss of ₹19.80"], "990 * 2 - (F(990, 1) / F(11, 10) + F(990, 1) / F(9, 10))",
  ["Find each cost price.", "First cost = 990 / 1.1 = ₹900; second = 990 / 0.9 = ₹1,100.", "Total cost ₹2,000; total sale ₹1,980."],
  "Costs: ₹900 and ₹1,100, total ₹2,000.\nSales: ₹1,980. Loss = ₹20.",
  "Same selling price with equal gain and loss of r% always gives a loss of r^2/100 % of cost: 1% of ₹2,000.",
  {1: "Assumed the 10% gain and 10% loss cancel.",
   2: "Got the size right but the direction wrong.",
   3: "Took 1% of the total selling price instead of the total cost."},
  values=[F(-20), F(0), F(20), F(-99, 5)])

Q("m", "weights",
  "A dishonest grocer says he sells rice at cost price, but uses a 900 g weight in place of 1 kg. What is his gain percent?",
  ["11 1/9%", "10%", "9 1/11%", "90%"], "F(100, 900) * 100",
  ["He gives 900 g but charges for 1,000 g.", "He gains 100 g on every 900 g he gives.", "100 / 900."],
  "Gain = 100 g on 900 g given.\nGain % = 100 / 900 x 100 = 11 1/9%.",
  "Gain % = error / (true weight given) x 100.",
  {1: "Divided the 100 g by 1,000 g.",
   2: "Divided 100 by 1,100.",
   3: "Gave the 900 g as a share of 1 kg."})

Q("m", "weights",
  "A trader sells sugar at 10% above cost price and also uses a weight of 900 g for 1 kg. What is his actual gain percent?",
  ["22 2/9%", "20%", "21%", "11 1/9%"], "(F(11, 10) / F(9, 10) - 1) * 100",
  ["For 900 g of cost he charges 1.1 times the cost of 1 kg.", "Gain factor = 1.1 / 0.9.", "1.1 / 0.9 = 11 / 9."],
  "Cost of goods given = 0.9 (per kg price 1). Money taken = 1.1.\nGain = 1.1 / 0.9 - 1 = 2/9 = 22 2/9%.",
  "Factor = (1 + markup) / (fraction of weight given).",
  {1: "Added the 10% markup and the 10% short weight.",
   2: "Multiplied 1.1 by 1.1 instead of dividing by 0.9.",
   3: "Ignored the 10% markup."})

Q("m", "markup-discount",
  "A shop marks its goods 30% above cost and allows a 10% discount. What is its profit percent?",
  ["17%", "20%", "3%", "27%"], "(F(13, 10) * F(9, 10) - 1) * 100",
  ["Take the cost as 100: marked price 130.", "10% off 130 = 117.", "Profit = 17 on 100."],
  "Marked 130, sold at 117.\nProfit = 17%.",
  "30 - 10 - (30 x 10)/100 = 17.",
  {1: "Subtracted 10 from 30.",
   2: "Kept only the product term.",
   3: "Took 10% off the 30% mark-up only."})

Q("m", "markup-discount",
  "A sofa is marked at ₹1,800. The shop gives a 15% discount and still makes a 2% profit. What did the sofa cost the shop?",
  ["₹1,500", "₹1,530", "₹1,499.40", "₹1,560.60"], "F(1800 * 85, 100) / F(102, 100)",
  ["Selling price = 85% of 1,800.", "Selling price = ₹1,530.", "₹1,530 is 102% of the cost."],
  "Selling price = 1,530.\nCost = 1,530 / 1.02 = ₹1,500.",
  "1,800 x 0.85 / 1.02 = 1,500.",
  {1: "Stopped at the selling price.",
   2: "Took 2% off ₹1,530 instead of dividing by 1.02.",
   3: "Added 2% to ₹1,530."})

Q("m", "logic",
  "If a shopkeeper doubles the selling price of an article, his profit becomes three times as much. What is his present profit percent?",
  ["100%", "50%", "300%", "33 1/3%"], "100",
  ["Let cost = C and selling price = S.", "2S - C = 3(S - C).", "That gives S = 2C."],
  "2S - C = 3S - 3C, so S = 2C.\nProfit = C, so the profit percent is 100%.",
  "S = 2C at once from 2S - C = 3(S - C).",
  {1: "Thought doubling the price adds half to the profit.",
   2: "Gave the profit percent after doubling the price.",
   3: "Took 1 / 3 because the profit becomes three times."})

Q("m", "logic",
  "The loss when a cupboard is sold for ₹420 is equal to the profit when it is sold for ₹540. What is its cost price?",
  ["₹480", "₹60", "₹960", "₹120"], "F(420 + 540, 2)",
  ["Cost - 420 = 540 - cost.", "2 x cost = 960.", "Cost is halfway between the two prices."],
  "C - 420 = 540 - C, so C = 960 / 2 = ₹480.",
  "Equal loss and profit put the cost midway between the two prices.",
  {1: "Gave the profit or loss amount.",
   2: "Added the prices but did not halve.",
   3: "Gave the difference between the two prices."})

Q("m", "logic",
  "A lamp seller earns 5% more of the cost price when he sells a lamp for ₹1,200 instead of ₹1,140. What is the cost price of the lamp?",
  ["₹1,200", "₹1,260", "₹300", "₹1,140"], "F(60 * 100, 5)",
  ["The difference in selling prices is ₹60.", "₹60 is 5% of the cost price.", "Cost = 60 / 0.05."],
  "60 = 5% of cost, so cost = 60 x 100 / 5 = ₹1,200.",
  "1% of cost = ₹12, so cost = ₹1,200.",
  {1: "Added ₹60 to ₹1,200.",
   2: "Multiplied 60 by 5 instead of dividing by 5%.",
   3: "Took the lower selling price as the cost."})

Q("m", "chain",
  "A sells a sewing machine to B at 20% profit, and B sells it to C at a 10% loss. C pays ₹2,160 for it. What did the machine cost A?",
  ["₹2,000", "₹1,800", "₹2,400", "₹1,944"], "F(2160, 1) / (F(12, 10) * F(9, 10))",
  ["B's selling price is 90% of B's cost.", "B's cost = 2,160 / 0.9 = ₹2,400.", "A's cost = 2,400 / 1.2."],
  "B's cost = 2,160 / 0.9 = 2,400.\nA's cost = 2,400 / 1.2 = ₹2,000.",
  "2,160 / (1.2 x 0.9) = 2,160 / 1.08 = 2,000.",
  {1: "Undid only the 20% profit.",
   2: "Stopped at B's cost.",
   3: "Treated the chain as a net 10% gain and took 10% off ₹2,160."})

Q("m", "per-unit",
  "Vijay buys some lemons at 3 for ₹10 and an equal number at 2 for ₹10. He mixes them and sells them at 5 for ₹20. What is his overall result?",
  ["4% loss", "No profit, no loss", "4% profit", "20% profit"], "-4",
  ["Take 6 lemons of each kind.", "Cost = 6 x 10/3 + 6 x 5 = 20 + 30 = ₹50 for 12 lemons.", "He sells 12 lemons at ₹4 each = ₹48."],
  "12 lemons cost ₹50 and sell for ₹48.\nLoss = 2 / 50 x 100 = 4%.",
  "Average cost per lemon = (3.33 + 5) / 2 = 4.17 > 4, so it is a loss.",
  {1: "Averaged the counts (2.5 for ₹10 = ₹4 each) instead of the prices.",
   2: "Got the size right but the direction wrong.",
   3: "Compared the ₹4 selling price with the cheaper lemons only."},
  values=[F(-4), F(0), F(4), F(20)])

Q("m", "ratio",
  "A medical store earns a profit of 20% on its selling price. What is its profit percent on cost price?",
  ["25%", "20%", "16.67%", "80%"], "F(20, 80) * 100",
  ["Take the selling price as 100: profit 20.", "Cost = 80.", "20 / 80."],
  "Selling price 100, profit 20, cost 80.\nProfit on cost = 20 / 80 x 100 = 25%.",
  "r% on SP = r / (100 - r) on CP.",
  {1: "Assumed the percentage is the same on both bases.",
   2: "Divided 20 by 120.",
   3: "Gave the cost as a percentage of the selling price."})

Q("m", "markup-discount",
  "A wedding lehenga costs a shop ₹800. The shop wants a 10% profit after giving a 12% discount. What marked price should it put on the lehenga?",
  ["₹1,000", "₹985.60", "₹976", "₹880"], "F(880 * 100, 88)",
  ["Selling price = 110% of 800 = ₹880.", "₹880 is 88% of the marked price.", "Marked price = 880 / 0.88."],
  "Selling price = ₹880.\nMarked price = 880 / 0.88 = ₹1,000.",
  "800 x 1.1 / 0.88 = 1,000.",
  {1: "Added 12% to ₹880 instead of dividing by 0.88.",
   2: "Added 10% + 12% = 22% to the cost.",
   3: "Stopped at the selling price."})

Q("m", "two-items",
  "A trader bought two bikes for a total of ₹12,000. He sold the first at a 20% loss and the second at a 30% profit, and overall made neither profit nor loss. What did the first bike cost?",
  ["₹7,200", "₹4,800", "₹6,000", "₹2,400"], "F(12000 * 3, 5)",
  ["The loss on the first equals the profit on the second.", "0.2a = 0.3b, so a : b = 3 : 2.", "a = 3/5 of 12,000."],
  "0.2a = 0.3b gives a : b = 3 : 2.\nFirst bike = 12,000 x 3 / 5 = ₹7,200.",
  "Costs are in the inverse ratio of the percentages: 30 : 20.",
  {1: "Gave the cost of the second bike.",
   2: "Split the total equally.",
   3: "Gave the difference between the two costs."})

Q("m", "per-unit",
  "By selling 45 lemons for ₹40, a vendor loses 20%. How many lemons must he sell for ₹24 to gain 20%?",
  ["18", "27", "20", "24"], "F(24, 1) / (F(40, 45) / F(8, 10) * F(12, 10))",
  ["Cost of 45 lemons = 40 / 0.8 = ₹50.", "For a 20% gain, 45 lemons must sell for ₹60.", "₹24 is 24 / 60 of that."],
  "Cost of 45 lemons = ₹50; for 20% gain they must fetch ₹60.\n₹24 buys 45 x 24 / 60 = 18 lemons.",
  "Count = 45 x 24 x 0.8 / (40 x 1.2) = 18.",
  {1: "Kept the old rate of 45 for ₹40.",
   2: "Took the cost of a lemon as ₹1 and added 20%.",
   3: "Took the cost of a lemon as ₹1 and forgot the gain."})

Q("m", "logic",
  "A cycle shop sold a cycle at a 12% gain. If it had sold the cycle for ₹54 more, it would have gained 18%. What is the cost price?",
  ["₹900", "₹450", "₹300", "₹954"], "F(54 * 100, 6)",
  ["The extra ₹54 equals 18% - 12% of the cost.", "6% of cost = ₹54.", "Cost = 54 / 0.06."],
  "6% of cost = 54, so cost = ₹900.",
  "1% = 9, so the cost is 900.",
  {1: "Treated ₹54 as 12% of the cost.",
   2: "Treated ₹54 as 18% of the cost.",
   3: "Added ₹54 to the cost price."})

Q("m", "markup-discount",
  "A store gives a 25% discount and still makes a 20% profit. If an item costs the store ₹450, what is its marked price?",
  ["₹720", "₹652.50", "₹675", "₹540"], "F(450 * 120, 100) / F(75, 100)",
  ["Selling price = 120% of 450 = ₹540.", "₹540 is 75% of the marked price.", "540 / 0.75."],
  "Selling price = ₹540.\nMarked price = 540 / 0.75 = ₹720.",
  "450 x 1.2 / 0.75 = 720.",
  {1: "Added 20% + 25% = 45% to the cost.",
   2: "Added 25% to ₹540 instead of dividing by 0.75.",
   3: "Stopped at the selling price."})

Q("m", "free",
  "A retailer marks his goods 32% above cost and then offers 'buy 10, get 1 free'. What is his profit percent?",
  ["20%", "32%", "22%", "18.8%"], "(F(132, 10) / 11 - 1) * 100",
  ["For 11 items he gets the price of 10.", "Money = 10 x 1.32 = 13.2 (cost of one item = 1).", "Cost of 11 items = 11."],
  "Money for 11 items = 13.2; cost = 11.\nProfit = 2.2 / 11 = 20%.",
  "1.32 x 10 / 11 = 1.2.",
  {1: "Ignored the free item.",
   2: "Took 10% off the 32%.",
   3: "Treated the offer as a 10% discount: 1.32 x 0.9."})

Q("m", "two-items",
  "Geeta bought two sarees for ₹1,500 and ₹2,500. She sold the first at a 20% profit and the second at a 10% loss. What is her overall result?",
  ["1.25% profit", "5% profit", "1.25% loss", "10% profit"], "F(5, 4)",
  ["First saree sells for 1,500 x 1.2 = ₹1,800.", "Second sells for 2,500 x 0.9 = ₹2,250.", "Total ₹4,050 on a cost of ₹4,000."],
  "Sales = 1,800 + 2,250 = ₹4,050; cost = ₹4,000.\nProfit = 50 / 4,000 x 100 = 1.25%.",
  "Profit ₹300 - loss ₹250 = ₹50 on ₹4,000.",
  {1: "Averaged 20% and -10% without weighting by cost.",
   2: "Got the size right but the direction wrong.",
   3: "Subtracted 10 from 20."},
  values=[F(5, 4), F(5), F(-5, 4), F(10)])

Q("m", "markup-discount",
  "A shop marks a jacket 20% above cost and then gives a 20% discount. What is the result for the shop?",
  ["4% loss", "No profit, no loss", "4% profit", "2% loss"], "-4",
  ["Take cost 100: marked 120.", "20% off 120 = 96.", "Sold for 96 on a cost of 100."],
  "Marked 120, sold at 96 on cost 100.\nLoss = 4%.",
  "20 - 20 - 4 = -4.",
  {1: "Assumed the mark-up and discount cancel.",
   2: "Got the size right but the direction wrong.",
   3: "Halved the right answer."},
  values=[F(-4), F(0), F(4), F(-2)])

Q("m", "logic",
  "A toy costs ₹80 to make and is sold at 25% profit. The making cost then rises by 20%, and the shop raises its price by only 8%. What is the new profit percent?",
  ["12.5%", "13%", "12%", "11.11%"], "(F(100 * 108, 100) - 96) / 96 * 100",
  ["Old selling price = ₹100.", "New cost = ₹96; new selling price = ₹108.", "Profit ₹12 on ₹96."],
  "New cost = 96, new price = 108.\nProfit % = 12 / 96 x 100 = 12.5%.",
  "1.25 x 1.08 / 1.2 = 1.125.",
  {1: "Added and subtracted the changes: 25 - 20 + 8.",
   2: "Took the ₹12 profit as the percentage.",
   3: "Divided the profit by the new selling price."})

Q("m", "logic",
  "Rakesh sold a sofa at a 15% profit. Had he bought it for 20% less and sold it for ₹300 less, he would still have gained 25%. What did the sofa cost him?",
  ["₹2,000", "₹1,200", "₹3,000", "₹1,500"], "F(300, 1) / (F(115, 100) - F(125, 100) * F(80, 100))",
  ["Let the cost be C: he sold it for 1.15C.", "New cost 0.8C, new price 1.25 x 0.8C = C.", "1.15C - 300 = C."],
  "1.15C - 300 = 1.25 x 0.8C = C, so 0.15C = 300 and C = ₹2,000.",
  "The new selling price is exactly the old cost, so ₹300 = 15% of C.",
  {1: "Divided ₹300 by 25%.",
   2: "Divided ₹300 by the 10-point gap between 25% and 15%.",
   3: "Divided ₹300 by 20%."})

Q("m", "logic",
  "A seller loses x% when he sells a cupboard for ₹1,920 and gains x% when he sells it for ₹2,560. What is x?",
  ["14 2/7%", "12.5%", "16 2/3%", "33 1/3%"], "F(320, 2240) * 100",
  ["Equal percentage loss and gain put the cost midway: ₹2,240.", "The loss is ₹320.", "320 / 2,240."],
  "C(1 - x) = 1,920 and C(1 + x) = 2,560 give C = ₹2,240.\nx = 320 / 2,240 = 1/7 = 14 2/7%.",
  "Cost = average of the two prices; x = half the gap / cost.",
  {1: "Divided ₹320 by the higher price.",
   2: "Divided ₹320 by the lower price.",
   3: "Divided the full gap of ₹640 by the lower price."})

Q("m", "discount",
  "On a fridge marked ₹5,000, one shop gives a single discount of 30%, and another gives two successive discounts of 20% and 10%. How much more does the second shop charge?",
  ["₹100", "₹0", "₹3,600", "₹3,500"], "5000 * F(8, 10) * F(9, 10) - 5000 * F(7, 10)",
  ["First shop: 70% of 5,000.", "Second shop: 5,000 x 0.8 x 0.9.", "₹3,500 against ₹3,600."],
  "First shop: ₹3,500. Second shop: ₹3,600.\nDifference = ₹100.",
  "20% and 10% make 28%, not 30%: the gap is 2% of 5,000.",
  {1: "Assumed 20% and 10% equal a single 30%.",
   2: "Gave the second shop's price.",
   3: "Gave the first shop's price."})

Q("m", "markup-discount",
  "A trader buys cloth at ₹180 per metre and marks it 25% above cost. He then gives a discount of ₹15 per metre. What is his profit percent?",
  ["16 2/3%", "10%", "14 2/7%", "25%"], "F(225 - 15 - 180, 180) * 100",
  ["Marked price = ₹225 per metre.", "Selling price = 225 - 15 = ₹210.", "Profit ₹30 on ₹180."],
  "Marked 225, sold at 210. Profit = 30.\nProfit % = 30 / 180 x 100 = 16 2/3%.",
  "30 / 180 = 1 / 6.",
  {1: "Read the ₹15 discount as 15% and subtracted it from 25%.",
   2: "Divided the profit by the selling price.",
   3: "Ignored the discount."})

Q("m", "logic",
  "If a vendor sells a basket at 2/3 of its usual price, he makes a loss of 10%. What profit percent does he make at the usual price?",
  ["35%", "50%", "23 1/3%", "33 1/3%"], "(F(9, 10) * F(3, 2) - 1) * 100",
  ["2/3 of the usual price = 0.9 x cost.", "Usual price = 0.9 x 3/2 of cost.", "That is 1.35 x cost."],
  "(2/3)S = 0.9C, so S = 1.35C.\nProfit = 35%.",
  "0.9 x 1.5 = 1.35.",
  {1: "Ignored the loss and took 3/2 - 1.",
   2: "Added one third of the cost to 0.9 of the cost.",
   3: "Treated the one-third cut as a one-third profit."})

Q("m", "per-unit",
  "A shopkeeper buys 80 kg of sugar at ₹40 per kg. He sells 30 kg at a 10% profit. At what price per kg must he sell the rest to make 20% profit on the whole?",
  ["₹50.40", "₹48", "₹52", "₹44"], "(F(80 * 40 * 12, 10) - 30 * 44) / 50",
  ["He needs 120% of ₹3,200 = ₹3,840 in all.", "The first 30 kg bring 30 x 44 = ₹1,320.", "The other 50 kg must bring ₹2,520."],
  "Total needed = ₹3,840. First part = ₹1,320.\nRest = 2,520 / 50 = ₹50.40 per kg.",
  "The first part is 10 points short on 30 kg; the other 50 kg must make that up.",
  {1: "Used a 20% profit on the rest only.",
   2: "Used a 30% profit on the rest (20 + 10).",
   3: "Used the same 10% profit as the first part."})

Q("m", "mixture",
  "A tea seller mixes tea costing ₹180 per kg and ₹240 per kg in the ratio 2 : 1 and sells the mixture at ₹240 per kg. What is his profit percent?",
  ["20%", "14.29%", "33.33%", "16.67%"], "(240 - F(2 * 180 + 240, 3)) / F(2 * 180 + 240, 3) * 100",
  ["Cost of 3 kg = 2 x 180 + 240.", "Cost per kg = 600 / 3 = ₹200.", "Profit ₹40 on ₹200."],
  "Cost per kg = 200. Profit = 40.\nProfit % = 40 / 200 x 100 = 20%.",
  "Weighted cost 200; 240 / 200 = 1.2.",
  {1: "Mixed 1 : 1 and got a cost of ₹210.",
   2: "Compared ₹240 with the cheaper tea only.",
   3: "Divided the profit by the selling price."})

Q("m", "break-even",
  "A home bakery pays ₹24,000 a month for rent and staff. Each cake costs ₹15 in ingredients and sells for ₹35. How many cakes must it sell in a month to break even?",
  ["1,200", "1,600", "480", "686"], "F(24000, 35 - 15)",
  ["Each cake leaves ₹20 after ingredients.", "That ₹20 goes towards the ₹24,000.", "24,000 / 20."],
  "Each cake adds 35 - 15 = ₹20.\nCakes to break even = 24,000 / 20 = 1,200.",
  "Fixed cost / (price - cost per item).",
  {1: "Divided the fixed cost by the ingredient cost per cake.",
   2: "Divided by 35 + 15.",
   3: "Divided the fixed cost by the selling price."})

Q("m", "break-even",
  "A tiffin service spends ₹18,000 a month on rent and gas, plus ₹45 per meal on food. It charges ₹75 per meal. How many meals must it sell in a month to make a profit of ₹12,000?",
  ["1,000", "600", "400", "250"], "F(18000 + 12000, 75 - 45)",
  ["Each meal leaves ₹30 after food.", "It must cover ₹18,000 and earn ₹12,000.", "30,000 / 30."],
  "Needed = 18,000 + 12,000 = ₹30,000.\nMeals = 30,000 / 30 = 1,000.",
  "(fixed cost + target) / margin per meal.",
  {1: "Worked out only the break-even point.",
   2: "Covered the target profit but forgot the fixed cost.",
   3: "Divided ₹30,000 by 45 + 75."})

Q("m", "markup-discount",
  "A showroom marks its goods 50% above cost. What discount can it give and still make a 20% profit?",
  ["20%", "30%", "33 1/3%", "25%"], "(1 - F(12, 15)) * 100",
  ["Take cost 100: marked price 150.", "It must sell at 120.", "Discount = 30 on 150."],
  "Marked 150, selling price 120.\nDiscount = 30 / 150 x 100 = 20%.",
  "1.2 / 1.5 = 0.8.",
  {1: "Subtracted 20 from 50.",
   2: "Gave the discount that leaves no profit at all.",
   3: "Divided 30 by 120 instead of 150."})

Q("m", "chain",
  "A sells a laptop to B at 10% profit, and B sells it to C at 20% profit. C pays ₹264 more than A's cost price. What was A's cost price?",
  ["₹825", "₹880", "₹1,320", "₹1,089"], "F(264, 1) / (F(11, 10) * F(12, 10) - 1)",
  ["C pays 1.1 x 1.2 = 1.32 times A's cost.", "So 0.32 of A's cost = ₹264.", "A's cost = 264 / 0.32."],
  "0.32 x cost = 264, so cost = ₹825.",
  "Net mark-up = 10 + 20 + 2 = 32%.",
  {1: "Took the net mark-up as 30%.",
   2: "Took the net mark-up as 20%.",
   3: "Gave the price C paid."})

Q("m", "weights",
  "A cheating merchant gets 20% extra goods when buying (by using a heavy weight) and gives 10% less when selling (by using a light weight). If he buys and sells at the same listed price, what is his gain percent?",
  ["33 1/3%", "30%", "32%", "8%"], "(F(12, 10) / F(9, 10) - 1) * 100",
  ["For ₹1 he gets 1.2 units of goods.", "For ₹1 he gives only 0.9 units.", "Gain factor = 1.2 / 0.9."],
  "1.2 / 0.9 = 4/3, so the gain is 33 1/3%.",
  "Gain factor = (1 + buying cheat) / (1 - selling cheat).",
  {1: "Added 20% and 10%.",
   2: "Multiplied 1.2 by 1.1.",
   3: "Multiplied by 0.9 instead of dividing."})

Q("m", "markup-discount",
  "A shop sells a trolley bag at a 12% discount and still makes a 10% profit. By what percent is the marked price above the cost price?",
  ["25%", "22%", "23.2%", "2%"], "(F(11, 10) / F(88, 100) - 1) * 100",
  ["Take cost 100; selling price 110.", "110 is 88% of the marked price.", "Marked price = 110 / 0.88 = 125."],
  "Marked price = 110 / 0.88 = 125.\nIt is 25% above cost.",
  "1.1 / 0.88 = 1.25.",
  {1: "Added 12 and 10.",
   2: "Multiplied 1.1 by 1.12.",
   3: "Subtracted 10 from 12."})

Q("m", "per-unit",
  "A coconut seller buys 120 coconuts at ₹25 each. 20 of them turn out to be spoilt. At what price must he sell each good coconut to make 20% profit overall?",
  ["₹36", "₹30", "₹35", "₹43.20"], "F(120 * 25 * 12, 10) / 100",
  ["Total cost = 120 x 25 = ₹3,000.", "He needs ₹3,600 in all.", "Only 100 coconuts can be sold."],
  "Needed = 1.2 x 3,000 = ₹3,600 from 100 coconuts.\nPrice = ₹36 each.",
  "3,600 / 100 = 36.",
  {1: "Either forgot the spoilt coconuts or forgot the profit.",
   2: "Took 20% profit only on the cost of the good coconuts (₹2,500).",
   3: "Added 20% twice."})

Q("m", "logic",
  "An almirah sold for ₹720 gives a loss. Sold for ₹1,040, it gives a profit three times that loss. What is its cost price?",
  ["₹800", "₹880", "₹320", "₹960"], "720 + F(1040 - 720, 4)",
  ["Loss + profit = 1,040 - 720 = ₹320.", "Loss : profit = 1 : 3.", "Loss = 320 / 4 = ₹80."],
  "Loss = 80, so cost = 720 + 80 = ₹800.\nCheck: profit at 1,040 = 240 = 3 x 80.",
  "Split the gap of ₹320 in 1 : 3 from the lower price.",
  {1: "Took the cost as the average of the two prices.",
   2: "Gave the gap between the prices.",
   3: "Split ₹320 in 3 : 1 instead of 1 : 3."})

Q("m", "two-items",
  "A dealer pays ₹50,000 for 20 identical phones. He sells 15 at a 20% profit each and the other 5 at a 10% loss each. What is his overall profit percent?",
  ["12.5%", "10%", "5%", "15%"], "(15 * 2500 * F(12, 10) + 5 * 2500 * F(9, 10) - 50000) / 50000 * 100",
  ["Each phone costs ₹2,500.", "Profit on 15 phones = 15 x 500; loss on 5 = 5 x 250.", "7,500 - 1,250 = 6,250."],
  "Net profit = 7,500 - 1,250 = ₹6,250 on ₹50,000 = 12.5%.",
  "Weighted: (15 x 20 - 5 x 10) / 20 = 12.5.",
  {1: "Subtracted 10 from 20.",
   2: "Averaged 20 and -10 without weighting.",
   3: "Counted the profit on 15 phones but forgot the loss on 5."})

Q("m", "markup-discount",
  "A dealer gives a 10% discount on the marked price and makes an 8% profit. His profit on an item is ₹48. What is its marked price?",
  ["₹720", "₹648", "₹600", "₹712.80"], "F(48 * 100, 8) * F(108, 100) / F(9, 10)",
  ["8% of cost = ₹48, so cost = ₹600.", "Selling price = ₹648.", "₹648 is 90% of the marked price."],
  "Cost = 600, selling price = 648.\nMarked price = 648 / 0.9 = ₹720.",
  "600 x 1.08 / 0.9 = 720.",
  {1: "Stopped at the selling price.",
   2: "Stopped at the cost price.",
   3: "Added 10% to ₹648 instead of dividing by 0.9."})

Q("m", "per-unit",
  "Suresh buys 20 kg of mangoes for ₹800. 15% of them are rotten, and he sells the rest at ₹50 per kg. What is his overall result?",
  ["6.25% profit", "25% profit", "6.25% loss", "10% profit"], "F(25, 4)",
  ["Good mangoes = 85% of 20 kg = 17 kg.", "He gets 17 x 50 = ₹850.", "Profit ₹50 on ₹800."],
  "Sold 17 kg for ₹850 against a cost of ₹800.\nProfit = 50 / 800 x 100 = 6.25%.",
  "0.85 x 50 / 40 = 1.0625.",
  {1: "Forgot the rotten mangoes.",
   2: "Got the size right but the direction wrong.",
   3: "Took 25% - 15%."},
  values=[F(25, 4), F(25), F(-25, 4), F(10)])

Q("m", "logic",
  "A cycle is sold at an 18% profit. If both the cost price and the selling price were ₹100 less, the profit would be 20%. What is the cost price?",
  ["₹1,000", "₹500", "₹5,000", "₹1,180"], "F(20, F(2, 100))",
  ["1.18C - 100 = 1.2(C - 100).", "1.18C - 100 = 1.2C - 120.", "0.02C = 20."],
  "1.18C - 100 = 1.2C - 120, so 0.02C = 20 and C = ₹1,000.",
  "Profit stays the same in rupees (0.18C), and 0.18C = 0.2(C - 100).",
  {1: "Treated ₹100 as 20% of the cost.",
   2: "Dropped the 120 and got 0.02C = 100.",
   3: "Gave the selling price."})

Q("m", "logic",
  "A shop sold an inverter at a 20% loss. Had it sold it for ₹200 more, it would have gained 5%. What is the cost price?",
  ["₹800", "₹1,000", "₹4,000", "₹640"], "F(200 * 100, 25)",
  ["The ₹200 covers a swing from -20% to +5%.", "That is 25% of the cost.", "Cost = 200 / 0.25."],
  "25% of cost = 200, so cost = ₹800.",
  "Swing = 20 + 5 = 25 points.",
  {1: "Treated ₹200 as 20% of the cost.",
   2: "Treated ₹200 as 5% of the cost.",
   3: "Gave the selling price at a 20% loss."})

# ---------------------------------------------------------------- hard

Q("h", "weights",
  "A shopkeeper marks his goods 20% above cost, gives a 10% discount, and also uses a 900 g weight for 1 kg. What is his real gain percent?",
  ["20%", "8%", "18%", "18.8%"], "(F(12, 10) * F(9, 10) / F(9, 10) - 1) * 100",
  ["Price charged per 'kg' = 1.2 x 0.9 = 1.08 times the cost of 1 kg.", "He gives only 0.9 kg.", "Gain factor = 1.08 / 0.9."],
  "Money taken = 1.08; goods given cost 0.9.\nGain = 1.08 / 0.9 - 1 = 20%.",
  "The 10% discount and the 900 g weight cancel: you are left with the 20% mark-up.",
  {1: "Ignored the false weight.",
   2: "Added 8% and 10%.",
   3: "Multiplied 1.08 by 1.1 instead of dividing by 0.9."})

Q("h", "two-items",
  "A dealer sells two cars for the same price. On one he gains 25% and on the other he loses 25%. What is his overall result?",
  ["6.25% loss", "No profit, no loss", "6.25% profit", "12.5% loss"], "F(-25, 4)",
  ["Take the selling price of each as 100.", "Costs = 100 / 1.25 = 80 and 100 / 0.75 = 133.33.", "Total cost 213.33 against sales of 200."],
  "Costs: 80 and 400/3, total 640/3. Sales: 200.\nLoss = (640/3 - 200) / (640/3) = 40/640 = 6.25%.",
  "Equal gain and loss of r% on the same selling price: loss = r^2/100 % = 6.25%.",
  {1: "Assumed equal gain and loss cancel.",
   2: "Got the size right but the direction wrong.",
   3: "Took r / 2 instead of r^2 / 100."},
  values=[F(-25, 4), F(0), F(25, 4), F(-25, 2)])

Q("h", "chain",
  "A sells a machine to B at 20% profit, B sells it to C at 25% profit, and C sells it to D at 20% loss. D pays ₹12,000. What did the machine cost A?",
  ["₹10,000", "₹9,600", "₹15,000", "₹9,000"], "F(12000, 1) / (F(6, 5) * F(5, 4) * F(4, 5))",
  ["D's price = A's cost x 1.2 x 1.25 x 0.8.", "1.2 x 1.25 = 1.5; 1.5 x 0.8 = 1.2.", "A's cost = 12,000 / 1.2."],
  "Factor = 1.2 x 1.25 x 0.8 = 1.2.\nA's cost = 12,000 / 1.2 = ₹10,000.",
  "1.25 x 0.8 = 1, so only the first 20% is left.",
  {1: "Added the percentages to 25% and divided by 1.25.",
   2: "Undid only the last step (the 20% loss).",
   3: "Took 25% off D's price."})

Q("h", "markup-discount",
  "After two successive discounts of 20% and 10%, a shop still makes an 8% profit. By what percent is the marked price above the cost price?",
  ["50%", "38%", "36%", "35%"], "(F(108, 100) / (F(8, 10) * F(9, 10)) - 1) * 100",
  ["The shop gets 0.8 x 0.9 = 0.72 of the marked price.", "0.72 x marked = 1.08 x cost.", "Marked / cost = 1.08 / 0.72."],
  "Marked / cost = 1.08 / 0.72 = 1.5.\nMarked price is 50% above cost.",
  "1.08 / 0.72 = 3/2.",
  {1: "Added 8 + 20 + 10.",
   2: "Added 8 to the combined discount of 28.",
   3: "Used only the first discount: 1.08 / 0.8."})

Q("h", "markup-discount",
  "A trader buys goods at a 20% discount on the list price and sells them at 10% above the list price. What is his profit percent?",
  ["37.5%", "30%", "32%", "27 3/11%"], "(F(11, 10) / F(8, 10) - 1) * 100",
  ["Take the list price as 100.", "He pays 80 and sells for 110.", "Profit 30 on 80."],
  "Cost 80, selling price 110.\nProfit = 30 / 80 x 100 = 37.5%.",
  "1.1 / 0.8 = 1.375.",
  {1: "Added 20 and 10.",
   2: "Multiplied 1.1 by 1.2.",
   3: "Divided the profit by the selling price."})

Q("h", "mixture",
  "A wholesaler bought 100 kg of wheat at ₹30 per kg. He sold part of it at a 20% profit and the rest at a 10% loss, making 14% profit on the whole. How many kg did he sell at a profit?",
  ["80 kg", "20 kg", "70 kg", "24 kg"], "F(14 + 10, 20 + 10) * 100",
  ["Let x kg be sold at a profit.", "0.2x - 0.1(100 - x) = 14 (as a share of ₹30 per kg).", "0.3x = 24."],
  "20x - 10(100 - x) = 14 x 100, so 30x = 2,400 and x = 80 kg.",
  "Alligation: 20 - 14 = 6 and 14 - (-10) = 24, so the ratio is 24 : 6 = 4 : 1.",
  {1: "Gave the quantity sold at a loss.",
   2: "Took 14 / 20 of 100 kg.",
   3: "Stopped at the alligation difference of 24."})

Q("h", "weights",
  "A dishonest dealer says he sells at 4% below cost price, but he gives only 840 g when he charges for 1 kg. What is his gain percent?",
  ["14 2/7%", "12%", "19 1/21%", "16%"], "(F(96, 100) / F(84, 100) - 1) * 100",
  ["He charges 0.96 times the cost of 1 kg.", "He gives goods costing 0.84 of 1 kg.", "Gain factor = 0.96 / 0.84."],
  "0.96 / 0.84 = 8/7.\nGain = 1/7 = 14 2/7%.",
  "Gain factor = (1 - 4%) / (1 - 16%).",
  {1: "Subtracted 4 from 16.",
   2: "Ignored the 4% price cut.",
   3: "Took the 160 g shortfall as 16% and ignored the price cut."})

Q("h", "logic",
  "A trader makes a 10% profit on a washing machine. If he had bought it for 10% less and sold it for ₹33 more, his profit would have been 25%. What is the cost price?",
  ["₹1,320", "₹220", "₹1,452", "₹264"], "F(33, 1) / (F(125, 100) * F(9, 10) - F(11, 10))",
  ["Let the cost be C; it sold for 1.1C.", "New cost 0.9C, new price 1.25 x 0.9C = 1.125C.", "1.1C + 33 = 1.125C."],
  "1.1C + 33 = 1.125C, so 0.025C = 33 and C = ₹1,320.",
  "The new price is 1.125C; the gap 0.025C = 33.",
  {1: "Left the cost unchanged: 1.1C + 33 = 1.25C.",
   2: "Gave the selling price.",
   3: "Treated ₹33 as 12.5% of the cost."})

Q("h", "two-items",
  "A shopkeeper sells three-fourths of his stock at a 24% profit and the rest at a loss of x%. Overall he makes a 15% profit. What is x?",
  ["12", "9", "3", "4"], "(F(3, 4) * 24 - 15) / F(1, 4)",
  ["Overall = 3/4 x 24 - 1/4 x x.", "3/4 x 24 = 18.", "18 - x/4 = 15."],
  "18 - x/4 = 15, so x/4 = 3 and x = 12.",
  "The extra 3 points from the first part must be wiped out by one quarter of the stock: 3 x 4.",
  {1: "Took 24 - 15.",
   2: "Stopped at 18 - 15 = 3.",
   3: "Divided 3 by 3/4 instead of by 1/4."})

Q("h", "count",
  "The cost price of 15 chairs equals the marked price of 12 chairs. The shop gives a 10% discount. What is its profit percent?",
  ["12.5%", "15%", "25%", "8%"], "(F(15, 12) * F(9, 10) - 1) * 100",
  ["Marked price = 15/12 = 1.25 times cost.", "Selling price = 1.25 x 0.9 of cost.", "1.125."],
  "Marked = 1.25C; selling = 1.25 x 0.9 = 1.125C.\nProfit = 12.5%.",
  "25 - 10 - 2.5 = 12.5.",
  {1: "Subtracted 10 from 25.",
   2: "Ignored the discount.",
   3: "Took the mark-up as 3/15 = 20% instead of 3/12 = 25%."})

Q("h", "markup-discount",
  "A seller marks his goods 40% above cost, gives a discount, and still gains 19%. What discount does he give?",
  ["15%", "21%", "17 11/17%", "13 4/7%"], "(1 - F(119, 140)) * 100",
  ["Take cost 100: marked 140, sold at 119.", "Discount = 21 on 140.", "21 / 140."],
  "Marked 140, selling price 119.\nDiscount = 21 / 140 x 100 = 15%.",
  "1.19 / 1.4 = 0.85.",
  {1: "Subtracted 19 from 40.",
   2: "Divided 21 by 119.",
   3: "Divided 19 by 140."})

Q("h", "find-cp",
  "A laptop bag sells for ₹2,016 including 12% GST. The seller makes a 20% profit on the price before GST. What did the bag cost the seller?",
  ["₹1,500", "₹1,680", "₹1,800", "₹1,478.40"], "F(2016, 1) / F(112, 100) / F(120, 100)",
  ["Price before GST = 2,016 / 1.12.", "That is ₹1,800.", "₹1,800 is 120% of the cost."],
  "Before GST = 1,800.\nCost = 1,800 / 1.2 = ₹1,500.",
  "2,016 / (1.12 x 1.2) = 2,016 / 1.344 = 1,500.",
  {1: "Ignored the GST.",
   2: "Stopped at the price before GST.",
   3: "Took 12% off instead of dividing by 1.12."})

Q("h", "weights",
  "When buying, a grocer gets 12.5% more goods than he pays for. When selling, he gives 20% less than he charges for. What is his gain percent?",
  ["40 5/8%", "32.5%", "35%", "25%"], "(F(9, 8) / F(8, 10) - 1) * 100",
  ["For the cost of 1 unit he gets 1.125 units.", "For the price of 1 unit he gives 0.8 units.", "Gain factor = 1.125 / 0.8."],
  "1.125 / 0.8 = 1.40625.\nGain = 40 5/8%.",
  "Gain factor = (1 + 1/8) / (1 - 1/5) = (9/8) x (5/4) = 45/32.",
  {1: "Added 12.5 and 20.",
   2: "Multiplied 1.125 by 1.2 instead of dividing by 0.8.",
   3: "Ignored the cheating while buying."})

Q("h", "two-items",
  "Kiran bought two radios for ₹2,880 in all. He sold the first at a 15% loss and the second at a 19% profit, and both fetched the same price. What did the first radio cost?",
  ["₹1,680", "₹1,200", "₹1,440", "₹1,428"], "F(2880 * 7, 12)",
  ["0.85a = 1.19b.", "a : b = 1.19 : 0.85 = 7 : 5.", "a = 7/12 of 2,880."],
  "a : b = 119 : 85 = 7 : 5.\nFirst radio = 2,880 x 7 / 12 = ₹1,680.",
  "Costs are in the inverse ratio of (1 - loss) and (1 + profit).",
  {1: "Gave the cost of the second radio.",
   2: "Split the total equally.",
   3: "Gave the common selling price."})

Q("h", "logic",
  "A stall sold 400 bottles of juice a day at ₹50 each; each bottle costs ₹40. When it cut the price by 10%, daily sales rose by 50%. What happened to its daily profit?",
  ["Fell by 25%", "Rose by 35%", "Rose by 40%", "Fell by 50%"], "-25",
  ["Old profit = 400 x 10 = ₹4,000.", "New price ₹45, profit ₹5 a bottle on 600 bottles.", "New profit = ₹3,000."],
  "Old profit = ₹4,000; new profit = 600 x 5 = ₹3,000.\nProfit fell by 25%.",
  "Profit per bottle halves (10 to 5) while volume rises 1.5 times: 0.5 x 1.5 = 0.75.",
  {1: "Looked at the change in sales money (0.9 x 1.5), not profit.",
   2: "Took 50 - 10.",
   3: "Saw the profit per bottle halve and forgot the extra bottles."},
  values=[F(-25), F(35), F(40), F(-50)])

Q("h", "free",
  "A trader sells 3 items for the price of 2 and still makes a 20% profit. By what percent is his marked price above cost?",
  ["80%", "50%", "70%", "53 1/3%"], "(F(12, 10) * F(3, 2) - 1) * 100",
  ["For 3 items he gets 2 x marked price.", "2M = 1.2 x 3C.", "M = 1.8C."],
  "2M = 3.6C, so M = 1.8C.\nMarked price is 80% above cost.",
  "1.2 x 3/2 = 1.8.",
  {1: "Ignored the profit and took 3/2.",
   2: "Added 50 and 20.",
   3: "Added 20 to the 33 1/3% discount."})

Q("h", "logic",
  "A shop sells a toy at a 12% profit. If both the cost and the selling price went up by ₹30, the profit would drop to 10%. What is the cost price?",
  ["₹150", "₹300", "₹1,500", "₹168"], "F(3, F(2, 100))",
  ["1.12C + 30 = 1.1(C + 30).", "1.12C + 30 = 1.1C + 33.", "0.02C = 3."],
  "1.12C + 30 = 1.1C + 33, so 0.02C = 3 and C = ₹150.",
  "The profit in rupees (0.12C) stays the same: 0.12C = 0.1(C + 30).",
  {1: "Treated ₹30 as 10% of the cost.",
   2: "Dropped the 33 and got 0.02C = 30.",
   3: "Gave the selling price."})

Q("h", "logic",
  "An article was sold for ₹144, and the profit percent was equal to the cost price in rupees. What was the cost price?",
  ["₹80", "₹100", "₹64", "₹72"], "next(c for c in range(1, 145) if c + F(c * c, 100) == 144)",
  ["Let the cost be C; profit = C% of C = C^2 / 100.", "C + C^2/100 = 144.", "C^2 + 100C - 14,400 = 0."],
  "C^2 + 100C - 14,400 = 0 gives (C - 80)(C + 180) = 0, so C = ₹80.\nCheck: 80% of 80 = 64; 80 + 64 = 144.",
  "Try the options: 80 + 64 = 144 works.",
  {1: "Read 144 as 1.44 times 100 and took a 44% profit.",
   2: "Gave the profit.",
   3: "Halved the selling price."})

Q("h", "mixture",
  "A merchant mixes groundnut oil at ₹120 per litre with sesame oil at ₹150 per litre in the ratio 3 : 2. He sells the mixture at ₹156 per litre. What is his profit percent?",
  ["18 2/11%", "15 5/9%", "13 1/23%", "15 5/13%"], "(156 - F(3 * 120 + 2 * 150, 5)) / F(3 * 120 + 2 * 150, 5) * 100",
  ["Cost of 5 litres = 3 x 120 + 2 x 150.", "Cost per litre = 660 / 5 = ₹132.", "Profit ₹24 on ₹132."],
  "Cost per litre = 132. Profit = 24.\nProfit % = 24 / 132 x 100 = 18 2/11%.",
  "24 / 132 = 2 / 11.",
  {1: "Mixed 1 : 1 and got a cost of ₹135.",
   2: "Used the ratio the wrong way round (2 : 3).",
   3: "Divided the profit by the selling price."})

Q("h", "chain",
  "Ravi bought a fridge for ₹15,000. He sold it to Sita at a 20% profit. Later Sita sold it back to Ravi at a 10% loss. What is Ravi's total gain from the two deals?",
  ["₹1,800", "₹3,000", "₹1,200", "₹4,800"], "15000 * F(12, 10) - 15000 * F(12, 10) * F(9, 10)",
  ["Ravi gets ₹18,000 from Sita.", "He pays 90% of 18,000 = ₹16,200 to buy it back.", "He has the fridge again, plus the difference."],
  "Ravi receives 18,000 and pays 16,200, and ends with the fridge again.\nGain = ₹1,800.",
  "Ravi's gain = Sita's loss = 10% of 18,000.",
  {1: "Counted only the first sale.",
   2: "Subtracted Sita's loss from Ravi's first profit.",
   3: "Added Sita's loss to Ravi's first profit."})


# ---------------------------------------------------------------- similar ids

def _ids():
    out, n = [], {"easy": 0, "medium": 0, "hard": 0}
    for q in QUESTIONS:
        n[q["level"]] += 1
        out.append(f"{q['level'][0]}{n[q['level']]}")
    return out


def _similar():
    ids = _ids()
    for k, q in enumerate(QUESTIONS):
        same = [j for j in range(len(QUESTIONS)) if j != k and _TAGS[j] == _TAGS[k]]
        same.sort(key=lambda j: (QUESTIONS[j]["level"] != q["level"], abs(j - k)))
        pick = same[:3]
        j = 1
        while len(pick) < 2:
            for c in (k - j, k + j):
                if 0 <= c < len(QUESTIONS) and c != k and c not in pick and len(pick) < 2:
                    pick.append(c)
            j += 1
        q["similar"] = [ids[j] for j in pick]


_similar()
