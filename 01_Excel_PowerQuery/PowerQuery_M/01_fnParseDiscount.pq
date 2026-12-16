// fnParseDiscount: 0.1 -> 0.1 ; "10%" -> 0.1 ; "6% promo" -> 0.06 ; null/blank -> 0
(v as any) as number =>
let
    t      = if v = null then "" else Text.Trim(Text.From(v, "en-US")),
    isPct  = Text.Contains(t, "%"),
    digits = Text.Select(t, {"0".."9", "."}),
    n      = if digits = "" then 0 else Number.From(digits, "en-US"),
    r      = if isPct or n > 1 then n / 100 else n
in
    Number.Round(r, 4)
