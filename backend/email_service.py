"""SMTP email sender (eudactica.com). Bilingual: uses PT or EN account based on lang."""
import os
import smtplib
import ssl
import logging
from email.message import EmailMessage

logger = logging.getLogger(__name__)


def _config(lang: str) -> dict:
    lang = (lang or "pt").lower()
    if lang == "en":
        return {
            "user": os.environ.get("SMTP_EN_USER", ""),
            "password": os.environ.get("SMTP_EN_PASS", ""),
            "from": os.environ.get("SMTP_EN_FROM", ""),
        }
    return {
        "user": os.environ.get("SMTP_PT_USER", ""),
        "password": os.environ.get("SMTP_PT_PASS", ""),
        "from": os.environ.get("SMTP_PT_FROM", ""),
    }


def send_email(to: str, subject: str, body_html: str, body_text: str = "", lang: str = "pt") -> bool:
    cfg = _config(lang)
    host = os.environ.get("SMTP_HOST", "")
    port = int(os.environ.get("SMTP_PORT", "465"))
    use_ssl = os.environ.get("SMTP_USE_SSL", "true").lower() == "true"

    if not (host and cfg["user"] and cfg["password"]):
        logger.error("SMTP not configured for lang=%s", lang)
        return False

    msg = EmailMessage()
    msg["From"] = cfg["from"] or cfg["user"]
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(body_text or "Por favor, use um cliente HTML.")
    msg.add_alternative(body_html, subtype="html")

    try:
        if use_ssl:
            ctx = ssl.create_default_context()
            with smtplib.SMTP_SSL(host, port, context=ctx, timeout=20) as s:
                s.login(cfg["user"], cfg["password"])
                s.send_message(msg)
        else:
            with smtplib.SMTP(host, port, timeout=20) as s:
                s.starttls(context=ssl.create_default_context())
                s.login(cfg["user"], cfg["password"])
                s.send_message(msg)
        logger.info("Email sent to %s (lang=%s)", to, lang)
        return True
    except Exception as e:
        logger.error("SMTP send failed: %s", e)
        return False


def credential_email_html(lang: str, username: str, password: str, quiz_name: str, site_url: str) -> tuple[str, str, str]:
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


def class_credentials_email_html(lang: str, teacher_name: str, class_name: str, quiz_name: str, site_url: str, creds: list) -> tuple[str, str, str]:
    """Email to a teacher with the full list of generated student credentials for their class."""
    rows_html = "".join(
        f'<tr><td style="padding:8px 12px;border-bottom:1px solid #eee;font-family:monospace">{i+1}</td>'
        f'<td style="padding:8px 12px;border-bottom:1px solid #eee;font-family:monospace"><b>{c["username"]}</b></td>'
        f'<td style="padding:8px 12px;border-bottom:1px solid #eee;font-family:monospace"><b>{c["password"]}</b></td></tr>'
        for i, c in enumerate(creds)
    )
    rows_text = "\n".join(f'{i+1}. {c["username"]} / {c["password"]}' for i, c in enumerate(creds))
    if lang == "en":
        subject = f"X-MATHS Challenge — credentials for class {class_name} ({quiz_name})"
        html = f"""
        <div style="font-family:Arial,sans-serif;max-width:640px;margin:auto;background:#FDFBF7;padding:28px;border-radius:18px;color:#0B1D3A">
          <h2 style="color:#FF6B6B;margin:0 0 8px">X-MATHS Challenge</h2>
          <p>Hello {teacher_name}, here are the access credentials for your class <b>{class_name}</b> in the contest <b>{quiz_name}</b>:</p>
          <table style="width:100%;border-collapse:collapse;background:#fff;border-radius:12px;overflow:hidden;margin:14px 0">
            <thead><tr style="background:#0B1D3A;color:#FFD93D"><th style="padding:8px 12px;text-align:left">#</th><th style="padding:8px 12px;text-align:left">Username</th><th style="padding:8px 12px;text-align:left">Password</th></tr></thead>
            <tbody>{rows_html}</tbody>
          </table>
          <p>Each student opens <a href="{site_url}">{site_url}</a> and chooses "I'm a student and want to compete".</p>
          <p style="color:#888;font-size:13px">Good luck and have fun! 🎄</p>
        </div>
        """
        text = f"X-MATHS Challenge — Class {class_name} — {quiz_name}\n{rows_text}\nGo to: {site_url}"
    else:
        subject = f"NATALMÁTICO — credenciais da turma {class_name} ({quiz_name})"
        html = f"""
        <div style="font-family:Arial,sans-serif;max-width:640px;margin:auto;background:#FDFBF7;padding:28px;border-radius:18px;color:#0B1D3A">
          <h2 style="color:#FF6B6B;margin:0 0 8px">NATALMÁTICO</h2>
          <p>Olá {teacher_name}, aqui estão as credenciais de acesso da sua turma <b>{class_name}</b> para o concurso <b>{quiz_name}</b>:</p>
          <table style="width:100%;border-collapse:collapse;background:#fff;border-radius:12px;overflow:hidden;margin:14px 0">
            <thead><tr style="background:#0B1D3A;color:#FFD93D"><th style="padding:8px 12px;text-align:left">#</th><th style="padding:8px 12px;text-align:left">Utilizador</th><th style="padding:8px 12px;text-align:left">Palavra-passe</th></tr></thead>
            <tbody>{rows_html}</tbody>
          </table>
          <p>Cada aluno acede a <a href="{site_url}">{site_url}</a> e escolhe "Sou aluno e quero participar".</p>
          <p style="color:#888;font-size:13px">Boa sorte e diverte-te! 🎄</p>
        </div>
        """
        text = f"NATALMÁTICO — Turma {class_name} — {quiz_name}\n{rows_text}\nLink: {site_url}"
    return subject, html, text
