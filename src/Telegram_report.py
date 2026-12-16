"""Rapport quotidien envoyé sur Telegram (conversation privée avec ton bot)."""
import html

import requests

from src import config


def send(text):
    """Envoie le texte. Sans token : l'affiche dans le journal. Renvoie True/False."""
    missing = [n for n, v in (("TELEGRAM_BOT_TOKEN", config.TELEGRAM_BOT_TOKEN),
                              ("TELEGRAM_CHAT_ID", config.TELEGRAM_CHAT_ID)) if not v]
    if missing:
        print(f"[telegram] secret(s) vide(s) ou absent(s) : {', '.join(missing)} ; rapport affiché ici :\n" + text)
        return False
    url = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/sendMessage"
    ok = True
    for i in range(0, len(text), 3800):
        try:
            r = requests.post(
                url,
                json={
                    "chat_id": config.TELEGRAM_CHAT_ID,
                    "text": text[i : i + 3800],
                    "parse_mode": "HTML",
                    "disable_web_page_preview": True,
                },
                timeout=30,
            )
            if r.status_code != 200:
                try:
                    reason = r.json().get("description", "")
                except ValueError:
                    reason = ""
                print(f"[telegram] ÉCHEC {r.status_code} : {reason}")
                ok = False
        except requests.RequestException as exc:
            print(f"[telegram] erreur réseau ({type(exc).__name__}).")
            ok = False
    return ok


def build_report(stats):
    """stats : dict produit par pipeline.run()."""
    esc = html.escape
    mode = "تجريبي (لم يُنشر شيء)" if stats["dry_run"] else "فعلي"
    lines = [
        f"<b>تقرير الشركة — {esc(stats['date'])}</b>",
        f"الوضع: {mode}",
        f"المرشحون المتاحون: {stats['available']} (آخر قراءة للملف: {esc(stats['refreshed'])})",
        f"المنتجات المختارة اليوم: {len(stats['pins'])}",
        f"نجح: {stats['ok']} | فشل: {stats['failed']}",
    ]
    if stats.get("rejected"):
        lines.append(f"استبعد الذكاء الاصطناعي {stats['rejected']} منتج(ات) خارج مجال المنزل")
    for pin in stats["pins"]:
        status = "✅" if pin["ok"] else "❌"
        if pin.get("text_source") == "gemini":
            origin = "نص: ذكاء اصطناعي"
        else:
            origin = f"نص: قالب (سبب: {pin.get('ai_error') or 'غير معروف'})"
        lines.append(f"{status} {esc(pin['title'])} — {esc(pin['subid'])}\n    {esc(origin)}")
    for err in stats["errors"]:
        lines.append(f"⚠️ {esc(err)}")
    return "\n".join(lines)
