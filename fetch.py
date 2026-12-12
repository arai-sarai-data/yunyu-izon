"""1カ国が止まると困るもの：CEPII の BACI（国連の貿易統計を各国の報告の食い違いを調整して整えた、品目6桁×国×国の貿易データ）から、
日本と世界の各国について、品目ごとに最大の輸入相手国が占める割合（1カ国集中度）を計算する。"""
import io
import json
import re
from collections import defaultdict

import pandas as pd

from lib import oc

PAGE = "https://www.cepii.fr/CEPII/en/bdd_modele/bdd_modele_item.asp?id=37"
JPN = 392
CN = 156
CH = {1: "生きた動物", 2: "肉", 3: "魚介類", 4: "乳製品・卵・はちみつ", 5: "その他の動物性生産品", 6: "植物・花", 7: "野菜", 8: "果物・ナッツ",
      9: "コーヒー・茶・香辛料", 10: "穀物", 11: "穀粉・でん粉", 12: "油糧種子", 13: "植物性エキス", 14: "その他の植物性生産品", 15: "油脂",
      16: "肉・魚の調製品", 17: "糖類", 18: "ココア", 19: "穀物の調製品", 20: "野菜・果物の調製品", 21: "各種の調製食料品", 22: "飲料・酒",
      23: "飼料", 24: "たばこ", 25: "塩・石・セメント", 26: "鉱石", 27: "燃料（石油・ガス・石炭）", 28: "無機化学品・レアアース", 29: "有機化学品",
      30: "医薬品", 31: "肥料", 32: "染料・塗料", 33: "化粧品・香料", 34: "せっけん・洗剤", 35: "たんぱく系物質・接着剤", 36: "火薬類",
      37: "写真用材料", 38: "各種の化学工業生産品", 39: "プラスチック", 40: "ゴム", 41: "皮革", 42: "革製品・かばん", 43: "毛皮",
      44: "木材", 45: "コルク", 46: "わら製品", 47: "パルプ", 48: "紙", 49: "印刷物", 50: "絹", 51: "羊毛", 52: "綿", 53: "その他の植物性繊維",
      54: "人造繊維（長繊維）", 55: "人造繊維（短繊維）", 56: "不織布・ひも", 57: "じゅうたん", 58: "特殊織物", 59: "工業用繊維製品",
      60: "メリヤス編物", 61: "衣類（編物）", 62: "衣類（織物）", 63: "その他の繊維製品", 64: "履物", 65: "帽子", 66: "傘", 67: "羽毛製品・造花",
      68: "石・セメント製品", 69: "陶磁製品", 70: "ガラス", 71: "貴金属・宝石", 72: "鉄鋼", 73: "鉄鋼製品", 74: "銅", 75: "ニッケル",
      76: "アルミニウム", 78: "鉛", 79: "亜鉛", 80: "すず", 81: "その他の卑金属（タングステン・コバルトなど）", 82: "工具・刃物", 83: "各種の卑金属製品",
      84: "機械・コンピュータ", 85: "電気機器・電子部品", 86: "鉄道車両", 87: "自動車・部品", 88: "航空機", 89: "船舶", 90: "光学・医療機器",
      91: "時計", 92: "楽器", 93: "武器", 94: "家具・照明", 95: "玩具・運動用具", 96: "雑品", 97: "美術品"}
JA = {"CHN": "中国", "USA": "米国", "KOR": "韓国", "TWN": "台湾", "DEU": "ドイツ", "FRA": "フランス", "ITA": "イタリア", "GBR": "英国",
      "AUS": "オーストラリア", "CAN": "カナダ", "THA": "タイ", "VNM": "ベトナム", "IDN": "インドネシア", "MYS": "マレーシア", "PHL": "フィリピン",
      "IND": "インド", "SGP": "シンガポール", "BRA": "ブラジル", "MEX": "メキシコ", "CHL": "チリ", "PER": "ペルー", "RUS": "ロシア",
      "SAU": "サウジアラビア", "ARE": "アラブ首長国連邦", "QAT": "カタール", "KWT": "クウェート", "NZL": "ニュージーランド", "CHE": "スイス",
      "NLD": "オランダ", "BEL": "ベルギー", "ESP": "スペイン", "IRL": "アイルランド", "DNK": "デンマーク", "SWE": "スウェーデン", "NOR": "ノルウェー",
      "FIN": "フィンランド", "AUT": "オーストリア", "POL": "ポーランド", "CZE": "チェコ", "HUN": "ハンガリー", "TUR": "トルコ", "ISR": "イスラエル",
      "ZAF": "南アフリカ", "ARG": "アルゼンチン", "COL": "コロンビア", "ECU": "エクアドル", "BGD": "バングラデシュ", "PAK": "パキスタン",
      "MMR": "ミャンマー", "KHM": "カンボジア", "LAO": "ラオス", "MNG": "モンゴル", "KAZ": "カザフスタン", "UKR": "ウクライナ", "NGA": "ナイジェリア",
      "COD": "コンゴ民主共和国", "ZMB": "ザンビア", "GIN": "ギニア", "MAR": "モロッコ", "EGY": "エジプト", "IRN": "イラン", "IRQ": "イラク",
      "OMN": "オマーン", "BRN": "ブルネイ", "PNG": "パプアニューギニア", "NCL": "ニューカレドニア", "HKG": "香港", "LKA": "スリランカ", "JPN": "日本"}


def load():
    zips = [u for u in oc.links(PAGE, r"BACI_HS\d+_V\d+\.zip") if "HS22" in u or "HS17" in u]
    zips.sort(key=lambda u: ("HS22" in u, re.search(r"V(\d+)", u).group(1)), reverse=True)
    oc.check(zips, "BACIのダウンロード先が見つかりません")
    u = zips[0]
    files = oc.unzip(oc.get(u, cache=u.rsplit("/", 1)[-1], timeout=1800))
    data = sorted([k for k in files if re.search(r"_Y\d{4}_", k)])
    oc.check(data, "BACIの年別ファイルがありません")
    last = data[-1]
    year = re.search(r"_Y(\d{4})_", last).group(1)
    df = pd.read_csv(io.BytesIO(files[last]), usecols=["i", "j", "k", "v"], dtype={"i": "int32", "j": "int32", "k": "string", "v": "float64"})
    prod = pd.read_csv(io.BytesIO(files[next(k for k in files if "product_codes" in k)]), dtype=str, encoding="latin-1")
    ctry = pd.read_csv(io.BytesIO(files[next(k for k in files if "country_codes" in k)]), dtype=str, encoding="latin-1")
    pname = dict(zip(prod[oc.col(prod, "code")].str.zfill(6), prod[oc.col(prod, "description")]))
    iso = dict(zip(ctry[oc.col(ctry, "country_code")].astype(int), ctry[oc.col(ctry, "iso", required=False) and next(c for c in ctry.columns if "iso" in c.lower() and "3" in c)]))
    cen = dict(zip(ctry[oc.col(ctry, "country_code")].astype(int), ctry[oc.col(ctry, "country_name")]))
    del files
    return df, pname, iso, cen, year, u


def run():
    df, pname, iso, cen, year, url = load()
    oc.check(len(df) > 3_000_000, "貿易データが少なすぎます(%d)" % len(df))
    df["k"] = df["k"].str.zfill(6)
    name = lambda c: JA.get(iso.get(c, ""), cen.get(c, str(c)))
    name_en = lambda c: cen.get(c, str(c))
    # 輸入国 j × 品目 k ごとの合計と最大の相手国
    tot = df.groupby(["j", "k"])["v"].sum().rename("tot")
    top = df.sort_values("v", ascending=False).drop_duplicates(["j", "k"]).set_index(["j", "k"])[["i", "v"]]
    m = top.join(tot)
    m["share"] = m["v"] / m["tot"]
    m = m.reset_index()
    jp = m[(m["j"] == JPN) & (m["tot"] >= 1000)].copy()          # 100万ドル以上（BACIの単位は千ドル）
    oc.check(len(jp) > 2000, "日本の輸入品目が少なすぎます(%d)" % len(jp))

    def row(r):
        ch = int(r["k"][:2])
        return {"hs": r["k"], "item": pname.get(r["k"], ""), "ch": CH.get(ch, str(ch)), "from": name(int(r["i"])), "from_en": name_en(int(r["i"])), "share": float(r["share"]),
                "value": float(r["tot"]) / 1000}
    jprows = [row(r) for _, r in jp.sort_values(["share", "tot"], ascending=False).iterrows()]
    conc = [r for r in jprows if r["share"] >= 0.5]
    byc = defaultdict(lambda: {"n": 0, "value": 0.0})
    for r in conc:
        b = byc[r["from"]]; b["n"] += 1; b["value"] += r["value"] * r["share"]
    cty = sorted([{"country": k, "n": v["n"], "value": v["value"]} for k, v in byc.items()], key=lambda x: -x["n"])
    chs = defaultdict(lambda: {"n": 0, "conc": 0, "cn": 0})
    for r in jprows:
        c = chs[r["ch"]]; c["n"] += 1
        if r["share"] >= 0.5:
            c["conc"] += 1
            c["cn"] += r["from"] == "中国"
    chrows = sorted([{"ch": k, "rate": v["conc"] / v["n"], "conc": v["conc"], "n": v["n"], "cn": v["cn"]} for k, v in chs.items() if v["n"] >= 10], key=lambda x: -x["rate"])
    # 世界：品目ごとの最大の輸出国の割合
    ex = df.groupby(["k", "i"])["v"].sum().reset_index()
    extot = ex.groupby("k")["v"].sum()
    extop = ex.sort_values("v", ascending=False).drop_duplicates("k").set_index("k")
    world = []
    for k, r in extop.iterrows():
        t = extot[k]
        if t < 100_000:          # 1億ドル以上
            continue
        world.append({"hs": k, "item": pname.get(k, ""), "ch": CH.get(int(k[:2]), k[:2]), "from": name(int(r["i"])), "from_en": name_en(int(r["i"])), "share": float(r["v"] / t), "value": float(t) / 1000})
    world.sort(key=lambda x: (-x["share"], -x["value"]))
    # 各国の中国依存：輸入額のうち、中国が5割以上を占める品目の割合
    big = m[m["tot"] >= 1000]
    dep = []
    for j, g in big.groupby("j"):
        tv = g["tot"].sum()
        if tv < 5_000_000:
            continue
        cnv = g[(g["i"] == CN) & (g["share"] >= 0.5)]["tot"].sum()
        dep.append({"country": name(int(j)), "country_en": name_en(int(j)), "iso": iso.get(int(j), ""), "rate": float(cnv / tv), "items": int(((g["i"] == CN) & (g["share"] >= 0.5)).sum()), "value": float(tv) / 1e6})
    dep.sort(key=lambda x: -x["rate"])
    # 国の切り替え：輸入額50億ドル以上の国ごとに、1カ国集中度の高い品目を書き出す
    cdir = oc.OUT / "country"
    cdir.mkdir(exist_ok=True)
    for f in cdir.glob("*.json"):
        f.unlink()
    pcl = []
    for j, g in big.groupby("j"):
        if g["tot"].sum() < 5_000_000 or not iso.get(int(j)):
            continue
        g = g.sort_values(["share", "tot"], ascending=False).head(400)
        rows_j = [row(r) for _, r in g.iterrows()]
        code = iso[int(j)]
        (cdir / ("%s.json" % code)).write_text(json.dumps({"rows": rows_j, "title": "%sの輸入で、1つの国に頼っている品目" % name(int(j)),
            "title_en": "Imports of %s that depend on one country" % name_en(int(j))}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        pcl.append({"v": code, "n": name(int(j)), "n_en": name_en(int(j))})
    pcl.sort(key=lambda o: o["n_en"])
    cols = [{"key": "item", "label": "品目（英語）", "label_en": "Product"}, {"key": "ch", "label": "分類", "label_en": "Chapter"},
            {"key": "from", "key_en": "from_en", "label": "最大の相手国", "label_en": "Top supplier"}, {"key": "share", "label": "1カ国集中度", "label_en": "Top-1 share", "type": "num", "fmt": "pct", "bar": True},
            {"key": "value", "label": "輸入額（百万ドル）", "label_en": "Imports (USD M)", "type": "num", "fmt": "1"}, {"key": "hs", "label": "HSコード", "label_en": "HS"}]
    meth = ("CEPII の BACI（%s年、国連の貿易統計を各国の報告の食い違いを調整して整えたデータ）を使いました。品目はHS（6桁）。"
            "1カ国集中度＝最大の相手国からの輸入額 ÷ その品目の輸入額の合計。日本は輸入額100万ドル以上の品目、世界の輸出集中は1億ドル以上の品目です。" % year)
    meth_en = "CEPII BACI (%s), HS 6-digit. Top-1 share = imports from the largest supplier / total imports of the product." % year
    R = [{"id": "jp", "tab": "日本の輸入", "tab_en": "Japan", "title": "日本の輸入で、1つの国に頼っている品目", "title_en": "Japan's imports dependent on one country",
          "desc": "1カ国集中度が高い順。", "rows": jprows[:3000], "columns": cols, "method": meth, "method_en": meth_en, "share_label": "item", "share_value": "share",
          "trend": oc.trend(jprows, "from", 300, "品目", "品目")},
         {"id": "any", "tab": "どの国でも", "tab_en": "Any country", "title": "国を選んで、1つの国に頼っている輸入品目を見る", "title_en": "Choose a country",
          "per_country": {"list": pcl, "path": "data/country/%s.json", "default": "USA"}, "rows": [], "columns": cols, "method": meth, "method_en": meth_en,
          "share_label": "item", "share_value": "share", "chart": False},
         {"id": "jp-country", "tab": "頼っている国", "tab_en": "By supplier", "title": "日本が輸入の5割以上を1国に頼る品目の数（相手国別）", "title_en": "Items where one country supplies 50%+ of Japan's imports",
          "rows": cty, "method": meth, "method_en": meth_en, "share_label": "country", "share_value": "n",
          "columns": [{"key": "country", "label": "相手国", "label_en": "Country"}, {"key": "n", "label": "品目数", "label_en": "Items", "type": "num", "bar": True},
                      {"key": "value", "label": "その品目の輸入額（百万ドル）", "label_en": "Imports (USD M)", "type": "num", "fmt": "1"}]},
         {"id": "jp-chapter", "tab": "分野別", "tab_en": "By chapter", "title": "分野別 日本の輸入で1国に5割以上頼る品目の割合", "title_en": "Share of single-country-dependent items by chapter",
          "rows": chrows, "method": meth, "method_en": meth_en, "share_label": "ch", "share_value": "rate",
          "columns": [{"key": "ch", "label": "分野", "label_en": "Chapter"}, {"key": "rate", "label": "1国に5割以上の割合", "label_en": "Share", "type": "num", "fmt": "pct", "bar": True},
                      {"key": "conc", "label": "該当品目", "label_en": "Items", "type": "num"}, {"key": "cn", "label": "うち中国", "label_en": "of which China", "type": "num"}, {"key": "n", "label": "全品目", "label_en": "All", "type": "num"}]},
         {"id": "world", "tab": "世界の独占品目", "tab_en": "World", "title": "世界の輸出を1つの国がほぼ独占している品目", "title_en": "Products whose world exports come mostly from one country",
          "rows": world[:2000], "method": meth, "method_en": meth_en, "share_label": "item", "share_value": "share", "trend": oc.trend(world, "from", 300, "品目", "品目"),
          "columns": [{"key": "item", "label": "品目（英語）", "label_en": "Product"}, {"key": "ch", "label": "分類", "label_en": "Chapter"},
                      {"key": "from", "key_en": "from_en", "label": "最大の輸出国", "label_en": "Top exporter"}, {"key": "share", "label": "世界の輸出に占める割合", "label_en": "World share", "type": "num", "fmt": "pct", "bar": True},
                      {"key": "value", "label": "世界の輸出額（百万ドル）", "label_en": "World exports (USD M)", "type": "num", "fmt": "1"}]},
         {"id": "china", "map": {"iso": "iso", "value": "rate"}, "tab": "各国の中国依存", "tab_en": "China dependence", "title": "輸入額のうち、中国が5割以上を占める品目の割合（国別）", "title_en": "Import value in products where China supplies 50%+",
          "rows": dep, "method": meth, "method_en": meth_en, "share_label": "country", "share_value": "rate",
          "columns": [{"key": "country", "key_en": "country_en", "label": "国・地域", "label_en": "Country"}, {"key": "rate", "label": "割合", "label_en": "Share", "type": "num", "fmt": "pct", "bar": True},
                      {"key": "items", "label": "該当品目", "label_en": "Items", "type": "num"}, {"key": "value", "label": "輸入額（十億ドル）", "label_en": "Imports (USD bn)", "type": "num", "fmt": "1"}]}]
    ncn = sum(1 for r in conc if r["from"] == "中国")
    meta = {"data_period": "%s年" % year,
            "headline": "日本が輸入の5割以上を1つの国に頼っている品目は%d。そのうち%d品目は中国です。" % (len(conc), ncn),
            "headline_en": "Japan relies on a single country for 50%%+ of imports in %d products; %d of them on China." % (len(conc), ncn),
            "stats": [{"label": "日本が輸入の5割以上を1国に頼る品目", "label_en": "Japan: items 50%+ from one country", "value": len(conc), "unit": "品目"},
                      {"label": "うち中国", "label_en": "of which China", "value": sum(1 for r in conc if r["from"] == "中国"), "unit": "品目"},
                      {"label": "調べた日本の輸入品目", "label_en": "Items checked", "value": len(jprows), "unit": "品目"}],
            "sources": [{"name": "BACI", "org": "CEPII（国連 Comtrade を基に作成）", "url": PAGE, "license": "Etalab Open License 2.0"}]}
    search = [{"n": r["item"][:80], "s": r["ch"], "k": [["最大の相手国", r["from"]], ["集中度", "%.0f%%" % (r["share"] * 100)], ["HS", r["hs"]]]} for r in jprows[:6000]]
    oc.write(meta, R, search=search)


if __name__ == "__main__":
    oc.main(run)
