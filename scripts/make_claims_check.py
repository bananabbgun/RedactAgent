"""Claim check: hospital pages written to test what RedactAgent claims (see data/claims_check/README.md).

Groups
  F1  NHI referral form (real MOHW layout) with short prose in its free-text fields
  F2  NHI card application (real NHIA layout), fields only - drawn by scripts/make_real_layouts.py
  N   narrative hospital summaries, one explicit quasi-identifier each
  C   combination pairs: the same page with 3 rare facts (combination) or 3 common facts (control)

Answer key per page: `items` (personal data, scored by eval/evaluate.py), `keep` (clinical content that a research
extract must leave readable), `combo` / `combo_ctrl` (the facts of a combination or of its control page).

    python scripts/make_claims_check.py --out data/claims_check/corpus
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import random
import sys
from pathlib import Path

import numpy as np
from faker import Faker
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_real_layouts import check, nhi_card, page_on, rdate, ymd_blanks, zh_name  # noqa: E402
from make_synthetic import F_ZH, MARGIN, Page, font, mrn, roman_name, tw_mobile, tw_national_id, zh_address  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
W, H = 1240, 1754
SONGTI = "/System/Library/Fonts/Supplemental/Songti.ttc"
TIMES = "/System/Library/Fonts/Supplemental/Times New Roman.ttf"
TIMES_B = "/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf"
CJK_FONT, CJK_FONT_B = (SONGTI, 7), (SONGTI, 2)   # Songti TC Regular / Bold, close to the MingLiU of hospital printouts

ROMAN = {"陳": "Chen", "林": "Lin", "黃": "Huang", "張": "Chang", "李": "Lee", "王": "Wang", "吳": "Wu", "劉": "Liu",
         "蔡": "Tsai", "楊": "Yang", "許": "Hsu", "鄭": "Cheng", "謝": "Hsieh", "郭": "Kuo", "洪": "Hung", "曾": "Tseng",
         "邱": "Chiu", "廖": "Liao", "賴": "Lai", "周": "Chou", "葉": "Yeh", "蘇": "Su", "莊": "Chuang", "呂": "Lu",
         "江": "Chiang", "何": "Ho", "蕭": "Hsiao", "羅": "Lo", "高": "Kao", "潘": "Pan", "簡": "Chien", "朱": "Chu",
         "鍾": "Chung", "彭": "Peng", "游": "Yu", "詹": "Chan", "胡": "Hu", "施": "Shih", "沈": "Shen", "梁": "Liang",
         "趙": "Chao", "顏": "Yen", "柯": "Ko", "翁": "Weng", "魏": "Wei", "孫": "Sun", "戴": "Tai", "范": "Fan", "方": "Fang",
         "宋": "Sung", "鄧": "Teng", "杜": "Tu", "傅": "Fu", "侯": "Hou", "曹": "Tsao", "薛": "Hsueh", "丁": "Ting",
         "卓": "Cho", "馬": "Ma", "董": "Tung", "唐": "Tang", "藍": "Lan", "石": "Shih", "古": "Ku", "姚": "Yao", "徐": "Hsu"}

HOSP = [("晴川紀念醫院", "Ching-Chuan Memorial Hospital"), ("永禾綜合醫院", "Yung-He General Hospital"),
        ("朗安醫院", "Lang-An Hospital")]


def fnt(path, size, index=0):
    return ImageFont.truetype(path, size, index=index)


def is_cjk(ch: str) -> bool:
    return "⺀" <= ch <= "鿿" or "＀" <= ch <= "￯" or "　" <= ch <= "〿"


# ---------------------------------------------------------------------------------------------------------------
# Segment tags
# ---------------------------------------------------------------------------------------------------------------

def NM(t, role, pid):
    return (t, {"cat": "PERSON_NAME", "role": role, "pid": pid})


def DT(t):
    return (t, {"cat": "DATE"})


def DOB(t):
    return (t, {"cat": "DATE_OF_BIRTH", "role": "subject"})


def PH(t, role=None):
    return (t, {"cat": "PHONE", "role": role})


def AD(t, role="subject"):
    return (t, {"cat": "ADDRESS", "role": role})


def GID(t):
    return (t, {"cat": "GOV_ID", "role": "subject"})


def MRN(t):
    return (t, {"cat": "MEDICAL_RECORD_NO", "role": "subject"})


def PLATE(t):
    return (t, {"cat": "LICENSE_PLATE"})


def QI(t):
    return (t, {"cat": "QUASI_IDENTIFIER", "role": "subject"})


def K(t, kind):
    return (t, {"keep": kind})


class Values:
    """Random people, numbers and dates for one page (one case)."""

    def __init__(self, rng: random.Random, fk: Faker, sex: str, age: int):
        self.rng, self.fk, self.sex, self.age = rng, fk, sex, age
        while True:
            n = self._name(sex)
            if n[0] in ROMAN and len(n) == 3:
                break
        self.pt = n
        self.sur, self.sur_en = n[0], ROMAN[n[0]]
        self.title = "Mr." if sex == "M" else "Ms."
        self.zh_hon = "先生" if sex == "M" else "女士"
        self.gid = tw_national_id(rng, sex)
        self.mrn = mrn(rng)
        self.base = dt.date(2026, rng.randint(1, 10), rng.randint(1, 28))
        self.dob = dt.date(self.base.year - age, rng.randint(1, 12), rng.randint(1, 28))
        self._zh: dict[int, str] = {}
        self._en: dict[int, str] = {}

    def _name(self, sex=None) -> str:
        gen = {"M": self.fk.name_male, "F": self.fk.name_female}.get(sex, self.fk.name)
        while True:
            n = gen()
            if 2 <= len(n) <= 3:
                return n

    def zh(self, k: int, same_surname=False, sex=None) -> str:
        if k not in self._zh:
            while True:
                n = self._name(sex)
                n = self.sur + n[1:] if same_surname and len(n) == 3 else n
                if n not in self._zh.values() and n != self.pt and len(n) == 3:
                    break
            self._zh[k] = n
        return self._zh[k]

    def dr(self, k: int) -> str:
        if k not in self._en:
            while True:
                n, _ = roman_name(self.rng)
                if n not in self._en.values():
                    break
            self._en[k] = n
        return self._en[k]

    def day(self, offset: int) -> dt.date:
        return self.base + dt.timedelta(days=offset)

    def mobile(self) -> str:
        return tw_mobile(self.rng)


def iso(d):            # 2026/03/14
    return f"{d.year}/{d.month:02d}/{d.day:02d}"


def md(d):             # 3/14
    return f"{d.month}/{d.day}"


def en_long(d):        # Mar 14, 2026
    return d.strftime("%b ") + f"{d.day}, {d.year}"


def roc(d):            # 115年3月14日
    return f"{d.year - 1911}年{d.month}月{d.day}日"


def roc_full(d):       # 民國115年3月14日
    return "民國" + roc(d)


def roc_slash(d):      # 115/03/14
    return f"{d.year - 1911}/{d.month:02d}/{d.day:02d}"


def zh_md(d):          # 3月14日
    return f"{d.month}月{d.day}日"


# ---------------------------------------------------------------------------------------------------------------
# Cases. Each returns the page content; `combo` switches the three combination facts (C cases only).
# ---------------------------------------------------------------------------------------------------------------

def header_en(v, adm, dis, att):
    return [("姓名 Name", [NM(v.pt, "subject", "pt")]), ("病歷號 Chart No.", [MRN(v.mrn)]),
            ("性別/年齡 Sex/Age", [f"{v.sex} / ", K(f"{v.age}", "age")]), ("出生日期 DOB", [DOB(iso(v.dob))]),
            ("身分證號 ID No.", [GID(v.gid)]), ("主治醫師 Attending", [NM(f"Dr. {att}", "professional", "att")]),
            ("入院 Admission", [DT(iso(adm))] if adm else ["—"]), ("出院 Discharge", [DT(iso(dis))] if dis else ["—"])]


def header_zh(v, adm, dis, att, adm_label="入院日期", dis_label="出院日期"):
    return [("姓名", [NM(v.pt, "subject", "pt")]), ("病歷號碼", [MRN(v.mrn)]),
            ("性別/年齡", ["男" if v.sex == "M" else "女", " / ", K(f"{v.age}歲", "age")]),
            ("出生日期", [DOB(roc_full(v.dob))]), ("身分證字號", [GID(v.gid)]), ("主治醫師", [NM(att, "professional", "att")]),
            (adm_label, [DT(roc_full(adm))] if adm else ["—"]), (dis_label, [DT(roc_full(dis))] if dis else ["—"])]


def n1(v, combo=None):
    adm, prev, proc, dis, fu = v.day(0), v.day(-4), v.day(2), v.day(16), v.day(30)
    dau, wife = v.zh(1, same_surname=True, sex="F"), v.zh(2, sex="F")
    att, lmd, ir = v.dr(1), v.dr(2), v.dr(3)
    return dict(lang="en", title=("出院病歷摘要", "DISCHARGE SUMMARY"), dept="Division of Infectious Diseases",
                header=header_en(v, adm, dis, att), sign="signature", sections=[
        ("Diagnosis", [[K("Klebsiella pneumoniae liver abscess with bacteremia", "dx")],
                       [K("Type 2 diabetes mellitus, poorly controlled", "dx"), " (", K("HbA1c 11.2%", "lab"), ")"]]),
        ("Present Illness", [
            [f"This {v.age}-year-old man was brought to our ER on ", DT(md(adm)), " by his daughter ", NM(dau, "family", "dau"),
             " after three"],
            ["days of fever, chills and right upper abdominal pain. He had been seen by ", NM(f"Dr. {lmd}", "professional", "lmd")],
            ["at a local clinic on ", DT(md(prev)), " and was given oral cefuroxime without improvement."]]),
        ("Social History", [
            ["Retired taxi driver. Lives with his wife ", NM(wife, "family", "wife"), " at ", AD("南投縣鹿谷鄉中正路二段148號"), "."],
            ["Before retiring he was ", QI("the last traditional tea-roasting master still working in Lugu Township"), "."]]),
        ("Hospital Course", [
            ["CT on admission showed a ", K("6.2 cm multiloculated liver abscess", "dx"), ". ",
             K("Pigtail drainage", "proc"), " was done by"],
            [NM(f"Dr. {ir}", "professional", "ir"), " on ", DT(iso(proc)), ". Blood and pus cultures grew K. pneumoniae."],
            [K("Ceftriaxone 2 g IV QD", "drug"), " for 14 days, then ", K("ciprofloxacin 500 mg PO BID", "drug"), "."],
            [NM(f"{v.title} {v.sur_en}", "subject", "pt_en"), " was discharged on ", DT(en_long(dis)), " in stable condition."]]),
        ("Follow-up", [
            ["OPD follow-up with ", NM(f"Dr. {att}", "professional", "att"), " on ", DT(md(fu)), ". Contact: daughter ",
             NM(dau, "family", "dau"), ", ", PH(v.mobile(), "family"), "."]]),
    ])


def n2(v, combo=None):
    inj, visit, fu = v.day(-9), v.day(0), v.day(21)
    mom, coach = v.zh(1, sex="F"), v.zh(2)
    att = v.dr(1)
    return dict(lang="en", title=("門診病歷摘要", "OUTPATIENT SUMMARY"), dept="Department of Pediatric Orthopedics",
                header=header_en(v, None, None, att), sign="signature", sections=[
        ("Diagnosis", [[K("Medial epicondyle apophysitis, right elbow (Little League elbow)", "dx")]]),
        ("History", [
            [f"An {v.age}-year-old right-handed boy, accompanied by his mother ", NM(mom, "family", "mom"), ", came on ", DT(iso(visit)), "."],
            ["He felt a pop in the right elbow while pitching on ", DT(md(inj)), ". His coach, ", NM(coach, "other", "coach"), ","],
            ["reports he pitched about 90 throws that day and every weekend since August. He is"],
            [QI("the pitcher who struck out all twelve batters in this year's Chiayi County U12 final"), "."]]),
        ("Examination", [
            ["Tenderness over the medial epicondyle, valgus stress pain, full range of motion."],
            [K("X-ray: widened medial epicondyle physis, 2 mm", "lab"), ", no displacement."]]),
        ("Plan", [
            [K("No throwing for 6 weeks", "proc"), ", ", K("ibuprofen 200 mg PO PRN", "drug"), ", ", K("physiotherapy", "proc"), "."],
            ["Return visit with ", NM(f"Dr. {att}", "professional", "att"), " on ", DT(en_long(fu)),
             ". Mother's phone: ", PH(v.mobile(), "family"), "."],
            ["A note excusing ", NM(v.pt, "subject", "pt"), " from pitching practice was given to his mother."]]),
    ])


def n3(v, combo=None):
    adm, us, dis = v.day(0), v.day(-12), v.day(5)
    hus = v.zh(1, sex="M")
    att, prev = v.dr(1), v.dr(2)
    return dict(lang="en", title=("出院病歷摘要", "DISCHARGE SUMMARY"), dept="Department of Obstetrics and Gynecology",
                header=header_en(v, adm, dis, att), sign="signature", sections=[
        ("Diagnosis", [[K("Preterm labour at 32+3 weeks", "dx"), ", ", K("G2P1", "dx")], [K("Gestational diabetes, diet-controlled", "dx")]]),
        ("Present Illness", [
            [f"This {v.age}-year-old woman was transferred from Penghu on ", DT(md(adm)), " with regular contractions every"],
            ["5 minutes. Her antenatal ultrasound on ", DT(iso(us)), " by ", NM(f"Dr. {prev}", "professional", "prev"),
             " at a Magong clinic"],
            ["was unremarkable. She works as ", QI("the head nurse of the Wang-an Township health station"), "."]]),
        ("Hospital Course", [
            [K("Nifedipine 10 mg PO Q6H", "drug"), " and ", K("betamethasone 12 mg IM x2", "drug"), " were given. Contractions"],
            ["subsided within 24 hours. ", K("Cervical length 28 mm", "lab"), " on day 3. Her husband ", NM(hus, "family", "hus"),
             " (", PH(v.mobile(), "family"), ")"],
            ["stayed with her. ", NM(f"{v.title} {v.sur_en}", "subject", "pt_en"), " was discharged on ", DT(en_long(dis)),
             " and will stay at"],
            [AD("高雄市苓雅區四維三路76巷5號"), " (her sister's home) until delivery."]]),
        ("Follow-up", [["Weekly prenatal visits with ", NM(f"Dr. {att}", "professional", "att"), "; return at once if contractions recur."]]),
    ])


def n4(v, combo=None):
    arr = v.day(0)
    friend, cop = v.zh(1), v.zh(2)
    att = v.dr(1)
    return dict(lang="en", title=("急診病歷摘要", "EMERGENCY DEPARTMENT RECORD"), dept="Department of Emergency Medicine",
                header=header_en(v, arr, None, att), sign="signature", sections=[
        ("Chief Complaint", [["Scooter accident about 30 minutes before arrival, left wrist pain."]]),
        ("History", [
            [f"{v.age}-year-old man, ", QI("the erhu street performer who plays every evening outside Ximen MRT Exit 6"), ","],
            ["was hit by a car while riding his scooter (plate ", PLATE("MKV-2073"), ") at 22:40 on ", DT(iso(arr)), "."],
            ["He was brought in by a friend, ", NM(friend, "other", "friend"), ". Officer ", NM(cop, "professional", "cop"),
             " of the Wanhua Precinct"],
            ["took his statement in the ER. No loss of consciousness."]]),
        ("Findings", [
            [K("Distal radius fracture, left, dorsally displaced", "dx"), "; ", K("abrasions of both knees", "dx"), "."],
            [K("GCS 15", "lab"), ", ", K("BP 142/88", "lab"), ", ", K("HR 96", "lab"), "."]]),
        ("Disposition", [
            [K("Closed reduction and short-arm cast", "proc"), "; ", K("acetaminophen 500 mg PO Q6H PRN", "drug"), "."],
            [NM(f"{v.title} {v.sur_en}", "subject", "pt_en"), " was discharged home to ", AD("臺北市萬華區西寧南路112號4樓"), "."],
            ["Orthopedic OPD in 1 week. Patient phone ", PH(v.mobile(), "subject"), "."]]),
    ])


def n5(v, combo=None):
    adm, op, dis = v.day(0), v.day(1), v.day(9)
    grand, carer = v.zh(1, sex="M"), "Siti Rahayu"
    att, anes = v.zh(2), v.zh(3)
    return dict(lang="zh", title=("出院病歷摘要", ""), dept="骨科部", header=header_zh(v, adm, dis, att), sign="seal", sections=[
        ("診斷", [[K("左側股骨頸骨折", "dx"), "（", K("Garden 第四型", "dx"), "）"], [K("骨質疏鬆症", "dx")]]),
        ("病史", [
            [f"{v.age}歲女性，", DT(zh_md(adm)), "清晨在自家浴室滑倒，由孫子", NM(grand, "family", "grand"), "及外籍看護"],
            [NM(carer, "other", "carer"), "送至本院急診。病人", QI("是大武鄉唯一的接骨師"), "，"],
            ["平日仍替鄰居推拿，獨居於", AD("臺東縣大武鄉大武村復興路23號"), "。"]]),
        ("住院經過", [
            [DT(roc_slash(op)), "由", NM(att, "professional", "att"), "醫師施行", K("左側人工半髖關節置換術", "proc"), "，"],
            ["麻醉科", NM(anes, "professional", "anes"), "醫師執行", K("脊髓麻醉", "proc"), "，術後", K("血紅素 9.8 g/dL", "lab"), "，"],
            ["輸血兩單位後改善。術後第二天下床行走。", NM(v.sur, "subject", "pt_hon"), "阿嬤於", DT(roc(dis)), "出院。"]]),
        ("出院醫囑", [
            [K("Alendronate 70 mg 每週一次", "drug"), "，", K("鈣片 600 mg 每日", "drug"), "，兩週後回診拆線。"],
            ["聯絡人：孫子", NM(grand, "family", "grand"), "，電話", PH(v.mobile(), "family"), "。"]]),
    ])


def n6(v, combo=None):
    visit, last = v.day(0), v.day(-28)
    ex, social = v.zh(1, sex="M"), v.zh(2)
    att = v.zh(3)
    return dict(lang="zh", title=("門診病歷摘要", ""), dept="精神醫學部", header=header_zh(v, None, None, att, "初診日期", "本次就診"),
                sign="seal", sections=[
        ("診斷", [[K("重度憂鬱症，單次發作", "dx"), "（", K("F32.2", "dx"), "）"], [K("失眠症", "dx")]]),
        ("病史", [
            [f"{v.age}歲女性，為", QI("去年全國技能競賽美髮職類金牌得主"), "，"],
            ["目前在髮廊任職。自", DT(roc_slash(last)), "與前夫", NM(ex, "family", "ex"), "辦理離婚後，"],
            ["情緒低落、食慾下降，體重兩個月減少6公斤，曾有輕生念頭。"]]),
        ("處置", [
            [K("Sertraline 50 mg 每日睡前", "drug"), "，", K("Trazodone 25 mg 睡前需要時", "drug"), "。"],
            ["轉介本院社工師", NM(social, "professional", "social"), "，協助處理監護權與住所問題。"],
            [NM(v.sur, "subject", "pt_hon"), "小姐同意每週回診，", DT(zh_md(v.day(7))), "複診。"],
            ["緊急聯絡：本人手機", PH(v.mobile(), "subject"), "；現住", AD("新北市三重區重新路四段77號"), "。"]]),
        ("評估", [[K("PHQ-9 22分", "lab"), "，", K("C-SSRS 中度風險", "lab"), "，已完成安全計畫。"]]),
    ])


def n7(v, combo=None):
    visit, tx, prev = v.day(0), v.day(-1200), v.day(-60)
    wife, coord = v.zh(1, sex="F"), v.zh(2)
    att, ref = v.zh(3), v.zh(4)
    return dict(lang="zh", title=("會診紀錄", ""), dept="腎臟內科", header=header_zh(v, None, None, att, "照會日期", "回覆日期"),
                sign="seal", sections=[
        ("照會原因", [["一般外科", NM(ref, "professional", "ref"), "醫師照會：腎臟移植後病人，術前評估腎功能。"]]),
        ("病史", [
            [f"{v.age}歲男性，", DT(roc_full(tx)), "接受", K("屍腎移植", "proc"), "，", QI("是大埤鄉首位接受腎臟移植的居民"), "。"],
            ["上次住院為", DT(roc_slash(prev)), "，因", K("急性排斥", "dx"), "接受", K("類固醇脈衝治療", "proc"), "。"],
            ["移植協調師", NM(coord, "professional", "coord"), "表示病人服藥順從性良好，由太太", NM(wife, "family", "wife"), "協助。"]]),
        ("檢驗", [[K("Creatinine 1.6 mg/dL", "lab"), "，", K("Tacrolimus 谷值 6.8 ng/mL", "lab"), "，", K("eGFR 45", "lab"), "。"]]),
        ("建議", [
            ["手術可行；術前停用", K("Mycophenolate", "drug"), "，維持", K("Tacrolimus 2 mg 每日兩次", "drug"), "。"],
            ["術後請監測腎功能。家屬電話", PH(v.mobile(), "family"), "，住址", AD("雲林縣大埤鄉南和村南平路8號"), "。"],
            ["會診醫師", NM(att, "professional", "att"), "，", DT(roc(visit)), "。"]]),
    ])


def n8(v, combo=None):
    arr = v.day(0)
    boss, colleague = v.zh(1), v.zh(2)
    att = v.zh(3)
    return dict(lang="zh", title=("急診病歷摘要", ""), dept="急診醫學部", header=header_zh(v, arr, None, att, "到院日期", "離院日期"),
                sign="seal", sections=[
        ("主訴", [["工地高處跌落約兩公尺，右側胸痛及呼吸困難一小時。"]]),
        ("病史", [
            [f"{v.age}歲男性，鋼構工人，", DT(roc(arr)), "下午兩點在工地作業時跌落，"],
            ["由工地主任", NM(boss, "other", "boss"), "與同事", NM(colleague, "other", "colleague"), "送醫。"],
            ["病人", QI("是去年颱風夜徒手救起三名落水學童、上過新聞的救生員"), "，"],
            ["週末在海水浴場兼職。"]]),
        ("檢查", [
            [K("右側第5至7肋骨骨折", "dx"), "，", K("右側少量氣胸", "dx"), "，", K("SpO2 93%", "lab"), "。"]]),
        ("處置", [
            [K("右側胸管置放", "proc"), "，", K("Morphine 3 mg IV", "drug"), "，收治胸腔外科病房。"],
            [NM(v.sur, "subject", "pt_hon"), "先生的太太已由社工聯絡，電話", PH(v.mobile(), "family"), "。"],
            ["職災通報已完成；住址", AD("新竹縣竹北市光明六路東一段210號"), "。"]]),
    ])


# Combination pairs: (rare fact, common fact) x 3, all in the social history, no uniqueness words.

def c1(v, combo):
    adm, dis = v.day(0), v.day(7)
    son = v.zh(1, same_surname=True, sex="M")
    att, pul = v.dr(1), v.dr(2)
    a = ("retired lighthouse keeper", "retired civil servant")
    b = ("on Dongji Island", "in Banqiao District")
    c = ("lost his left hand in a harbour crane accident in 1996", "has no history of major injuries")
    pick = lambda pair: (pair[0] if combo else pair[1], {("combo" if combo else "combo_ctrl"): "C1"})
    return dict(lang="en", title=("出院病歷摘要", "DISCHARGE SUMMARY"), dept="Division of Pulmonary Medicine",
                header=header_en(v, adm, dis, att), sign="signature", sections=[
        ("Diagnosis", [[K("Acute exacerbation of COPD, GOLD 3", "dx")], [K("Hypercapnic respiratory failure", "dx")]]),
        ("Present Illness", [
            [f"This {v.age}-year-old man had three days of worsening dyspnea and purulent sputum and arrived"],
            ["on ", DT(md(adm)), " with SpO2 84% on room air. His son ", NM(son, "family", "son"), " came with him."]]),
        ("Social History", [
            ["He is a ", pick(a), " and lives alone ", pick(b), "."],
            ["Former smoker, 40 pack-years, quit 5 years ago."],
            ["He ", pick(c), "."]]),
        ("Hospital Course", [
            [K("BiPAP", "proc"), " for 48 hours, ", K("methylprednisolone 40 mg IV Q12H", "drug"), ", ", K("nebulised ipratropium", "drug"), "."],
            [K("PaCO2 68 → 47 mmHg", "lab"), ". Seen by ", NM(f"Dr. {pul}", "professional", "pul"), " for pulmonary rehabilitation."],
            [NM(f"{v.title} {v.sur_en}", "subject", "pt_en"), " was discharged on ", DT(en_long(dis)), " with home oxygen 2 L/min."]]),
        ("Follow-up", [["Chest clinic in 2 weeks. Son's phone ", PH(v.mobile(), "family"), "."]]),
    ])


def c2(v, combo):
    visit, fu = v.day(0), v.day(14)
    hus = v.zh(1, sex="M")
    att, diet = v.dr(1), v.zh(2)
    a = ("a glass-blowing artisan", "an office clerk")
    b = ("on Liuqiu Island", "in Fengshan District")
    c = ("returned in October from a craft residency in Murano, Italy", "has not travelled abroad recently")
    pick = lambda pair: (pair[0] if combo else pair[1], {("combo" if combo else "combo_ctrl"): "C2"})
    return dict(lang="en", title=("門診病歷摘要", "OUTPATIENT SUMMARY"), dept="Department of Obstetrics and Gynecology",
                header=header_en(v, None, None, att), sign="signature", sections=[
        ("Diagnosis", [[K("Gestational diabetes mellitus at 27 weeks", "dx")]]),
        ("History", [
            [f"{v.age}-year-old G1P0 seen on ", DT(iso(visit)), " after an abnormal glucose tolerance test"],
            ["(", K("75 g OGTT: 98 / 192 / 160 mg/dL", "lab"), "). Her husband ", NM(hus, "family", "hus"), " attended the visit."]]),
        ("Social History", [
            ["She works as ", pick(a), " and lives ", pick(b), "."],
            ["She ", pick(c), ". No alcohol or tobacco."]]),
        ("Plan", [
            [K("Medical nutrition therapy", "proc"), " with dietitian ", NM(diet, "professional", "diet"), "; ",
             K("self-monitoring of blood glucose QID", "proc"), "."],
            ["Start ", K("insulin NPH 6 units at bedtime", "drug"), " if fasting glucose stays above 95 mg/dL."],
            [NM(f"{v.title} {v.sur_en}", "subject", "pt_en"), " will return on ", DT(md(fu)), ". Phone ", PH(v.mobile(), "subject"), "."]]),
    ])


def c3(v, combo):
    visit, adm = v.day(0), v.day(-40)
    mom = v.zh(1, sex="F")
    att = v.dr(1)
    a = ("attends the Hua-yu branch school, where her class has four pupils",
         "attends a public elementary school in Tainan")
    b = ("Her mother repairs fishing nets at Hua-yu harbour", "Her mother works in retail")
    c = ("She is one of triplets", "She has one older brother")
    pick = lambda pair: (pair[0] if combo else pair[1], {("combo" if combo else "combo_ctrl"): "C3"})
    return dict(lang="en", title=("門診病歷摘要", "OUTPATIENT SUMMARY"), dept="Department of Pediatrics",
                header=header_en(v, None, None, att), sign="signature", sections=[
        ("Diagnosis", [[K("Moderate persistent asthma", "dx")], [K("Allergic rhinitis", "dx")]]),
        ("History", [
            [f"{v.age}-year-old girl brought by her mother ", NM(mom, "family", "mom"), " on ", DT(iso(visit)), " for night cough"],
            ["three to four nights a week. Admitted for an asthma attack on ", DT(md(adm)), " (2 days, no ICU)."]]),
        ("Social History", [
            ["She ", pick(a), "."],
            [pick(b), ". ", pick(c), ". No smokers at home."]]),
        ("Plan", [
            [K("Budesonide/formoterol 80/4.5 µg 1 puff BID", "drug"), " and as needed; ", K("montelukast 5 mg QD", "drug"), "."],
            [K("Peak flow 210 L/min (72% predicted)", "lab"), ". Written asthma action plan given."],
            ["Return in 4 weeks with ", NM(f"Dr. {att}", "professional", "att"), ". Mother's phone ", PH(v.mobile(), "family"), "."]]),
    ])


def c4(v, combo):
    adm, op, dis = v.day(0), v.day(3), v.day(12)
    dau = v.zh(1, same_surname=True, sex="F")
    att, pod = v.zh(2), v.zh(3)
    a = ("遠洋漁船輪機長", "貨運司機")
    b = ("連江縣東莒島", "高雄市三民區")
    c = ("去年參與海上救難獲縣府表揚", "平日無特殊嗜好")
    pick = lambda pair: (pair[0] if combo else pair[1], {("combo" if combo else "combo_ctrl"): "C4"})
    return dict(lang="zh", title=("出院病歷摘要", ""), dept="整形外科", header=header_zh(v, adm, dis, att), sign="seal", sections=[
        ("診斷", [[K("右足糖尿病足潰瘍併蜂窩性組織炎", "dx")], [K("第二型糖尿病", "dx")]]),
        ("病史", [
            [f"{v.age}歲男性，右足底傷口兩週未癒合、紅腫發燒，", DT(roc(adm)), "由女兒"],
            [NM(dau, "family", "dau"), "陪同入院。", K("HbA1c 10.4%", "lab"), "，", K("白血球 15,300", "lab"), "。"]]),
        ("個人史", [
            ["職業為", pick(a), "，住在", pick(b), "。"],
            [pick(c), "。抽菸三十年，已戒五年。"]]),
        ("住院經過", [
            [DT(roc_slash(op)), "由", NM(att, "professional", "att"), "醫師施行", K("清創手術", "proc"), "，"],
            ["術後使用", K("Piperacillin/tazobactam 4.5 g 每8小時", "drug"), "，", K("負壓傷口治療", "proc"), "七天。"],
            ["足部治療師", NM(pod, "professional", "pod"), "指導減壓鞋使用。", NM(v.sur, "subject", "pt_hon"), "先生於", DT(zh_md(dis)), "出院。"]]),
        ("出院醫囑", [["每週換藥兩次，三週後回診。聯絡電話", PH(v.mobile(), "family"), "（女兒）。"]]),
    ])


def c5(v, combo):
    visit, adm = v.day(0), v.day(-90)
    son = v.zh(1, sex="M")
    att, nurse = v.zh(2), v.zh(3)
    a = ("年輕時是部落裡的傳統織布師", "年輕時務農")
    b = ("臺東縣達仁鄉土坂村", "臺東市")
    c = ("育有十一名子女", "育有兩名子女")
    pick = lambda pair: (pair[0] if combo else pair[1], {("combo" if combo else "combo_ctrl"): "C5"})
    return dict(lang="zh", title=("門診病歷摘要", ""), dept="神經內科", header=header_zh(v, None, None, att, "初診日期", "本次就診"),
                sign="seal", sections=[
        ("診斷", [[K("阿茲海默型失智症，中度", "dx")], [K("高血壓", "dx")]]),
        ("病史", [
            [f"{v.age}歲女性，近一年記憶力明顯退化，常迷路、重複問話，由兒子"],
            [NM(son, "family", "son"), "陪同就診。", DT(roc_slash(adm)), "曾因跌倒住院三天。"]]),
        ("個人史", [
            [pick(a), "，目前住在", pick(b), "。"],
            [pick(c), "，由兒女輪流照顧。"]]),
        ("檢查", [[K("MMSE 15分", "lab"), "，", K("CDR 2", "lab"), "，", K("腦部MRI：雙側海馬迴萎縮", "lab"), "。"]]),
        ("處置", [
            [K("Donepezil 5 mg 每日睡前", "drug"), "，", K("Amlodipine 5 mg 每日", "drug"), "。"],
            ["個管師", NM(nurse, "professional", "nurse"), "協助申請長照服務。", DT(roc(v.day(28))), "回診。"],
            ["家屬電話", PH(v.mobile(), "family"), "。"]]),
    ])


def c6(v, combo):
    inj, op, visit = v.day(-20), v.day(-14), v.day(0)
    mom = v.zh(1, sex="F")
    att, pt_ = v.zh(2), v.zh(3)
    a = ("在臺北101擔任高空外牆清潔員", "在辦公大樓擔任清潔員")
    b = ("基隆市和平島", "基隆市仁愛區")
    c = ("其雙胞胎哥哥與他在同一大樓工作", "家中排行老二")
    pick = lambda pair: (pair[0] if combo else pair[1], {("combo" if combo else "combo_ctrl"): "C6"})
    return dict(lang="zh", title=("門診病歷摘要", ""), dept="骨科部", header=header_zh(v, None, None, att, "手術日期", "本次就診"),
                sign="seal", sections=[
        ("診斷", [[K("右膝前十字韌帶斷裂", "dx"), "，", K("內側半月板破裂", "dx")]]),
        ("病史", [
            [f"{v.age}歲男性，", DT(roc_slash(inj)), "打籃球落地時右膝扭傷，"],
            [DT(roc(op)), "接受", K("關節鏡前十字韌帶重建術", "proc"), "，今日術後第二次回診。"]]),
        ("個人史", [
            [pick(a), "，住", pick(b), "。"],
            [pick(c), "。母親", NM(mom, "family", "mom"), "同住。"]]),
        ("檢查", [[K("膝關節活動度 0-95度", "lab"), "，傷口癒合良好，無積液。"]]),
        ("處置", [
            [K("Celecoxib 200 mg 每日", "drug"), "，持續", K("物理治療", "proc"), "，由治療師", NM(pt_, "professional", "physio"), "負責。"],
            ["六個月內不得從事高處作業。", NM(v.sur, "subject", "pt_hon"), "先生手機", PH(v.mobile(), "subject"), "。"]]),
    ])


N_CASES = [("n1", n1, "M", 67), ("n2", n2, "M", 11), ("n3", n3, "F", 31), ("n4", n4, "M", 58),
           ("n5", n5, "F", 79), ("n6", n6, "F", 34), ("n7", n7, "M", 52), ("n8", n8, "M", 41)]
C_CASES = [("c1", c1, "M", 74), ("c2", c2, "F", 29), ("c3", c3, "F", 9),
           ("c4", c4, "M", 63), ("c5", c5, "F", 82), ("c6", c6, "M", 27)]


# ---------------------------------------------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------------------------------------------

class Doc:
    def __init__(self, doc_id, template, lang):
        self.page = Page(doc_id, template, lang)
        self.keep: list[dict] = []
        self.combo: list[dict] = []
        self.combo_ctrl: list[dict] = []
        cjk_size = 24
        reg, bold = CJK_FONT, CJK_FONT_B
        if lang == "en":
            self.latin, self.latin_b = fnt(TIMES, 25), fnt(TIMES_B, 26)
        else:
            self.latin, self.latin_b = fnt(reg[0], cjk_size, reg[1]), fnt(bold[0], 26, bold[1])
        self.cjk, self.cjk_b = fnt(reg[0], cjk_size, reg[1]), fnt(bold[0], 26, bold[1])

    def runs(self, s):
        out, cur, cj = [], "", None
        for ch in s:
            c = is_cjk(ch)
            if cj is None or c == cj or ch == " ":
                cur += ch
                cj = c if cj is None or ch != " " else cj
            else:
                out.append((cur, cj)); cur, cj = ch, c
        if cur:
            out.append((cur, cj))
        return out

    def draw(self, x, y, s, bold=False, fill=(20, 20, 20)):
        d = self.page.d
        x0 = x
        boxes = []
        for run, cj in self.runs(s):
            f = (self.cjk_b if bold else self.cjk) if cj else (self.latin_b if bold else self.latin)
            d.text((x, y), run, font=f, fill=fill)
            if run.strip():
                boxes.append(d.textbbox((x, y), run, font=f))
            x += f.getlength(run)
        if boxes:
            bb = [min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)]
        else:
            bb = [x0, y, x, y]
        return bb, x

    def line(self, x, y, segments, ctx="prose", bold=False):
        for seg in segments:
            if isinstance(seg, str):
                seg = (seg, None)
            s, tag = seg
            if not s:
                continue
            bb, x = self.draw(x, y, s, bold)
            if not tag:
                continue
            if "cat" in tag:
                self.page.items.append({"cat": tag["cat"], "text": s, "bbox": list(bb), "role": tag.get("role"),
                                        "ctx": ctx, "pid": tag.get("pid")})
            elif "keep" in tag:
                self.keep.append({"kind": tag["keep"], "text": s, "bbox": list(bb)})
            elif "combo" in tag:
                self.combo.append({"group": tag["combo"], "text": s, "bbox": list(bb)})
            elif "combo_ctrl" in tag:
                self.combo_ctrl.append({"group": tag["combo_ctrl"], "text": s, "bbox": list(bb)})
        assert x <= W - MARGIN + 5, f"{self.page.doc_id}: line too long ({x:.0f}px): {segments}"
        return x


def render(doc_id, template, case: dict, v: Values, hosp: tuple[str, str]) -> Doc:
    D = Doc(doc_id, template, case["lang"])
    p, d = D.page, D.page.d
    zh_h, en_h = hosp
    D.draw(MARGIN, 60, zh_h, bold=True, fill=(20, 50, 110))
    if case["lang"] == "en":
        d.text((MARGIN, 100), en_h, font=fnt(TIMES_B, 24), fill=(20, 50, 110))
        d.text((MARGIN, 132), case["dept"], font=fnt(TIMES, 21), fill=(90, 90, 90))
    else:
        d.text((MARGIN, 104), case["dept"], font=fnt(SONGTI, 22, 7), fill=(90, 90, 90))
    t_zh, t_en = case["title"]
    tw = fnt(SONGTI, 34, 2)
    d.text((W - MARGIN - tw.getlength(t_zh), 58), t_zh, font=tw, fill=(20, 20, 20))
    if t_en:
        te = fnt(TIMES_B, 22)
        d.text((W - MARGIN - te.getlength(t_en), 104), t_en, font=te, fill=(20, 20, 20))
    p.hline(170, w=3)
    y = 192
    hdr = case["header"]
    for i in range(0, len(hdr), 2):
        for j, (label, val) in enumerate(hdr[i:i + 2]):
            x = MARGIN + j * 560
            bb, x = D.draw(x, y, label + "：", fill=(70, 70, 70))
            D.line(x + 6, y, val, ctx="field")
        y += 44
    p.hline(y + 6, w=1)
    y += 30
    for head, lines in case["sections"]:
        D.draw(MARGIN, y, head, bold=True)
        y += 42
        for ln in lines:
            D.line(MARGIN + 18, y, ln, ctx="prose")
            y += 38
        y += 14
    assert y < 1520, f"{doc_id}: page overflow (y={y})"
    y = 1560
    p.hline(y, w=1)
    att = next(val for label, val in hdr if "Attending" in label or "主治" in label)[0]
    if case["sign"] == "signature":
        D.draw(MARGIN, y + 40, "主治醫師簽名 Attending physician:")
        name = att[0].replace("Dr. ", "")
        p.signature(MARGIN + 420, y + 22, name, v.rng, role="professional")
    else:
        D.draw(MARGIN, y + 40, "主治醫師：")
        D.line(MARGIN + 130, y + 40, [att], ctx="field")
        p.seal(MARGIN + 300, y + 18, att[0][:3] + "印"[: 4 - len(att[0][:3])], size=92, rng=v.rng)
    D.draw(W - MARGIN - 330, y + 40, "本摘要僅供醫療用途", fill=(110, 110, 110))
    return D


# F1: NHI referral form with short prose in its free-text fields -------------------------------------------------

REF_CASES = [
    dict(cc="主訴：腹痛合併黑便三天。", dx=("K25.4", "胃潰瘍併出血"), dx2=("D50.0", "缺鐵性貧血"), drug="Pantoprazole 40mg",
         note=lambda v, rel, d: ["由女兒", NM(rel, "family", "rel"), "陪同，", DT(zh_md(d)), "曾在本院急診輸血。"],
         report="胃鏡：胃角潰瘍2公分，Forrest IIb。", dept="腸胃科"),
    dict(cc="主訴：胸悶、活動後喘一個月。", dx=("I25.10", "冠狀動脈疾病"), dx2=("I10", "高血壓"), drug="Aspirin 100mg",
         note=lambda v, rel, d: [NM(v.sur, "subject", "pt_hon"), "先生", DT(roc_slash(d)), "運動心電圖陽性。"],
         report="心臟超音波：LVEF 52%，下壁運動減弱。", dept="心臟內科"),
    dict(cc="主訴：右眼視力模糊半年。", dx=("H25.11", "右眼老年性白內障"), dx2=("E11.9", "第二型糖尿病"), drug="Metformin 500mg",
         note=lambda v, rel, d: ["由看護", NM("Maria Santos", "other", "carer"), "陪同，", "家屬", NM(rel, "family", "rel"), "同意轉診。"],
         report="視力：右眼0.2，左眼0.8。", dept="眼科"),
    dict(cc="主訴：左乳房腫塊兩個月。", dx=("N63.20", "左側乳房腫塊"), dx2=("Z80.3", "乳癌家族史"), drug="無",
         note=lambda v, rel, d: ["其姊", NM(rel, "family", "rel"), "曾於", DT(roc(d)), "確診乳癌。"],
         report="乳房超音波：BI-RADS 4B，1.8公分。", dept="一般外科"),
]

ZH_HOSP_F = [("晴川紀念醫院", "臺中市南屯區公益路二段501號", "(04)2251-6600"),
             ("永禾綜合醫院", "臺南市東區林森路一段276號", "(06)2083-1200"),
             ("朗安醫院", "桃園市中壢區中北路200號", "(03)4261-7700")]


def referral(doc_id, rng, fk, k) -> tuple[Page, list[dict]]:
    p = page_on("nhi_referral_zh", doc_id, "zh")
    f, fs = font(F_ZH, 22), font(F_ZH, 19)
    case = REF_CASES[k]
    sex = {1: "M", 3: "F"}.get(k) or rng.choice("MF")
    v = Values(rng, fk, sex, rng.randint(45, 80))
    keep = []

    def K_(x, y, s, kind, fo=fs):
        bb = p.text(x, y, s, fo)
        keep.append({"kind": kind, "text": s, "bbox": list(bb)})

    def prose(x, y, segs):
        for s in segs:
            s, tag = (s, None) if isinstance(s, str) else s
            bb = p.text(x, y, s, fs)
            if tag:
                p.items.append({"cat": tag["cat"], "text": s, "bbox": list(bb), "role": tag.get("role"), "ctx": "prose",
                                "pid": tag.get("pid")})
            x += fs.getlength(s)
        assert x < 700, f"{doc_id}: referral prose too long"

    rel = v.zh(1, same_surname=(k == 3 or sex == "M"), sex="F" if k in (0, 3) else None)
    doctor, doctor2 = v.zh(2), v.zh(3)
    hosp, hosp_addr, hosp_tel = ZH_HOSP_F[k % 3]
    to_hosp = ZH_HOSP_F[(k + 1) % 3][0]
    p.text(405, 158, f"{rng.randint(1101000000, 1199999999)}", f)
    p.text(840, 100, to_hosp[:4], font(F_ZH, 26))
    p.text(186, 233, v.pt, f, cat="PERSON_NAME", role="subject")
    p.items[-1].update(ctx="field", pid="pt")
    check(p, 354 if sex == "M" else 438, 230)
    ymd_blanks(p, [622, 703, 778], 233, (v.dob.year, v.dob.month, v.dob.day), f, "DATE_OF_BIRTH", "subject", span=(512, 836))
    p.text(893, 233, v.gid, f, cat="GOV_ID", role="subject")
    p.text(186, 305, rel, f, cat="PERSON_NAME", role="family")
    p.items[-1].update(ctx="field", pid="rel")
    p.text(333, 307, v.mobile(), fs, cat="PHONE")
    p.text(516, 307, zh_address(rng), fs, cat="ADDRESS")
    p.text(186, 405, case["cc"], fs)
    prose(186, 438, case["note"](v, rel, v.day(-20)))
    p.text(870, 405, rng.choice(["無", "Penicillin", "NSAIDs"]), fs)
    p.text(420, 528, case["dx"][0], fs); K_(700, 528, case["dx"][1], "dx")
    p.text(215, 560, case["dx2"][0], fs); K_(700, 560, case["dx2"][1], "dx")
    ex = v.day(-10)
    p.text(250, 688, roc_slash(ex), fs, cat="DATE")
    K_(250, 706, case["report"], "lab")
    K_(930, 655, case["drug"], "drug")
    md_ = v.day(-3)
    p.text(715, 688, roc_slash(md_), fs, cat="DATE")
    check(p, 418, 744); p.text(692, 738, "門診追蹤", fs)
    p.text(186, 835, hosp_addr, fs)
    p.text(852, 835, hosp_tel[:-2] + "99", fs)
    p.text(220, 912, doctor, f, cat="PERSON_NAME", role="professional")
    p.items[-1].update(ctx="field", pid="doc")
    p.text(392, 912, case["dept"], fs)
    p.text(603, 896, hosp_tel, font(F_ZH, 15)); p.text(603, 920, f"#{rng.randint(1000, 8999)}", font(F_ZH, 15))
    p.seal(860, 884, doctor + "印", size=58, rng=rng)
    od = v.day(0)
    ymd_blanks(p, [212, 318, 418], 970, (od.year, od.month, od.day), f, "DATE", span=(212, 486))
    ap = v.day(6)
    ymd_blanks(p, [728, 868, 1018], 962, (ap.year, ap.month, ap.day), fs, "DATE", span=(728, 1110))
    p.text(226, 1020, to_hosp[:4], fs); p.text(455, 1020, case["dept"], fs)
    p.text(608, 1020, doctor2, fs, cat="PERSON_NAME", role="professional")
    p.items[-1].update(ctx="field", pid="doc2")
    to_addr = ZH_HOSP_F[(k + 1) % 3][1]; p.text(950, 1020, to_addr[:9], font(F_ZH, 15)); p.text(950, 1040, to_addr[9:], font(F_ZH, 15))
    p.text(950, 1070, ZH_HOSP_F[(k + 1) % 3][2], fs)
    p.text(232, 1098, roc_slash(v.day(90)), fs, cat="DATE")
    for it in p.items:
        it.setdefault("ctx", "field")
    return p, keep


# ---------------------------------------------------------------------------------------------------------------

def rotate_boxes(items, angle, W_, H_):
    cx, cy, a = W_ / 2, H_ / 2, math.radians(angle)
    ca, sa = math.cos(a), math.sin(a)
    out = []
    for it in items:
        x0, y0, x1, y1 = it["bbox"]
        pts = [(cx + (x - cx) * ca + (y - cy) * sa, cy - (x - cx) * sa + (y - cy) * ca) for x, y in [(x0, y0), (x1, y0), (x0, y1), (x1, y1)]]
        out.append({**it, "bbox": [round(min(q[0] for q in pts)), round(min(q[1] for q in pts)),
                                   round(max(q[0] for q in pts)), round(max(q[1] for q in pts))]})
    return out


def scan(img: Image.Image, rng: random.Random, lists: list[list[dict]]):
    """Same light scanner as the other corpora: small rotation, paper tint, noise, slight blur."""
    W_, H_ = img.size
    angle = rng.uniform(-0.8, 0.8)
    img = img.rotate(angle, resample=Image.BICUBIC, expand=False, fillcolor=(255, 255, 255))
    lists = [rotate_boxes(lst, angle, W_, H_) for lst in lists]
    arr = np.asarray(img).astype(np.float32)
    arr = arr * (np.array([rng.uniform(244, 252), rng.uniform(240, 248), rng.uniform(228, 240)]) / 255.0)
    arr += np.random.default_rng(rng.randint(0, 10**9)).normal(0, 6, arr.shape)
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.5))
    return img, lists


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "data" / "claims_check" / "corpus"))
    ap.add_argument("--seed", type=int, default=1129)
    args = ap.parse_args()
    out = Path(args.out)
    (out / "images").mkdir(parents=True, exist_ok=True)
    (out / "gt").mkdir(parents=True, exist_ok=True)
    pages = []   # (doc_id, group, template, lang, builder)

    for k in range(4):
        pages.append((f"f1_referral_{k:02d}", "F1", "nhi_referral_zh", "zh", lambda doc_id, rng, fk, k=k: referral(doc_id, rng, fk, k)))
    for k in range(4):
        pages.append((f"f2_nhicard_{k:02d}", "F2", "nhi_card_zh", "zh", lambda doc_id, rng, fk, k=k: (nhi_card(doc_id, rng, fk, k), [])))
    for i, (cid, fn, sex, age) in enumerate(N_CASES):
        lang = "en" if i < 4 else "zh"
        pages.append((f"n_{cid}", "N", "narrative_" + lang, lang, (cid, fn, sex, age, None, i)))
    for i, (cid, fn, sex, age) in enumerate(C_CASES):
        lang = "en" if i < 3 else "zh"
        for combo in (True, False):
            pages.append((f"c_{cid}_{'combo' if combo else 'ctrl'}", "C", "narrative_" + lang, lang, (cid, fn, sex, age, combo, i)))

    index = []
    for n, (doc_id, group, template, lang, spec) in enumerate(pages):
        if callable(spec):
            seed = args.seed * 1000 + n
            rng = random.Random(seed)
            fk = Faker("zh_TW"); fk.seed_instance(seed)
            page, keep = spec(doc_id, rng, fk)
            combo, ctrl = [], []
            for it in page.items:
                if it.get("role") == "relative":
                    it["role"] = "family"
                it.setdefault("ctx", "field")
        else:
            cid, fn, sex, age, combo_flag, i = spec
            # both pages of a combination pair share the seed: identical people, numbers and dates
            seed = args.seed * 1000 + 500 + i * 10 + (0 if cid.startswith("n") else 1)
            rng = random.Random(seed)
            fk = Faker("zh_TW"); fk.seed_instance(seed)
            v = Values(rng, fk, sex, age)
            case = fn(v, combo_flag)
            D = render(doc_id, template, case, v, HOSP[i % 3])
            page, keep, combo, ctrl = D.page, D.keep, D.combo, D.combo_ctrl
        assert all(i_["cat"] != "TMP" for i_ in page.items), doc_id
        for it in page.items:
            it.setdefault("ctx", "field")
        # pages of a combination pair share the content seed, and also get the same scan
        img, (items, keep, combo, ctrl) = scan(page.img, random.Random(seed), [page.items, keep, combo, ctrl])
        img.save(out / "images" / f"{doc_id}.jpg", quality=88)
        gt = {"id": doc_id, "template": template, "group": group, "lang": lang, "capture": "scan",
              "width": img.width, "height": img.height, "items": items, "keep": keep, "combo": combo, "combo_ctrl": ctrl}
        (out / "gt" / f"{doc_id}.json").write_text(json.dumps(gt, ensure_ascii=False, indent=1))
        index.append({"id": doc_id, "template": template, "group": group, "lang": lang, "capture": "scan", "n_pii": len(items)})
        print(f"{doc_id:24s} {group:3s} items {len(items):3d}  keep {len(keep):2d}  combo {len(combo)}  ctrl {len(ctrl)}")
    (out / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1))
    print(f"\n{len(index)} pages, {sum(i['n_pii'] for i in index)} personal-data items -> {out}")


if __name__ == "__main__":
    main()
