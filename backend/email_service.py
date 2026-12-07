"""SMTP email sender (eudactica.com). Bilingual: uses PT or EN account based on lang."""
import os
import smtplib
import ssl
import logging
from html import escape as _html_escape
from email.message import EmailMessage
from email.utils import formatdate, make_msgid, parseaddr

logger = logging.getLogger(__name__)


def _instructions_to_html(text: str) -> str:
    """Render user-authored payment instructions as safe HTML, preserving the
    paragraph structure the admin typed in the textarea (blank line → new <p>,
    single newline → <br>)."""
    if not text:
        return ""
    norm = str(text).replace("\r\n", "\n").replace("\r", "\n")
    paragraphs = [p for p in (part.strip("\n") for part in norm.split("\n\n")) if p.strip()]
    if not paragraphs:
        return ""
    blocks = []
    for p in paragraphs:
        safe = _html_escape(p).replace("\n", "<br>")
        blocks.append(
            f'<p style="margin:0 0 8px;font-size:13px;color:#555;line-height:1.55">{safe}</p>'
        )
    return (
        '<div style="margin:12px 0 0" data-pm="instructions">'
        + "".join(blocks)
        + '</div>'
    )


def _resolve_smtp(lang: str, config: dict = None) -> dict:
    """Resolve SMTP settings: DB config (admin) takes precedence, env vars are the fallback."""
    config = config or {}
    lang = (lang or "pt").lower()
    host = (config.get("host") or os.environ.get("SMTP_HOST", "")).strip()
    port = int(config.get("port") or os.environ.get("SMTP_PORT", "465") or 465)
    if config.get("use_ssl") is not None:
        use_ssl = bool(config.get("use_ssl"))
    else:
        use_ssl = os.environ.get("SMTP_USE_SSL", "false").lower() == "true"
    if lang == "en":
        user = config.get("en_user") or os.environ.get("SMTP_EN_USER", "")
        password = config.get("en_pass") or os.environ.get("SMTP_EN_PASS", "")
        sender = config.get("en_from") or os.environ.get("SMTP_EN_FROM", "")
    else:
        user = config.get("pt_user") or os.environ.get("SMTP_PT_USER", "")
        password = config.get("pt_pass") or os.environ.get("SMTP_PT_PASS", "")
        sender = config.get("pt_from") or os.environ.get("SMTP_PT_FROM", "")
    return {"host": host, "port": port, "use_ssl": use_ssl,
            "user": user, "password": password, "from": sender}


def _resolve_sender(lang: str, config: dict = None) -> str:
    """Resolve the From string (e.g. 'Name <addr@dom>') for the given language."""
    config = config or {}
    lang = (lang or "pt").lower()
    if lang == "en":
        return config.get("en_from") or os.environ.get("SMTP_EN_FROM", "") or config.get("en_user") or os.environ.get("SMTP_EN_USER", "")
    return config.get("pt_from") or os.environ.get("SMTP_PT_FROM", "") or config.get("pt_user") or os.environ.get("SMTP_PT_USER", "")


def branded_sender(raw: str, lang: str = "pt") -> str:
    """Make the From display name follow the site name (Admin → Dashboard).

    'NATALMÁTICO <a@b>'  -> '<site name> <a@b>' (default brand spellings swapped)
    'a@b' (no name)      -> '<site name> <a@b>'
    A custom display name typed in Admin → Emails is kept as-is.
    """
    import brand as _brand
    email, name = _parse_from(raw)
    if not email:
        return raw or ""
    name = _brand.apply(name, lang) if name else _brand.brand(lang)
    if any(ch in name for ch in ',;:"()<>@[]'):
        name = '"' + name.replace('"', "'") + '"'
    return f"{name} <{email}>"


def _parse_from(raw: str) -> tuple:
    """Parse 'Display Name <email@dom>' into (email, name). Returns (email, name|None)."""
    raw = (raw or "").strip()
    if "<" in raw and ">" in raw:
        name = raw[:raw.index("<")].strip().strip('"')
        email = raw[raw.index("<") + 1:raw.index(">")].strip()
        return (email, name or None)
    return (raw, None)


def _send_via_sendgrid(to: str, subject: str, body_html: str, body_text: str, lang: str,
                       cc: str, attachments: list, config: dict) -> tuple:
    """Send an email through the SendGrid API. Returns (ok: bool, error: Optional[str])."""
    import base64
    from sendgrid import SendGridAPIClient
    from sendgrid.helpers.mail import (Mail, Email, To, Cc, Content, Attachment,
                                       FileContent, FileName, FileType, Disposition)

    api_key = (config.get("sendgrid_api_key") or os.environ.get("SENDGRID_API_KEY", "")).strip()
    raw_from = branded_sender(_resolve_sender(lang, config), lang)
    from_email, from_name = _parse_from(raw_from)

    if not (api_key and from_email):
        logger.error("SendGrid not configured for lang=%s", lang)
        return (False, f"SendGrid não configurado (lang={lang})")

    message = Mail(
        from_email=Email(from_email, from_name) if from_name else Email(from_email),
        to_emails=To(to),
        subject=subject,
    )
    message.add_content(Content("text/plain", body_text or "Por favor, use um cliente HTML."))
    message.add_content(Content("text/html", body_html))
    if cc:
        message.add_cc(Cc(cc))

    for att in (attachments or []):
        filename, content = att[0], att[1]
        maintype = att[2] if len(att) > 2 else "application"
        subtype = att[3] if len(att) > 3 else "pdf"
        try:
            encoded = base64.b64encode(content).decode()
            a = Attachment(
                FileContent(encoded),
                FileName(filename),
                FileType(f"{maintype}/{subtype}"),
                Disposition("attachment"),
            )
            message.add_attachment(a)
        except Exception as e:
            logger.error("Failed to attach %s via SendGrid: %s", filename, e)

    try:
        region = (config.get("sendgrid_region") or os.environ.get("SENDGRID_REGION", "global")).lower()
        host = "https://api.eu.sendgrid.com" if region == "eu" else "https://api.sendgrid.com"
        sg = SendGridAPIClient(api_key, host=host)
        resp = sg.send(message)
        if 200 <= resp.status_code < 300:
            logger.info("SendGrid email sent to %s (cc=%s, lang=%s, status=%s)", to, cc, lang, resp.status_code)
            return (True, None)
        return (False, f"SendGrid status {resp.status_code}")
    except Exception as e:
        # Surface the actual SendGrid error body (e.g. "IP Address is not whitelisted").
        detail = ""
        body = getattr(e, "body", None)
        if body:
            try:
                raw = body.decode() if isinstance(body, (bytes, bytearray)) else str(body)
                import json as _json
                parsed = _json.loads(raw)
                errs = parsed.get("errors") if isinstance(parsed, dict) else None
                if errs:
                    detail = "; ".join(x.get("message", "") for x in errs if x.get("message"))
                else:
                    detail = raw
            except Exception:
                detail = str(body)
        msg = f"{e}" + (f" — {detail}" if detail else "")
        logger.error("SendGrid send failed: %s", msg)
        return (False, msg)


def send_email(to: str, subject: str, body_html: str, body_text: str = "", lang: str = "pt", cc: str = "", attachments: list = None, config: dict = None) -> tuple:
    """Send an email via the configured provider (SMTP or SendGrid). Returns (ok: bool, error: Optional[str])."""
    config = config or {}
    provider = (config.get("provider") or os.environ.get("EMAIL_PROVIDER", "smtp")).lower()
    if provider == "sendgrid":
        return _send_via_sendgrid(to, subject, body_html, body_text, lang, cc, attachments, config)

    s_cfg = _resolve_smtp(lang, config)
    host, port, use_ssl = s_cfg["host"], s_cfg["port"], s_cfg["use_ssl"]
    user, password, sender = s_cfg["user"], s_cfg["password"], s_cfg["from"]

    if not (host and user and password):
        logger.error("SMTP not configured for lang=%s", lang)
        return (False, f"SMTP não configurado (lang={lang})")

    msg = EmailMessage()
    msg["From"] = branded_sender(sender or user, lang)
    msg["To"] = to
    if cc:
        msg["Cc"] = cc
    msg["Subject"] = subject
    msg.set_content(body_text or "Por favor, use um cliente HTML.")
    msg.add_alternative(body_html, subtype="html")

    for att in (attachments or []):
        filename, content = att[0], att[1]
        maintype = att[2] if len(att) > 2 else "application"
        subtype = att[3] if len(att) > 3 else "pdf"
        try:
            msg.add_attachment(content, maintype=maintype, subtype=subtype, filename=filename)
        except Exception as e:
            logger.error("Failed to attach %s: %s", filename, e)

    # Required RFC 5322 headers for a stable, DKIM-friendly message. Setting them here
    # (before hand-off to the relay) prevents the outbound MTA from injecting a Date /
    # Message-ID after signing, which is a common cause of DKIM=Fail. The Message-ID
    # domain is aligned with the From domain (eudactica.com).
    from_addr = parseaddr(str(msg["From"]))[1] or (user or "")
    from_domain = from_addr.split("@")[-1].strip() if "@" in from_addr else "eudactica.com"
    if not msg["Date"]:
        msg["Date"] = formatdate(localtime=True)
    if not msg["Message-ID"]:
        msg["Message-ID"] = make_msgid(domain=from_domain)

    recipients = [to] + ([cc] if cc else [])
    try:
        if use_ssl:
            ctx = ssl.create_default_context()
            with smtplib.SMTP_SSL(host, port, context=ctx, timeout=20) as s:
                s.login(user, password)
                s.send_message(msg, to_addrs=recipients)
        else:
            with smtplib.SMTP(host, port, timeout=20) as s:
                s.starttls(context=ssl.create_default_context())
                s.login(user, password)
                s.send_message(msg, to_addrs=recipients)
        logger.info("Email sent to %s (cc=%s, lang=%s)", to, cc, lang)
        return (True, None)
    except Exception as e:
        logger.error("SMTP send failed: %s", e)
        return (False, str(e))


def credential_email_html(lang: str, username: str, password: str, quiz_name: str, site_url: str, tmpl: dict = None) -> tuple[str, str, str]:
    if tmpl and (tmpl.get("subject") or tmpl.get("body")):
        from email_templates_defs import render_subject, render_text, render_html, brand_for
        brand = brand_for(lang)
        user_lbl = "Username" if lang == "en" else "Utilizador"
        pass_lbl = "Password" if lang == "en" else "Palavra-passe"
        scalars = {"username": username, "password": password, "quiz_name": quiz_name, "site_url": site_url}
        box_html = (
            f'<div style="background:#0B1D3A;color:#FFD93D;padding:18px;border-radius:12px;margin:6px 0">'
            f'<p style="margin:0"><b>{user_lbl}:</b> {_html_escape(username)}</p>'
            f'<p style="margin:6px 0 0"><b>{pass_lbl}:</b> {_html_escape(password)}</p></div>'
        )
        box_text = f"{user_lbl}: {username}\n{pass_lbl}: {password}"
        subject = render_subject(tmpl.get("subject", ""), scalars)
        html = render_html(tmpl.get("body", ""), scalars, {"credentials_box": box_html}, brand)
        text = render_text(tmpl.get("body", ""), scalars, {"credentials_box": box_text})
        return subject, html, text
    if lang == "en":
        subject = f"Your X-MATHS Challenge credential — {quiz_name}"
        html = f"""
        <div style="font-family:Arial,sans-serif;max-width:560px;margin:auto;background:#FDFBF7;padding:28px;border-radius:18px;color:#0B1D3A">
          <h2 style="color:#FF6B6B;margin:0 0 8px">X-MATHS Challenge</h2>
          <p>Hello! Here is your access credential for the contest <b>{quiz_name}</b>:</p>
          <div style="background:#0B1D3A;color:#FFD93D;padding:18px;border-radius:12px;margin:14px 0">
            <p style="margin:0"><b>Username:</b> {username}</p>
            <p style="margin:6px 0 0"><b>Password:</b> {password}</p>
          </div>
          <p>Open <a href="{site_url}">{site_url}</a> and click "I'm a student and want to compete".</p>
          <p style="color:#888;font-size:13px">Good luck and have fun! 🎄</p>
        </div>
        """
        text = f"X-MATHS Challenge — Quiz: {quiz_name}\nUsername: {username}\nPassword: {password}\nGo to: {site_url}"
    else:
        subject = f"A tua credencial NATALMÁTICO — {quiz_name}"
        html = f"""
        <div style="font-family:Arial,sans-serif;max-width:560px;margin:auto;background:#FDFBF7;padding:28px;border-radius:18px;color:#0B1D3A">
          <h2 style="color:#FF6B6B;margin:0 0 8px">NATALMÁTICO</h2>
          <p>Olá! Aqui está a tua credencial de acesso para o concurso <b>{quiz_name}</b>:</p>
          <div style="background:#0B1D3A;color:#FFD93D;padding:18px;border-radius:12px;margin:14px 0">
            <p style="margin:0"><b>Utilizador:</b> {username}</p>
            <p style="margin:6px 0 0"><b>Palavra-passe:</b> {password}</p>
          </div>
          <p>Vai a <a href="{site_url}">{site_url}</a> e escolhe "Sou aluno e quero participar".</p>
          <p style="color:#888;font-size:13px">Boa sorte e diverte-te! 🎄</p>
        </div>
        """
        text = f"NATALMÁTICO — Quiz: {quiz_name}\nUtilizador: {username}\nPalavra-passe: {password}\nLink: {site_url}"
    return subject, html, text


def class_credentials_email_html(lang: str, teacher_name: str, class_name: str, quiz_name: str, site_url: str, creds: list, code: str = "", tmpl: dict = None) -> tuple[str, str, str]:
    """Email to a teacher with the full list of generated student credentials for their class."""
    rows_html = "".join(
        f'<tr><td style="padding:8px 12px;border-bottom:1px solid #eee;font-family:monospace">{i+1}</td>'
        f'<td style="padding:8px 12px;border-bottom:1px solid #eee;font-family:monospace"><b>{c["username"]}</b></td>'
        f'<td style="padding:8px 12px;border-bottom:1px solid #eee;font-family:monospace"><b>{c["password"]}</b></td></tr>'
        for i, c in enumerate(creds)
    )
    rows_text = "\n".join(f'{i+1}. {c["username"]} / {c["password"]}' for i, c in enumerate(creds))
    code_suffix = f" [{code}]" if code else ""
    if tmpl and (tmpl.get("subject") or tmpl.get("body")):
        from email_templates_defs import render_subject, render_text, render_html, brand_for
        brand = brand_for(lang)
        user_lbl = "Username" if lang == "en" else "Utilizador"
        pass_lbl = "Password" if lang == "en" else "Palavra-passe"
        scalars = {"teacher_name": teacher_name, "class_name": class_name, "quiz_name": quiz_name,
                   "code": code, "site_url": site_url}
        table_html = (
            '<table style="width:100%;border-collapse:collapse;background:#fff;border-radius:12px;overflow:hidden;margin:6px 0">'
            f'<thead><tr style="background:#0B1D3A;color:#FFD93D"><th style="padding:8px 12px;text-align:left">#</th>'
            f'<th style="padding:8px 12px;text-align:left">{user_lbl}</th>'
            f'<th style="padding:8px 12px;text-align:left">{pass_lbl}</th></tr></thead>'
            f'<tbody>{rows_html}</tbody></table>'
        )
        subject = render_subject(tmpl.get("subject", ""), scalars)
        html = render_html(tmpl.get("body", ""), scalars, {"credentials_table": table_html}, brand)
        text = render_text(tmpl.get("body", ""), scalars, {"credentials_table": rows_text})
        return subject, html, text
    if lang == "en":
        subject = f"X-MATHS Challenge — credentials for class {class_name} ({quiz_name}){code_suffix}"
        html = f"""
        <div style="font-family:Arial,sans-serif;max-width:640px;margin:auto;background:#FDFBF7;padding:28px;border-radius:18px;color:#0B1D3A">
          <h2 style="color:#FF6B6B;margin:0 0 8px">X-MATHS Challenge</h2>
          {f'<p style="margin:0 0 4px;color:#888;font-size:13px">Enrollment code: <b>{code}</b></p>' if code else ''}
          <p>Hello {teacher_name}, here are the access credentials for your class <b>{class_name}</b> in the contest <b>{quiz_name}</b>:</p>
          <table style="width:100%;border-collapse:collapse;background:#fff;border-radius:12px;overflow:hidden;margin:14px 0">
            <thead><tr style="background:#0B1D3A;color:#FFD93D"><th style="padding:8px 12px;text-align:left">#</th><th style="padding:8px 12px;text-align:left">Username</th><th style="padding:8px 12px;text-align:left">Password</th></tr></thead>
            <tbody>{rows_html}</tbody>
          </table>
          <p>Each student opens <a href="{site_url}">{site_url}</a> and chooses "I'm a student and want to compete".</p>
          <p style="color:#888;font-size:13px">Good luck and have fun! 🎄</p>
        </div>
        """
        text = f"X-MATHS Challenge — Class {class_name} — {quiz_name}{code_suffix}\n{rows_text}\nGo to: {site_url}"
    else:
        subject = f"NATALMÁTICO — credenciais da turma {class_name} ({quiz_name}){code_suffix}"
        html = f"""
        <div style="font-family:Arial,sans-serif;max-width:640px;margin:auto;background:#FDFBF7;padding:28px;border-radius:18px;color:#0B1D3A">
          <h2 style="color:#FF6B6B;margin:0 0 8px">NATALMÁTICO</h2>
          {f'<p style="margin:0 0 4px;color:#888;font-size:13px">Código de inscrição: <b>{code}</b></p>' if code else ''}
          <p>Olá {teacher_name}, aqui estão as credenciais de acesso da sua turma <b>{class_name}</b> para o concurso <b>{quiz_name}</b>:</p>
          <table style="width:100%;border-collapse:collapse;background:#fff;border-radius:12px;overflow:hidden;margin:14px 0">
            <thead><tr style="background:#0B1D3A;color:#FFD93D"><th style="padding:8px 12px;text-align:left">#</th><th style="padding:8px 12px;text-align:left">Utilizador</th><th style="padding:8px 12px;text-align:left">Palavra-passe</th></tr></thead>
            <tbody>{rows_html}</tbody>
          </table>
          <p>Cada aluno acede a <a href="{site_url}">{site_url}</a> e escolhe "Sou aluno e quero participar".</p>
          <p style="color:#888;font-size:13px">Boa sorte e diverte-te! 🎄</p>
        </div>
        """
        text = f"NATALMÁTICO — Turma {class_name} — {quiz_name}{code_suffix}\n{rows_text}\nLink: {site_url}"
    return subject, html, text


def enrollment_confirmation_email_html(lang: str, teacher_name: str, class_name: str, quiz_name: str, code: str, num_students: int, site_url: str, price: float = 0, currency: str = "eur", payment_instructions: str = "", payment_url: str = "", tmpl: dict = None) -> tuple[str, str, str]:
    """Confirmation email sent automatically right after a class enrollment is submitted."""
    cur = (currency or "eur").lower()
    cur_label = {"eur": "EUR", "brl": "BRL", "gbp": "GBP", "usd": "USD"}.get(cur, cur.upper())
    total = (price or 0) * num_students
    has_price = (price or 0) > 0
    pay_html = ""
    pay_text = ""
    if has_price:
        amount_str = f"{total:.2f} {cur_label}"
        unit_price_str = f"{price:.2f} {cur_label}"
        label = "Amount to pay" if lang == "en" else "Valor a pagar"
        unit = "student(s)" if lang == "en" else "aluno(s)"
        per_lbl = "per student" if lang == "en" else "por aluno"
        methods_lbl = "Payment methods available" if lang == "en" else "Métodos de pagamento disponíveis"
        # Payment-method logo set per currency. We render each as a locally-hosted PNG
        # (served from the frontend's /payment-logos/) wrapped in a white pill so the
        # badges stay visible against any email background. The "alt" text works as a
        # universal fallback when a client blocks remote images.
        LOGO_BASE = (site_url or "").rstrip("/") + "/payment-logos"
        def _img(name: str, alt: str) -> str:
            return (
                f'<span style="display:inline-block;background:#fff;border:1px solid #e5e7eb;'
                f'border-radius:8px;padding:6px 10px;margin:4px 6px 0 0;vertical-align:middle;'
                f'line-height:0">'
                f'<img src="{LOGO_BASE}/{name}.png" alt="{alt}" height="22" '
                f'style="height:22px;width:auto;max-width:120px;display:inline-block;border:0;'
                f'vertical-align:middle" />'
                f'</span>'
            )
        def _txt(label_text: str, bg: str = "#0B1D3A", fg: str = "#FFFFFF") -> str:
            return (
                f'<span style="display:inline-block;background:{bg};color:{fg};'
                f'border-radius:8px;padding:7px 12px;margin:4px 6px 0 0;vertical-align:middle;'
                f'font-weight:bold;font-size:12px;line-height:1;letter-spacing:0.3px">'
                f'{label_text}</span>'
            )
        if cur == "eur":
            methods_html_parts = [
                _img("visa", "Visa"),
                _img("mastercard", "Mastercard"),
                _img("mbway", "MB WAY"),
                _img("multibanco", "Multibanco"),
                _img("paypal", "PayPal"),
                _img("applepay", "Apple Pay"),
                _img("googlepay", "Google Pay"),
                _txt("Link"),
                _txt("Bank transfer" if lang == "en" else "Transferência"),
            ]
            methods = ["Visa", "Mastercard", "MB WAY", "Multibanco", "PayPal", "Apple Pay",
                       "Google Pay", "Link", ("Bank transfer" if lang == "en" else "Transferência bancária")]
        elif cur == "brl":
            methods_html_parts = [
                _img("visa", "Visa"),
                _img("mastercard", "Mastercard"),
                _img("pix", "PIX"),
                _img("paypal", "PayPal"),
                _img("applepay", "Apple Pay"),
                _img("googlepay", "Google Pay"),
                _txt("Link"),
            ]
            methods = ["Visa", "Mastercard", "PIX", "PayPal", "Apple Pay", "Google Pay", "Link"]
        else:
            methods_html_parts = [
                _img("visa", "Visa"),
                _img("mastercard", "Mastercard"),
                _img("paypal", "PayPal"),
                _img("applepay", "Apple Pay"),
                _img("googlepay", "Google Pay"),
                _txt("Link"),
                _txt("Bank transfer" if lang == "en" else "Transferência"),
            ]
            methods = ["Visa", "Mastercard", "PayPal", "Apple Pay", "Google Pay", "Link",
                       ("Bank transfer" if lang == "en" else "Transferência bancária")]
        methods_html = "".join(methods_html_parts)
        pay_html = (
            f'<div style="background:#FFF6E5;border:1px solid #FFD93D;padding:16px;border-radius:12px;margin:14px 0">'
            f'<p style="margin:0"><b>{label}:</b> {amount_str} ({num_students} {unit} × {unit_price_str} {per_lbl})</p>'
            f'<p style="margin:12px 0 4px"><b>{methods_lbl}:</b></p>'
            f'<div style="margin:0;line-height:1.6">{methods_html}</div>'
        )
        pay_text = (
            f"{label}: {amount_str} ({num_students} {unit} x {unit_price_str} {per_lbl})\n"
            f"{methods_lbl}: {', '.join(methods)}\n"
        )
        if payment_url:
            btn_lbl = "Pay online now" if lang == "en" else "Pagar agora online"
            pay_html += (
                f'<p style="margin:14px 0 0"><a href="{payment_url}" '
                f'style="display:inline-block;background:#FF6B6B;color:#fff;text-decoration:none;'
                f'padding:11px 22px;border-radius:999px;font-weight:bold">{btn_lbl}</a></p>'
            )
            pay_text += f"{btn_lbl}: {payment_url}\n"
        if payment_instructions:
            pay_html += _instructions_to_html(payment_instructions)
            pay_text += payment_instructions + "\n"
        pay_html += "</div>"
    if tmpl and (tmpl.get("subject") or tmpl.get("body")):
        from email_templates_defs import render_subject, render_text, render_html, brand_for
        brand = brand_for(lang)
        label = "Amount to pay" if lang == "en" else "Valor a pagar"
        unit = "student(s)" if lang == "en" else "aluno(s)"
        per_lbl = "per student" if lang == "en" else "por aluno"
        amount_str = ""
        if has_price:
            amount_str = f"{label}: {total:.2f} {cur_label} ({num_students} {unit} × {price:.2f} {cur_label} {per_lbl})"
        if cur == "eur":
            methods_str = "Visa / Mastercard, MB WAY, Multibanco, PayPal, " + ("Bank transfer" if lang == "en" else "Transferência bancária")
        elif cur == "brl":
            methods_str = "Visa / Mastercard, PayPal, PIX"
        else:
            methods_str = "Visa / Mastercard, PayPal, " + ("Bank transfer" if lang == "en" else "Transferência bancária")
        btn_lbl = "Pay online now" if lang == "en" else "Pagar agora online"
        btn_html = (
            f'<a href="{payment_url}" style="display:inline-block;background:#FF6B6B;color:#fff;'
            f'text-decoration:none;padding:11px 22px;border-radius:999px;font-weight:bold">{btn_lbl}</a>'
        ) if payment_url else ""
        btn_text = f"{btn_lbl}: {payment_url}" if payment_url else ""
        scalars = {"teacher_name": teacher_name, "class_name": class_name, "quiz_name": quiz_name,
                   "code": code, "num_students": num_students, "site_url": site_url,
                   "amount": amount_str, "payment_methods": (methods_str if has_price else ""),
                   "payment_instructions": payment_instructions or ""}
        subject = render_subject(tmpl.get("subject", ""), scalars)
        html = render_html(tmpl.get("body", ""), scalars,
                           {"payment_button": btn_html,
                            "payment_instructions": _instructions_to_html(payment_instructions)}, brand)
        text = render_text(tmpl.get("body", ""), scalars, {"payment_button": btn_text})
        return subject, html, text
    if lang == "en":
        subject = f"Enrollment confirmation {code} — X-MATHS Challenge"
        html = f"""
        <div style="font-family:Arial,sans-serif;max-width:560px;margin:auto;background:#FDFBF7;padding:28px;border-radius:18px;color:#0B1D3A">
          <h2 style="color:#FF6B6B;margin:0 0 8px">X-MATHS Challenge</h2>
          <p>Hello {teacher_name}, we received the enrollment of your class <b>{class_name}</b> for the contest <b>{quiz_name}</b>.</p>
          <div style="background:#0B1D3A;color:#FFD93D;padding:18px;border-radius:12px;margin:14px 0">
            <p style="margin:0"><b>Enrollment code:</b> {code}</p>
            <p style="margin:6px 0 0"><b>Number of students:</b> {num_students}</p>
          </div>
          {pay_html}
          <p>After we confirm your payment, you will receive a second email with all the students' access credentials.</p>
          <p style="color:#888;font-size:13px">Thank you! 🎄</p>
        </div>
        """
        text = f"X-MATHS Challenge — Enrollment {code}\nClass: {class_name} | Contest: {quiz_name} | Students: {num_students}\n{pay_text}You will receive the credentials after payment confirmation."
    else:
        subject = f"Confirmação de inscrição {code} — NATALMÁTICO"
        html = f"""
        <div style="font-family:Arial,sans-serif;max-width:560px;margin:auto;background:#FDFBF7;padding:28px;border-radius:18px;color:#0B1D3A">
          <h2 style="color:#FF6B6B;margin:0 0 8px">NATALMÁTICO</h2>
          <p>Olá {teacher_name}, recebemos a inscrição da sua turma <b>{class_name}</b> para o concurso <b>{quiz_name}</b>.</p>
          <div style="background:#0B1D3A;color:#FFD93D;padding:18px;border-radius:12px;margin:14px 0">
            <p style="margin:0"><b>Código de inscrição:</b> {code}</p>
            <p style="margin:6px 0 0"><b>Número de alunos:</b> {num_students}</p>
          </div>
          {pay_html}
          <p>Após a confirmação do pagamento, receberá um segundo email com todas as credenciais de acesso dos alunos.</p>
          <p style="color:#888;font-size:13px">Obrigado! 🎄</p>
        </div>
        """
        text = f"NATALMÁTICO — Inscrição {code}\nTurma: {class_name} | Concurso: {quiz_name} | Alunos: {num_students}\n{pay_text}Receberá as credenciais após a confirmação do pagamento."
    return subject, html, text
