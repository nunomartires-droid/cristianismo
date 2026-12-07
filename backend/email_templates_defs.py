"""Editable email templates (simple text + variables).

Three editable email types, each with PT/EN subject + body:
  - enrollment_confirmation : sent right after a class enrollment is submitted
  - credential_single       : single student access credential
  - class_credentials       : full class credentials list (table)

Bodies are plain text written by the admin. They support {variables}. A few
"special" variables expand to rich blocks (a credentials table/box or a pay
button) — they render as HTML in the HTML version and as plain text in the
text version.
"""
import html as _html
import os

TEMPLATE_KEYS = ["enrollment_confirmation", "credential_single", "class_credentials", "second_life_retake"]

# Human-friendly labels + the variables available for each template (for the admin UI).
TEMPLATE_META = {
    "enrollment_confirmation": {
        "label_pt": "Confirmação de inscrição",
        "label_en": "Enrollment confirmation",
        "variables": [
            "{teacher_name}", "{class_name}", "{quiz_name}", "{code}",
            "{num_students}", "{amount}", "{payment_methods}",
            "{payment_button}", "{payment_instructions}", "{site_url}",
        ],
    },
    "credential_single": {
        "label_pt": "Credencial individual",
        "label_en": "Single credential",
        "variables": ["{username}", "{password}", "{quiz_name}", "{credentials_box}", "{site_url}"],
    },
    "class_credentials": {
        "label_pt": "Credenciais da turma (lista)",
        "label_en": "Class credentials (list)",
        "variables": ["{teacher_name}", "{class_name}", "{quiz_name}", "{code}", "{credentials_table}", "{site_url}"],
    },
    "second_life_retake": {
        "label_pt": "Segunda Vida (repetição da prova)",
        "label_en": "Second life (test retake)",
        "variables": ["{students_list}", "{quiz_name}", "{site_url}"],
    },
}

DEFAULTS = {
    "enrollment_confirmation": {
        # CC copy of every enrollment confirmation (editable in Admin → Emails).
        "cc": os.environ.get("ENROLLMENT_CC_EMAIL", "natalmatico@eudactica.com"),
        "pt_subject": "Confirmação de inscrição {code} — NATALMÁTICO",
        "pt_body": (
            "Olá {teacher_name}, recebemos a inscrição da sua turma {class_name} "
            "para o concurso {quiz_name}.\n\n"
            "Código de inscrição: {code}\n"
            "Número de alunos: {num_students}\n\n"
            "{amount}\n"
            "Métodos de pagamento: {payment_methods}\n\n"
            "{payment_button}\n\n"
            "{payment_instructions}\n\n"
            "Após a confirmação do pagamento, receberá um segundo email com todas "
            "as credenciais de acesso dos alunos.\n\n"
            "Obrigado! 🎄"
        ),
        "en_subject": "Enrollment confirmation {code} — X-MATHS Challenge",
        "en_body": (
            "Hello {teacher_name}, we received the enrollment of your class {class_name} "
            "for the contest {quiz_name}.\n\n"
            "Enrollment code: {code}\n"
            "Number of students: {num_students}\n\n"
            "{amount}\n"
            "Payment methods: {payment_methods}\n\n"
            "{payment_button}\n\n"
            "{payment_instructions}\n\n"
            "After we confirm your payment, you will receive a second email with all "
            "the students' access credentials.\n\n"
            "Thank you! 🎄"
        ),
    },
    "credential_single": {
        "pt_subject": "A tua credencial NATALMÁTICO — {quiz_name}",
        "pt_body": (
            "Olá! Aqui está a tua credencial de acesso para o concurso {quiz_name}:\n\n"
            "{credentials_box}\n\n"
            "Vai a {site_url} e escolhe \"Sou aluno e quero participar\".\n\n"
            "Boa sorte e diverte-te! 🎄"
        ),
        "en_subject": "Your X-MATHS Challenge credential — {quiz_name}",
        "en_body": (
            "Hello! Here is your access credential for the contest {quiz_name}:\n\n"
            "{credentials_box}\n\n"
            "Open {site_url} and click \"I'm a student and want to compete\".\n\n"
            "Good luck and have fun! 🎄"
        ),
    },
    "class_credentials": {
        "pt_subject": "NATALMÁTICO — credenciais da turma {class_name} ({quiz_name})",
        "pt_body": (
            "Olá {teacher_name}, aqui estão as credenciais de acesso da sua turma "
            "{class_name} para o concurso {quiz_name}.\n\n"
            "Código de inscrição: {code}\n\n"
            "{credentials_table}\n\n"
            "Cada aluno acede a {site_url} e escolhe \"Sou aluno e quero participar\".\n\n"
            "Boa sorte e diverte-te! 🎄"
        ),
        "en_subject": "X-MATHS Challenge — credentials for class {class_name} ({quiz_name})",
        "en_body": (
            "Hello {teacher_name}, here are the access credentials for your class "
            "{class_name} in the contest {quiz_name}.\n\n"
            "Enrollment code: {code}\n\n"
            "{credentials_table}\n\n"
            "Each student opens {site_url} and chooses \"I'm a student and want to compete\".\n\n"
            "Good luck and have fun! 🎄"
        ),
    },
    "second_life_retake": {
        "cc": "natalmatico@eudactica.com",
        "pt_subject": "NATALMÁTICO :: REPETIÇÃO DA PROVA",
        "pt_body": (
            "Estimado Professor,\n"
            "os alunos indicados abaixo não obtiveram uma classificação e deverão repetir a prova. "
            "A ausência de classificação poderá estar relacionada com a saída do site antes da conclusão "
            "da prova ou com um problema técnico. Por favor informe os alunos de que não devem fechar a "
            "página nem sair do site durante a realização da prova. Só deverão sair do site após a "
            "conclusão da prova.\n\n"
            "{students_list}\n\n"
            "Para repetir a prova, os alunos deverão utilizar as mesmas credenciais de acesso utilizadas "
            "na primeira tentativa.\n\n"
            "Com os melhores cumprimentos,\n"
            "A Equipa NATALMÁTICO"
        ),
        "en_subject": "X-MATHS :: TEST RETAKE",
        "en_body": (
            "The students listed below did not receive a grade and will need to retake the test. "
            "The absence of a grade may be due to leaving the website before completing the test or to "
            "a technical issue. Please inform students that they must not close the page or leave the "
            "website while taking the test. They should only leave the website once the test has been "
            "completed.\n\n"
            "{students_list}\n\n"
            "To retake the test, students must use the same login credentials they used during their "
            "first attempt.\n\n"
            "Kind regards,\n"
            "The X-Maths Team"
        ),
    },
}


def brand_for(lang: str) -> str:
    import brand as _brand
    return _brand.brand(lang)


class _SafeDict(dict):
    def __missing__(self, key):
        return "{" + key + "}"


def _fmt(tmpl: str, mapping: dict) -> str:
    try:
        return (tmpl or "").format_map(_SafeDict(mapping))
    except Exception:
        return tmpl or ""


def render_subject(tmpl: str, scalars: dict) -> str:
    return _fmt(tmpl, scalars).strip()


def render_text(tmpl: str, scalars: dict, specials_text: dict) -> str:
    m = dict(scalars)
    m.update(specials_text or {})
    out = _fmt(tmpl, m)
    # collapse blank lines left by empty variables
    lines = [ln.rstrip() for ln in out.splitlines()]
    cleaned = []
    for ln in lines:
        if ln == "" and cleaned and cleaned[-1] == "":
            continue
        cleaned.append(ln)
    return "\n".join(cleaned).strip()


def render_html(tmpl: str, scalars: dict, specials_html: dict, brand: str) -> str:
    esc = _html.escape(tmpl or "").replace("\n", "<br>")
    m = {k: _html.escape(str(v)) for k, v in (scalars or {}).items()}
    m.update(specials_html or {})  # specials are raw HTML, inserted unescaped
    body = _fmt(esc, m)
    # tidy consecutive <br>
    while "<br><br><br>" in body:
        body = body.replace("<br><br><br>", "<br><br>")
    return (
        '<div style="font-family:Arial,sans-serif;max-width:640px;margin:auto;'
        'background:#FDFBF7;padding:28px;border-radius:18px;color:#0B1D3A">'
        f'<h2 style="color:#FF6B6B;margin:0 0 12px">{_html.escape(brand)}</h2>'
        f'<div style="font-size:15px;line-height:1.55">{body}</div>'
        f'<p style="color:#888;font-size:12px;margin-top:18px">{_html.escape(brand)}</p>'
        '</div>'
    )
