// Phase 5 · Wasla final presentation (10 minutes, English) built with pptxgenjs.
// Run: node build_deck.js <path to apply_theme.js>   (charts come from build_charts.py)
const path = require("path");
const fs = require("fs");
const pptxgen = require("pptxgenjs"); // npm install pptxgenjs

const ROOT = path.join(__dirname, "..", "05_Presentation");
const CH = (f) => path.join(ROOT, "charts", f);
const AS = (f) => path.join(ROOT, "assets", f);
const OUT = path.join(ROOT, "Wasla_Final_Presentation.pptx");
const SIZES = JSON.parse(fs.readFileSync(process.env.SIZES || path.join(ROOT, "assets", "chart_sizes.json"), "utf8"));
const { applyTheme } = require(process.argv[2]);

const THEME = {
  name: "Wasla",
  headFontFace: "Poppins",
  bodyFontFace: "Arial",
  colors: {
    dk1: "12263A", lt1: "FFFFFF", dk2: "0B6B73", lt2: "FBF6EC",
    accent1: "0B6B73", accent2: "F2B134", accent3: "12263A", accent4: "9DBFC2",
    accent5: "E4EEEE", accent6: "5A6B7B", hlink: "0B6B73", folHlink: "5A6B7B",
  },
};
const HEX = { ink: "12263A", primary: "0B6B73", accent: "F2B134", tint: "E4EEEE", bg: "FBF6EC", muted: "5A6B7B" };

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5
pres.title = "Wasla: sales up 30.7%, profit flat";
pres.author = "Wasla analytics team";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;

// ------------------------------------------------------------------ layouts
pres.defineSlideMaster({
  title: "WASLA_DARK",
  background: { color: C.accent1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.3, w: 11.7, h: 1.6, fontFace: "Poppins", fontSize: 44, bold: true, color: C.background1, valign: "bottom", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 4.1, w: 11.7, h: 1.4, fontFace: "Arial", fontSize: 20, color: C.background1, valign: "top", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "WASLA_CONTENT",
  background: { color: C.background2 },
  margin: [0.5, 0.6, 0.7, 0.6],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.95, fontFace: "Poppins", fontSize: 28, bold: true, color: C.accent1, valign: "middle", margin: 0 }, text: "" } },
    { image: { path: AS("wasla_logo.png"), x: 0.6, y: 6.95, w: 0.93, h: 0.3 } },
    { text: { text: "Jan–Nov 2026 vs Jan–Nov 2025 · amounts in EGP", options: { x: 1.75, y: 6.93, w: 7, h: 0.34, fontFace: "Arial", fontSize: 10, color: C.accent6, margin: 0, valign: "middle" } } },
  ],
  slideNumber: { x: 12.2, y: 6.93, w: 0.5, h: 0.34, fontFace: "Arial", fontSize: 10, color: HEX.muted, align: "right" },
});

// ------------------------------------------------------------------ helpers
let sec = "";
function section(t) { pres.addSection({ title: t }); sec = t; }
function content(title, notes) {
  const s = pres.addSlide({ masterName: "WASLA_CONTENT", sectionTitle: sec });
  s.addText(title, { placeholder: "title" });
  if (notes) s.addNotes(notes);
  return s;
}
// image fitted inside a box, keeping its aspect ratio (top-left aligned, centred horizontally)
function chart(s, file, x, y, w, h, alt) {
  const [pw, ph] = SIZES[file];
  let iw = w, ih = (w * ph) / pw;
  if (ih > h) { ih = h; iw = (h * pw) / ph; }
  s.addImage({ path: CH(file), x: x + (w - iw) / 2, y, w: iw, h: ih, altText: alt, objectName: file });
}
function label(s, text, x, y, w, opts = {}) {
  s.addText(text, { x, y, w, h: opts.h || 0.4, fontFace: "Arial", fontSize: opts.size || 14, bold: opts.bold !== false, color: opts.color || C.text1, margin: 0, valign: "top", isTextBox: true, objectName: opts.name || "label" });
}
function card(s, x, y, w, h, fill) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.12, fill: { color: fill || C.background1 }, line: { color: fill || C.background1, width: 0 }, objectName: "card" });
}
function stat(s, x, y, w, big, small, color) {
  s.addText(big, { x, y, w, h: 0.85, fontFace: "Poppins", fontSize: 40, bold: true, color: color || C.accent1, margin: 0, valign: "bottom", isTextBox: true, objectName: "stat" });
  s.addText(small, { x, y: y + 0.9, w, h: 0.75, fontFace: "Arial", fontSize: 13, color: C.text1, margin: 0, valign: "top", isTextBox: true, objectName: "stat label" });
}
function verdict(s, text, x, y) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: 2.3, h: 0.46, rectRadius: 0.23, fill: { color: C.accent2 }, line: { color: C.accent2, width: 0 }, objectName: "verdict pill" });
  s.addText(text, { x, y, w: 2.3, h: 0.46, fontFace: "Arial", fontSize: 13, bold: true, color: C.text1, align: "center", valign: "middle", margin: 0, isTextBox: true, objectName: "verdict text" });
}
function bullets(s, items, x, y, w, h, size) {
  s.addText(items.map((t, i) => {
    const runs = Array.isArray(t) ? t : [{ text: t }];
    return runs.map((r, j) => ({ text: r.text, options: { bold: !!r.bold, color: r.color || C.text1, bullet: j === 0 ? { indent: 16 } : undefined, breakLine: j === runs.length - 1 && i < items.length - 1, paraSpaceAfter: 8 } }));
  }).flat(), { x, y, w, h, fontFace: "Arial", fontSize: size || 15, valign: "top", margin: 0, isTextBox: true, objectName: "bullets" });
}

// ------------------------------------------------------------------ 1 title
section("Opening");
let s = pres.addSlide({ masterName: "WASLA_DARK", sectionTitle: sec });
s.addImage({ path: AS("wasla_logo_light.png"), x: 0.8, y: 0.8, w: 2.16, h: 0.7, altText: "Wasla logo" });
s.addText("Sales up 30.7%, profit flat: where did the money go?", { placeholder: "title" });
s.addText("What happened in 2026, which claims are true, the new store, and five actions for Q1 2027", { placeholder: "body" });
s.addText("Wasla analytics team · Jan–Nov 2026 vs Jan–Nov 2025 · EGP", { x: 0.8, y: 6.6, w: 11, h: 0.4, fontFace: "Arial", fontSize: 13, color: C.accent2, margin: 0, isTextBox: true });
s.addNotes("Opening (20 s). We were asked one question: sales grew by almost a third this year, so why did profit not grow at all? We will show where the money went, check the three managers' explanations against the data, answer the new store question, and finish with five actions for the first quarter of 2027. All numbers compare January to November 2026 with January to November 2025, in Egyptian pounds.");

// ------------------------------------------------------------------ 2 the answer
s = content("The answer: we sold more, but kept less of every pound",
  "Executive summary (60 s). Net revenue grew 30.7%, from 61.9 million to 81.0 million pounds. Profit stayed at 7.7 million, plus 0.1%. So the profit margin fell from 12.4% to 9.5%. Almost three points of margin are gone. The biggest cause is discounts, mainly installment offers and coupons; second is supplier cost rising faster than our shelf prices; returns and shipping add the rest. Each manager is partly right. We recommend no new store in Q2 2027 and five actions worth about 3 million pounds a year if they all work.");
const stats = [["+30.7%", "Net revenue\n61.9M → 81.0M"], ["+0.1%", "Profit\n7.67M → 7.68M"], ["12.4% → 9.5%", "Profit margin\n−2.9 points"]];
stats.forEach(([b, t], i) => { card(s, 0.6 + i * 4.1, 1.55, 3.8, 2.0); stat(s, 0.85 + i * 4.1, 1.65, 3.4, b, t, i === 2 ? C.text1 : C.accent1); });
bullets(s, [
  [{ text: "Where it went: ", bold: true }, { text: "bigger discounts (−1.35 pts), cost rising faster than price (−0.93), return handling (−0.40), shipping (−0.21)" }],
  [{ text: "The managers: ", bold: true }, { text: "Buying, Marketing and Operations are each partly true; none explains the drop alone" }],
  [{ text: "New store in Q2 2027: ", bold: true }, { text: "No. Only one of six scenarios covers the EGP 900K fixed cost" }],
  [{ text: "Q1 2027: ", bold: true }, { text: "five actions on discounts, prices and returns, worth up to ~EGP 3M a year" }],
], 0.6, 3.9, 12.1, 2.8, 16);

// ------------------------------------------------------------------ 3 bridge
section("Where the profit went");
s = content("Discounts took the biggest bite out of the margin",
  "Margin bridge (60 s). Start at 12.4%. Bigger discounts cost 1.35 points: the average discount went from 2.8% to 4.2% of the shelf price. Supplier cost rising faster than our shelf prices cost 0.93 points. Return handling cost 0.40 points: handling more than doubled, from 359 thousand to 797 thousand. Shipping cost 0.21 points. The product mix barely moved the margin, so this is not about selling more cheap categories: every segment earns less.");
chart(s, "01_margin_bridge.png", 0.6, 1.45, 8.3, 5.3, "Waterfall: profit margin 12.4% in 2025 to 9.5% in 2026; discounts −1.35, cost −0.93, handling −0.40, shipping −0.21 points");
card(s, 9.2, 1.55, 3.5, 5.1, C.accent5);
label(s, "What the bridge says", 9.45, 1.75, 3.0, { size: 15, color: C.accent1 });
bullets(s, [
  "Average discount: 2.8% → 4.2% of shelf price",
  "Product cost: 84.1% → 85.0% of shelf price",
  "Return handling: EGP 359K → 797K",
  "Product mix effect ≈ 0: every channel and category lost margin",
], 9.45, 2.25, 3.0, 4.2, 14);

// ------------------------------------------------------------------ 4 channel & category
s = content("Online lost the most margin, and online is now half of sales",
  "Channels and categories (45 s). Online margin fell from 10.5% to 7.6%; stores from 13.7% to 11.4%. At the same time online grew from 41% to 51% of revenue, so the weaker channel now carries more of the business. By category, smartphones and laptops, which are 63% of revenue, earn only 6 to 7% gross margin, down from 9 to 10%. Accessories and smart home still earn high margins but are small.");
label(s, "Profit margin by channel", 0.6, 1.45, 6, { size: 15, color: C.accent1 });
chart(s, "02_channel_margin.png", 0.6, 1.9, 5.9, 4.25, "Profit margin by channel: Store 13.7% to 11.4%, Website 10.5% to 7.5%, App 10.6% to 7.7%");
label(s, "Gross margin by category (before shipping and handling)", 6.8, 1.45, 6, { size: 15, color: C.accent1 });
chart(s, "03_category_gross_margin.png", 6.8, 1.9, 5.9, 4.25, "Gross margin by category 2025 vs 2026");
label(s, "Online margin 10.5% → 7.6% while its revenue share rose 41% → 51%", 0.6, 6.3, 12, { size: 14, bold: false, color: C.accent6 });

// ------------------------------------------------------------------ 5 buying
section("The managers' claims");
s = content("Buying: cost did rise faster than price, but only by 1.4 points",
  "Buying claim (60 s). Buying said: the dollar rose, suppliers raised prices, we kept our selling prices low. The data agrees that costs rose: on a fixed basket of products, supplier cost is up 5.7% since January 2025, all of it in 2026. But shelf prices were not kept low: they rose 4.2%. The gap is 1.4 points, which is worth about 0.9 margin points. That is real money, but it is the second cause, not the first. Verdict: partly true.");
chart(s, "04_price_vs_cost.png", 0.6, 1.5, 8.6, 3.4, "Fixed-basket index: supplier cost +5.7%, shelf price +4.2% by Nov 2026, both flat in 2025");
verdict(s, "PARTLY TRUE", 9.6, 1.6);
label(s, "“The dollar rose and suppliers raised prices. We kept our selling prices low.”", 9.6, 2.25, 3.1, { h: 1.1, size: 13, bold: false, color: C.accent6 });
card(s, 0.6, 5.1, 12.1, 1.6, C.accent5);
bullets(s, [
  [{ text: "True: ", bold: true }, { text: "supplier cost rose 5.7% on a fixed basket, all of it in 2026 (flat through 2025)" }],
  [{ text: "Not true: ", bold: true }, { text: "prices were not kept low; they rose 4.2%. The 1.4-point gap cost ~0.9 margin points (~EGP 0.8M a year)" }],
], 0.85, 5.3, 11.6, 1.3, 15);

// ------------------------------------------------------------------ 6 marketing: margin
s = content("Marketing: installments and coupons earn a third of a normal order",
  "Marketing claim, part one (60 s). Marketing said coupons and installment offers brought many new customers and the discounts are worth it. First, the cost. Installment orders grew from 25% to 41% of revenue, carry a 7.7% average discount and earn a 4.5% margin, against 12 to 13% for card, cash and wallet. Online coupon orders went from 24% to 31% of online orders and earn 2.6%, against 10.1% without a coupon. EID15 actually lost money in 2026.");
label(s, "Profit margin by payment method (all orders)", 0.6, 1.45, 6, { size: 15, color: C.accent1 });
chart(s, "05_payment_margin.png", 0.6, 1.9, 5.9, 4.25, "Profit margin by payment: installments 6.8% to 4.5%, revenue share 25% to 41%");
label(s, "Profit margin of online orders by coupon", 6.8, 1.45, 6, { size: 15, color: C.accent1 });
chart(s, "06_coupon_margin.png", 6.8, 1.9, 5.9, 4.25, "Online margin by coupon: none 10.1%, WELCOME10 2.9%, EID15 −0.4% in 2026");
label(s, "Discounts given in 2026: EGP 2.7M on installment orders · EGP 1.4M through online coupons", 0.6, 6.3, 12, { size: 14, bold: false, color: C.accent6 });

// ------------------------------------------------------------------ 7 marketing: do they come back
s = content("They do come back a little more, but not enough to pay for the discount",
  "Marketing claim, part two (60 s). Do these customers come back? We compared customers by their FIRST order, so that frequent buyers do not bias the result. Customers whose first order was on installments come back 29.9% of the time versus 26.1%, and spend 2.4 times more, because they buy expensive phones and laptops. Coupon customers come back 28.2% versus 26.3%. So the claim about new customers is true: installment-offer sign-ups tripled. But four extra points of repeat rate do not pay for a margin of 4.5%. Verdict: partly true.");
verdict(s, "PARTLY TRUE", 10.4, 1.5);
const st2 = [["29.9% vs 26.1%", "come back if the first order was on installments"], ["2.4×", "revenue per customer for installment starters"], ["28.2% vs 26.3%", "come back if the first order used a coupon"]];
st2.forEach(([b, t], i) => { card(s, 0.6, 1.5 + i * 1.75, 4.6, 1.55); s.addText(b, { x: 0.85, y: 1.6 + i * 1.75, w: 4.2, h: 0.7, fontFace: "Poppins", fontSize: 30, bold: true, color: C.accent1, margin: 0, valign: "bottom", isTextBox: true }); s.addText(t, { x: 0.85, y: 2.35 + i * 1.75, w: 4.2, h: 0.6, fontFace: "Arial", fontSize: 13, color: C.text1, margin: 0, valign: "top", isTextBox: true }); });
label(s, "New sign-ups by source", 5.6, 2.1, 6, { size: 15, color: C.accent1 });
chart(s, "12_signups.png", 5.6, 2.55, 7.1, 3.7, "Sign-ups by source: Installment Offer 551 to 1,676, Coupon 550 to 997");
label(s, "Repeat rate overall: 26.2% · median days since last order: 292 · Champions: 649 customers", 5.6, 6.3, 7.1, { size: 13, bold: false, color: C.accent6 });

// ------------------------------------------------------------------ 8 operations
s = content("Operations: delivery outside Cairo costs double; TV returns cost the most each",
  "Operations claim (60 s). Operations said delivery and returns are expensive, especially outside Cairo and for TVs. Delivery: true. An online order to Mansoura or Assiut costs 106 pounds to ship, against 56 in Cairo, Giza and Alexandria. A TV order costs 156 pounds against 65 for other categories. Returns: partly true. Each TV return costs about 2,600 pounds to handle, but the biggest total is smartphones, 325 thousand, mostly defective units, and the highest return RATE is accessories, 12%, mostly wrong model. Overall return rate went from 6.3% to 8.1%. Verdict: partly true; delivery true, returns go beyond TVs.");
verdict(s, "PARTLY TRUE", 10.4, 1.5);
label(s, "Shipping per online order by city (EGP)", 0.6, 1.45, 6, { size: 15, color: C.accent1 });
chart(s, "07_shipping_city.png", 0.6, 1.9, 5.9, 4.1, "Shipping per online order: Cairo 57, Giza 56, Alexandria 57, Mansoura 107, Assiut 106 in 2026");
label(s, "Return handling cost by category (EGP K)", 6.8, 2.1, 5.9, { size: 15, color: C.accent1 });
chart(s, "10_handling_cost.png", 6.8, 2.55, 5.9, 3.5, "Return handling cost by category: smartphones 325K, TVs 181K, laptops 148K in 2026");
label(s, "TV: EGP 156 shipping per order, ~2,600 per return · Return rate 6.3% → 8.1% · Accessories 12% (wrong model)", 0.6, 6.3, 12.1, { size: 13, bold: false, color: C.accent6 });

// ------------------------------------------------------------------ 9 verdicts table
s = content("Each manager is partly right; none explains the drop alone",
  "Verdicts (40 s). To sum up the three claims. Buying is right that costs rose, wrong that prices stayed low. Marketing is right that the offers bring customers, wrong that they pay back. Operations is right on delivery outside Cairo and TV handling, but misses smartphones and accessories. The largest single cause is the one no manager named on its own: the discount level, driven by installments.");
const hdr = (t) => ({ text: t, options: { bold: true, color: HEX.primary, fill: { color: HEX.tint }, fontSize: 14 } });
const cell = (t, o = {}) => ({ text: t, options: Object.assign({ fontSize: 13, color: HEX.ink }, o) });
s.addTable([
  [hdr("Manager"), hdr("Claim"), hdr("Verdict"), hdr("Evidence (2026 vs 2025)")],
  [cell("Buying", { bold: true }), cell("The dollar rose, suppliers raised prices, we kept selling prices low"), cell("Partly true", { bold: true }), cell("Cost +5.7%, but price +4.2% too; gap = −0.93 margin pts")],
  [cell("Marketing", { bold: true }), cell("Coupons and installment offers brought many new customers; the discounts are worth it"), cell("Partly true", { bold: true }), cell("Installment sign-ups ×3, repeat 29.9% vs 26.1%; but margin 4.5% (installments) and 2.6% (coupons) vs 10–13%")],
  [cell("Operations", { bold: true }), cell("Delivery and returns are expensive, especially outside Cairo and for TVs"), cell("Partly true", { bold: true }), cell("Shipping EGP 106 vs 56 per order outside Cairo; TVs costly per return, but smartphones cost most in total")],
], { x: 0.6, y: 1.55, w: 12.1, colW: [1.7, 3.9, 1.6, 4.9], fontFace: "Arial", border: { type: "solid", pt: 0.75, color: "D6CFC0" }, fill: { color: "FFFFFF" }, valign: "middle", rowH: [0.5, 1.1, 1.1, 1.1], margin: 0.1 });
label(s, "Biggest single cause: the discount level (−1.35 pts), driven by installment offers", 0.6, 5.6, 12.1, { size: 16, color: C.accent1 });

// ------------------------------------------------------------------ 10 stores
section("The new store");
s = content("No store today earns its EGP 900K fixed cost, except Mansoura at break-even",
  "Stores (45 s). Here is profit per store before fixed costs, scaled to a full year. The finance team's figure for a store's fixed cost is 900 thousand pounds a year. Only Mansoura Downtown reaches it, and only just. Every other store earns 460 to 770 thousand, and most earn less than in 2025. Store margin fell from 13.7% to 11.4%. This is the base for the new store decision.");
chart(s, "13_stores_vs_fixed_cost.png", 0.6, 1.5, 8.2, 5.2, "Store profit before fixed costs, annualised: Mansoura Downtown 900K, others 460K to 766K, against EGP 900K fixed cost");
card(s, 9.1, 1.55, 3.6, 5.1, C.accent5);
stat(s, 9.35, 1.7, 3.2, "1 of 8", "stores reaches the EGP 900K fixed cost (Mansoura Downtown, at break-even)");
stat(s, 9.35, 3.55, 3.2, "11.4%", "store margin before fixed costs in 2026, down from 13.7%", C.text1);

// ------------------------------------------------------------------ 11 new store decision
s = content("New store in Q2 2027: No. Revisit when the margin is back",
  "New store decision (75 s). At an 11.4% store margin, a store must sell 7.9 million pounds a year to cover 900 thousand of fixed cost. That is 1.34 times everything Assiut buys online today. And most of a store's sales would only move from online or from the other Cairo stores, so they are not new profit. We tested three scenarios each for Assiut and a fourth Cairo store; all assumptions are in the Excel New_Store sheet and can be changed. Five of six lose money; only Assiut-optimistic, where the store doubles Assiut sales at the best margin, makes 71 thousand. Our answer is no for Q2 2027. Revisit for 2028 if the store margin is back above 13% and Assiut online passes 8 million a year.");
chart(s, "14_new_store_scenarios.png", 0.6, 1.5, 7.4, 4.6, "New profit minus fixed cost: only Assiut optimistic is positive (+71K); others −248K to −788K");
card(s, 8.3, 1.55, 4.4, 5.1, C.accent5);
verdict(s, "ANSWER: NO", 8.55, 1.75);
bullets(s, [
  [{ text: "Break-even: ", bold: true }, { text: "EGP 7.9M sales a year = 1.34× all Assiut online sales today" }],
  [{ text: "Only new profit counts: ", bold: true }, { text: "sales moved from online or other stores are not new" }],
  [{ text: "5 of 6 scenarios lose money; ", bold: true }, { text: "only Assiut-optimistic (+71K) pays" }],
  [{ text: "Revisit for 2028 ", bold: true }, { text: "if store margin > 13% and Assiut online > EGP 8M" }],
], 8.55, 2.45, 3.95, 4.1, 14);
label(s, "Assumptions in the workbook, sheet New_Store (yellow cells can be changed)", 0.6, 6.3, 7.4, { size: 13, bold: false, color: C.accent6 });

// ------------------------------------------------------------------ 12 actions
section("What to do");
s = content("Five actions for Q1 2027",
  "Actions (90 s). Five actions, each with an owner and an expected result. One: cap the installment discount at 5%, worth about one million a year if volume holds. Two: stop EID15 and make WELCOME10 a 5% first-order coupon with a minimum basket, up to 0.7 million. Three: Buying reviews shelf prices monthly against supplier cost for phones and laptops, about 0.8 million. Four: a delivery fee for Mansoura, Assiut and TVs, about 0.15 million. Five: claim defective phones back from suppliers, better TV packaging, and a compatibility check for accessories, about 0.3 million. The estimates overlap, so they do not simply add up; together they could bring back up to about 3 million a year, or roughly 3.5 margin points.");
const head = ["#", "What", "Who", "Expected result (a year)"].map(hdr);
const rows = [
  ["1", "Cap the installment discount at 5% (today 7.7%); keep 0% interest only on 6 months", "Finance + Marketing", "≈ EGP 1.0M, if volume holds"],
  ["2", "Stop EID15; WELCOME10 becomes 5%, first order only, minimum basket", "Marketing", "up to EGP 0.7M"],
  ["3", "Monthly shelf-price review against supplier cost for phones and laptops", "Buying", "≈ EGP 0.8M (close the 1.4-pt gap)"],
  ["4", "Delivery fee for Mansoura and Assiut orders, and for TV delivery", "Operations", "≈ EGP 0.15M"],
  ["5", "Claim defective phones from suppliers, better TV packaging, compatibility check on accessories", "Operations + Buying", "≈ EGP 0.3M, return rate back to ~7%"],
].map((r) => r.map((t, j) => cell(t, j === 0 ? { bold: true, color: HEX.primary, align: "center" } : j === 3 ? { bold: true } : {})));
s.addTable([head, ...rows], { x: 0.6, y: 1.5, w: 12.1, colW: [0.5, 6.4, 2.1, 3.1], fontFace: "Arial", border: { type: "solid", pt: 0.75, color: "D6CFC0" }, fill: { color: "FFFFFF" }, valign: "middle", rowH: [0.45, 0.78, 0.7, 0.7, 0.7, 0.78], margin: 0.1 });
label(s, "Estimates overlap and do not simply add up: together up to ~EGP 3M a year. Track monthly in the Power BI dashboard", 0.6, 6.3, 12.1, { size: 13, bold: false, color: C.accent6 });

// ------------------------------------------------------------------ 13 confidence + close
s = content("How sure we are, and what we could not check",
  "Confidence (40 s). Every tool gives the same numbers: the cleaned data matches the official gate exactly, and Excel, SQL, Python and Power BI use one definition of revenue, cost and profit. What we could not check: we have no data on marketing spend, rent or salaries beyond the 900 thousand store figure, and no data on customers who left for competitors. The action estimates assume volumes hold; that is the main risk. Thank you, we are happy to take questions.");
card(s, 0.6, 1.55, 5.9, 4.9);
label(s, "What we are sure of", 0.85, 1.75, 5.4, { size: 16, color: C.accent1 });
bullets(s, [
  "Clean data matches the official gate exactly: 27,917 orders, 43,980 lines, 3,161 returns",
  "Excel, SQL, Python and Power BI give the same revenue and profit",
  "Every cleaning step and assumption is logged in the workbook",
], 0.85, 2.3, 5.4, 4.0, 15);
card(s, 6.8, 1.55, 5.9, 4.9, C.accent5);
label(s, "What we could not check", 7.05, 1.75, 5.4, { size: 16, color: C.accent1 });
bullets(s, [
  "Marketing spend, rent and salaries: only the EGP 900K store figure",
  "How customers react to smaller discounts: action estimates assume volume holds",
  "December 2026: not in the data, so both years are compared Jan–Nov",
], 7.05, 2.3, 5.4, 4.0, 15);

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("written", OUT);
})();
