"""Core checks for jejakdata: your own email, phone, and username footprint.

Everything here is for checking YOUR OWN data through lawful, public means.
No loan-app databases, no leaked-data dumps, no other people's personal data.
"""

from __future__ import annotations

import re
import socket
import urllib.error
import urllib.request
from dataclasses import dataclass, field

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
USERNAME_RE = re.compile(r"^[A-Za-z0-9._-]{2,30}$")

KNOWN_DOMAINS = {
    "gmail.com", "yahoo.com", "yahoo.co.id", "outlook.com", "hotmail.com",
    "icloud.com", "proton.me", "protonmail.com",
}
DISPOSABLE_DOMAINS = {
    "mailinator.com", "tempmail.com", "10minutemail.com", "guerrillamail.com",
    "yopmail.com", "throwaway.email", "getnada.com",
}

# Indonesian mobile prefixes (first 4 digits after +62 -> operator).
OPERATOR_PREFIXES = {
    "Telkomsel": {"811", "812", "813", "821", "822", "823", "851", "852", "853"},
    "Indosat": {"814", "815", "816", "855", "856", "857", "858"},
    "XL": {"817", "818", "819", "859", "877", "878"},
    "Axis": {"831", "832", "833", "838"},
    "Tri": {"895", "896", "897", "898", "899"},
    "Smartfren": {"881", "882", "883", "884", "885", "886", "887", "888", "889"},
}

PLATFORMS = [
    ("GitHub", "https://github.com/{u}"),
    ("GitLab", "https://gitlab.com/{u}"),
    ("Instagram", "https://www.instagram.com/{u}/"),
    ("Threads", "https://www.threads.net/@{u}"),
    ("X", "https://x.com/{u}"),
    ("TikTok", "https://www.tiktok.com/@{u}"),
    ("YouTube", "https://www.youtube.com/@{u}"),
    ("Reddit", "https://www.reddit.com/user/{u}"),
    ("Telegram", "https://t.me/{u}"),
    ("Pinterest", "https://www.pinterest.com/{u}/"),
]

MSG = {
    "en": {
        "email_invalid": "Email format is invalid",
        "email_disposable": "Disposable/temporary email domain",
        "email_known": "Well-known email provider",
        "email_unknown_domain": "Domain is not a well-known provider",
        "email_no_dns": "Domain does not resolve (no DNS record found)",
        "email_dns_ok": "Domain resolves in DNS",
        "email_advice": "Use a unique password + 2FA; check SLIK OJK if you suspect loans in your name.",
        "hp_invalid": "Not a valid Indonesian mobile number",
        "hp_operator": "Operator detected from prefix",
        "hp_unknown_operator": "Operator prefix not recognized",
        "hp_advice": "Never share OTP codes; register only with services you trust.",
        "user_invalid": "Username format is invalid",
        "user_found": "Profile page found (may be you or someone else)",
        "user_not_found": "No profile page found",
        "user_unverified": "Could not verify (network/platform blocked the check)",
        "user_advice": "Claim your username on platforms you use; enable 2FA everywhere.",
    },
    "id": {
        "email_invalid": "Format email tidak valid",
        "email_disposable": "Domain email sekali pakai/sementara",
        "email_known": "Penyedia email dikenal",
        "email_unknown_domain": "Domain bukan penyedia email dikenal",
        "email_no_dns": "Domain tidak terdaftar di DNS",
        "email_dns_ok": "Domain terdaftar di DNS",
        "email_advice": "Pakai password unik + 2FA; cek SLIK OJK kalau curiga ada pinjaman atas namamu.",
        "hp_invalid": "Bukan nomor HP Indonesia yang valid",
        "hp_operator": "Operator terdeteksi dari prefix",
        "hp_unknown_operator": "Prefix operator tidak dikenali",
        "hp_advice": "Jangan pernah bagikan kode OTP; daftar hanya di layanan tepercaya.",
        "user_invalid": "Format username tidak valid",
        "user_found": "Halaman profil ditemukan (bisa kamu atau orang lain)",
        "user_not_found": "Halaman profil tidak ditemukan",
        "user_unverified": "Tidak terverifikasi (jaringan/platform memblokir pengecekan)",
        "user_advice": "Amankan username-mu di platform yang kamu pakai; aktifkan 2FA di mana-mana.",
    },
}


@dataclass
class Finding:
    level: str  # "ok" | "warn" | "bad" | "info"
    message: str


@dataclass
class Report:
    kind: str
    target: str
    score: int
    findings: list[Finding] = field(default_factory=list)
    advice: str = ""
    details: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "kind": self.kind,
            "target": self.target,
            "score": self.score,
            "findings": [{"level": f.level, "message": f.message} for f in self.findings],
            "advice": self.advice,
            "details": self.details,
        }


def mask_email(email: str) -> str:
    if "@" not in email:
        return "***"
    local, domain = email.split("@", 1)
    shown = local[:2] if len(local) > 2 else local[:1]
    return f"{shown}***@{domain}"


def mask_phone(normalized: str) -> str:
    if len(normalized) <= 7:
        return "***"
    return normalized[:5] + "***" + normalized[-3:]


def check_email(email: str, lang: str = "en", resolver=None) -> Report:
    m = MSG.get(lang, MSG["en"])
    email = email.strip().lower()
    findings: list[Finding] = []
    score = 100
    if not EMAIL_RE.match(email):
        return Report("email", mask_email(email), 0,
                      [Finding("bad", m["email_invalid"])], m["email_advice"])
    domain = email.split("@", 1)[1]
    if domain in DISPOSABLE_DOMAINS:
        findings.append(Finding("bad", m["email_disposable"]))
        score -= 50
    elif domain in KNOWN_DOMAINS:
        findings.append(Finding("ok", m["email_known"]))
    else:
        findings.append(Finding("warn", m["email_unknown_domain"]))
        score -= 15
    resolve = resolver or (lambda d: socket.gethostbyname(d))
    try:
        resolve(domain)
        findings.append(Finding("ok", m["email_dns_ok"]))
    except Exception:  # noqa: BLE001
        findings.append(Finding("warn", m["email_no_dns"]))
        score -= 25
    return Report("email", mask_email(email), max(score, 0), findings,
                  m["email_advice"], {"domain": domain})


def normalize_phone(raw: str) -> str | None:
    digits = re.sub(r"[\s\-().]", "", raw.strip())
    if digits.startswith("+62"):
        digits = "62" + digits[3:]
    elif digits.startswith("62"):
        pass
    elif digits.startswith("0"):
        digits = "62" + digits[1:]
    else:
        return None
    if not digits.isdigit() or not (10 <= len(digits) <= 15):
        return None
    if not digits.startswith("628"):
        return None
    return "+" + digits


def check_phone(raw: str, lang: str = "en") -> Report:
    m = MSG.get(lang, MSG["en"])
    normalized = normalize_phone(raw)
    if normalized is None:
        return Report("hp", "***", 0, [Finding("bad", m["hp_invalid"])], m["hp_advice"])
    prefix = normalized[3:6]  # after +62
    operator = next((op for op, prefs in OPERATOR_PREFIXES.items() if prefix in prefs), None)
    findings: list[Finding] = []
    score = 100
    if operator:
        findings.append(Finding("ok", f"{m['hp_operator']}: {operator}"))
    else:
        findings.append(Finding("warn", m["hp_unknown_operator"]))
        score -= 20
    return Report("hp", mask_phone(normalized), score, findings, m["hp_advice"],
                  {"operator": operator, "prefix": "+62" + prefix})


def _http_status(url: str, timeout: float = 5.0) -> int | None:
    req = urllib.request.Request(url, method="HEAD",
                                 headers={"User-Agent": "jejakdata/0.1 (+own-data check)"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status
    except urllib.error.HTTPError as exc:
        return exc.code
    except Exception:  # noqa: BLE001
        return None


def check_username(username: str, lang: str = "en", fetcher=None) -> Report:
    m = MSG.get(lang, MSG["en"])
    username = username.strip().lstrip("@")
    if not USERNAME_RE.match(username):
        return Report("username", username, 0,
                      [Finding("bad", m["user_invalid"])], m["user_advice"])
    fetch = fetcher or _http_status
    results: dict[str, str] = {}
    found = 0
    for name, template in PLATFORMS:
        status = fetch(template.format(u=username))
        if status == 200:
            results[name] = "found"
            found += 1
        elif status in (404, 410):
            results[name] = "not_found"
        else:
            results[name] = "unverified"
    findings = [
        Finding("info" if state == "unverified" else "ok" if state == "not_found" else "warn",
                f"{name}: {m['user_' + state]}")
        for name, state in results.items()
    ]
    # More public profiles under one name = bigger footprint = lower score.
    score = max(100 - found * 8, 10)
    return Report("username", username, score, findings, m["user_advice"],
                  {"platforms": results, "found": found})


GUIDE = {
    "en": """If your data was misused (loans you never took, accounts you never made):
1. Check your official credit history: SLIK OJK at idebku.ojk.go.id (free, your own data).
2. Report to OJK consumer service 157 / konsumen@ojk.go.id with evidence.
3. Report illegal loan apps/content: aduankonten.id (Kominfo) and Satgas PASTI.
4. Contact each fintech/bank in writing: ask for account freeze + investigation.
5. Police report (SPKT) if there is financial loss; keep the report number.
6. Change passwords, enable 2FA, never share OTP codes or ID photos in chat.""",
    "id": """Kalau datamu disalahgunakan (pinjaman yang tidak pernah kamu ambil, akun yang tidak pernah kamu buat):
1. Cek riwayat kredit resmimu: SLIK OJK di idebku.ojk.go.id (gratis, data dirimu sendiri).
2. Lapor ke layanan konsumen OJK 157 / konsumen@ojk.go.id dengan bukti.
3. Laporkan pinjol/konten ilegal: aduankonten.id (Kominfo) dan Satgas PASTI.
4. Hubungi tiap fintech/bank secara tertulis: minta pembekuan akun + investigasi.
5. Laporan polisi (SPKT) kalau ada kerugian finansial; simpan nomor laporannya.
6. Ganti password, aktifkan 2FA, jangan pernah bagikan kode OTP atau foto KTP di chat.""",
}


# --- Skor gabungan (v0.1.1) -------------------------------------------
# Ringkasan jujur dari pemeriksaan yang SUDAH dijalankan pengguna di
# aplikasi ini. Bukan skor kredit, bukan SLIK OJK, bukan database
# pinjol/data bocor. Bobot tetap dan terbuka supaya bisa dijelaskan:
# email 40%, nomor HP 30%, username 30%. Pemeriksaan yang belum
# dijalankan TIDAK ditebak nilainya: bobot yang ada dinormalisasi
# ulang dan kelengkapannya ditampilkan apa adanya.
COMBINED_WEIGHTS = {"email": 40, "hp": 30, "username": 30}
COMBINED_LABELS = {"email": "Email", "hp": "Nomor HP", "username": "Username"}


@dataclass
class CombinedFactor:
    kind: str
    label: str
    score: int
    weight: int          # bobot asli (%)
    effective_weight: float  # bobot setelah normalisasi (%)
    contribution: float  # poin yang disumbang ke skor gabungan


@dataclass
class CombinedScore:
    score: int | None    # None bila belum ada pemeriksaan sama sekali
    category: str
    factors: list[CombinedFactor] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)
    checked: int = 0
    total: int = 3
    weakest: str | None = None


def _combined_category(score: int) -> str:
    if score >= 85:
        return "Baik"
    if score >= 65:
        return "Cukup, ada yang perlu diperhatikan"
    if score >= 40:
        return "Perlu perhatian"
    return "Banyak tanda yang perlu ditindaklanjuti"


def combined_score(reports: dict) -> CombinedScore:
    """Hitung skor gabungan 0-100 dari dict {kind: Report}.

    Hanya kind yang ada di COMBINED_WEIGHTS dan bernilai Report yang
    dihitung. Contoh: email 100, HP 100, username 92 ->
    100*40% + 100*30% + 92*30% = 97,6 -> dibulatkan 98.
    Bila baru email yang dicek, skornya = skor email (bobot 40
    dinormalisasi jadi 100%) dan missing berisi dua sisanya, supaya
    UI wajib menampilkannya sebagai hasil sementara, bukan final.
    """
    present = {k: r for k, r in (reports or {}).items()
               if k in COMBINED_WEIGHTS and r is not None}
    missing = [COMBINED_LABELS[k] for k in COMBINED_WEIGHTS if k not in present]
    if not present:
        return CombinedScore(score=None, category="Belum ada pemeriksaan",
                             missing=missing, checked=0)
    weight_sum = sum(COMBINED_WEIGHTS[k] for k in present)
    factors = []
    raw = 0.0
    for kind in COMBINED_WEIGHTS:  # urutan tetap: email, hp, username
        if kind not in present:
            continue
        report_score = max(0, min(100, int(present[kind].score)))
        effective = COMBINED_WEIGHTS[kind] * 100.0 / weight_sum
        contribution = report_score * effective / 100.0
        raw += contribution
        factors.append(CombinedFactor(
            kind=kind, label=COMBINED_LABELS[kind], score=report_score,
            weight=COMBINED_WEIGHTS[kind], effective_weight=effective,
            contribution=contribution))
    score = int(round(raw))
    weakest = min(factors, key=lambda f: f.score).label
    return CombinedScore(score=score, category=_combined_category(score),
                         factors=factors, missing=missing,
                         checked=len(present), weakest=weakest)
